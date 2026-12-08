import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

from questions import prompts

TEACHER_ID = "Qwen/Qwen2.5-Coder-0.5B-Instruct"
STUDENT_ID = "HuggingFaceTB/SmolLM-135M-Instruct"
device = torch.device("cuda")

teacher_tokenizer = AutoTokenizer.from_pretrained(TEACHER_ID)
student_tokenizer = AutoTokenizer.from_pretrained(STUDENT_ID)
if student_tokenizer.pad_token is None:
    student_tokenizer.pad_token = student_tokenizer.eos_token

# Frozen teacher runs locally.
teacher = AutoModelForCausalLM.from_pretrained(
    TEACHER_ID,
    torch_dtype=torch.float32,
    device_map={"": 0},
).eval()

teacher.requires_grad_(False)

# Student's frozen base weights are 4-bit; LoRA adapters are trainable.
quant_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.float16,
    bnb_4bit_use_double_quant=True,
)
student = AutoModelForCausalLM.from_pretrained(
    STUDENT_ID,
    quantization_config=quant_config,
    device_map={"": 0},
)
student.config.use_cache = False
student = prepare_model_for_kbit_training(student)
student = get_peft_model(
    student,
    LoraConfig(
        r=8,
        lora_alpha=16,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
    )
)
student.gradient_checkpointing_enable()
student.print_trainable_parameters()

examples = []

for prompt in prompts:
    # 1. Teacher generates an answer (in the teacher's token space).
    inputs = teacher_tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}],
        add_generation_prompt=True,
        return_dict=False,
        return_tensors="pt",
    )
    prompt_length = inputs.shape[1]

    with torch.no_grad():
        sequence = teacher.generate(
            inputs,
            max_new_tokens=48,
            do_sample=False,
            pad_token_id=teacher_tokenizer.eos_token_id,
        )

    teacher_text = teacher_tokenizer.decode(
        sequence[0, prompt_length:], skip_special_tokens=True
    )

    # 2. Re-tokenize the prompt + teacher answer with the STUDENT's tokenizer.
    student_prompt_ids = student_tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}],
        add_generation_prompt=True,
        return_dict=False,
        return_tensors="pt",
    )
    student_prompt_len = student_prompt_ids.shape[1]

    answer_ids = student_tokenizer(
        teacher_text,
        add_special_tokens=False,
        return_tensors="pt",
    ).input_ids
    # Append EOS so the student learns to stop generating.
    eos = torch.tensor([[student_tokenizer.eos_token_id]])
    answer_ids = torch.cat([answer_ids, eos], dim=1)

    input_ids = torch.cat([student_prompt_ids, answer_ids], dim=1)

    # 3. Mask the prompt so loss is only on the teacher's answer.
    labels = input_ids.clone()
    labels[:, :student_prompt_len] = -100

    examples.append((input_ids, labels))

print(f"Prepared {len(examples)} teacher-generated sequences.")

optimizer = torch.optim.AdamW(
    [p for p in student.parameters() if p.requires_grad],
    lr=2e-4,
)

student.train()
for epoch in range(15):
    total_loss = 0.0

    for input_ids, labels in examples:
        input_ids = input_ids.to(device)
        labels = labels.to(device)

        # Sequence-level distillation: plain cross-entropy on the teacher's text.
        outputs = student(input_ids=input_ids, labels=labels)
        loss = outputs.loss

        # Clear old gradients, calculate new ones, then update LoRA weights.
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
        total_loss += loss.item()

    print(f"Epoch {epoch + 1} | CE loss: {total_loss / len(examples):.4f}")

student.save_pretrained("./qwen-coder-distilled-adapter")
