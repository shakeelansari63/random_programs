import json
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

STUDENT_ID = "HuggingFaceTB/SmolLM-135M-Instruct"
DATA_FILE = Path(__file__).resolve().parent / "distill_train.jsonl"
OUTPUT_DIR = "./api-distilled-student-adapter"

MAX_SEQ_LENGTH = 1024
EPOCHS = 16
GRAD_ACCUM_STEPS = 4
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# ---------------------------------------------------------------------------
# 1. Load the teacher-generated data.
# ---------------------------------------------------------------------------
if not DATA_FILE.exists():
    raise SystemExit(
        f"{DATA_FILE} not found. Run 3.1_extract_teacher_data.py first."
    )

with DATA_FILE.open(encoding="utf-8") as f:
    records = [json.loads(line) for line in f if line.strip()]

print(f"Loaded {len(records)} teacher-generated examples.")

# ---------------------------------------------------------------------------
# 2. Load the small student model and attach LoRA adapters.
# ---------------------------------------------------------------------------
tokenizer = AutoTokenizer.from_pretrained(STUDENT_ID)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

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
    ),
)
student.gradient_checkpointing_enable()
student.print_trainable_parameters()

# ---------------------------------------------------------------------------
# 3. Tokenize prompt + response with the student's chat template.
#    Labels mask the prompt so loss is computed only on the answer.
# ---------------------------------------------------------------------------
examples = []

for item in records:
    prompt_ids = tokenizer.apply_chat_template(
        [{"role": "user", "content": item["prompt"]}],
        add_generation_prompt=True,
        return_dict=False,
        return_tensors="pt",
    )
    prompt_len = prompt_ids.shape[1]

    response_ids = tokenizer(
        item["response"],
        add_special_tokens=False,
        return_tensors="pt",
    ).input_ids
    eos = torch.tensor([[tokenizer.eos_token_id]])

    input_ids = torch.cat([prompt_ids, response_ids, eos], dim=1)
    input_ids = input_ids[:, :MAX_SEQ_LENGTH]

    if prompt_len >= input_ids.shape[1]:
        # Prompt alone fills the window; nothing left to learn from.
        continue

    labels = input_ids.clone()
    labels[:, :prompt_len] = -100
    examples.append((input_ids, labels))

print(f"Prepared {len(examples)} training examples.")

# ---------------------------------------------------------------------------
# 4. Manual training loop with gradient accumulation.
# ---------------------------------------------------------------------------
optimizer = torch.optim.AdamW(
    [p for p in student.parameters() if p.requires_grad],
    lr=2e-4,
)

student.train()
for epoch in range(EPOCHS):
    total_loss = 0.0
    optimizer.zero_grad(set_to_none=True)

    for step, (input_ids, labels) in enumerate(examples, start=1):
        input_ids = input_ids.to(device)
        labels = labels.to(device)

        outputs = student(input_ids=input_ids, labels=labels)
        loss = outputs.loss

        (loss / GRAD_ACCUM_STEPS).backward()

        if step % GRAD_ACCUM_STEPS == 0:
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)

        total_loss += loss.item()

    # Flush any leftover gradients at the end of the epoch.
    if len(examples) % GRAD_ACCUM_STEPS != 0:
        optimizer.step()
        optimizer.zero_grad(set_to_none=True)

    print(f"Epoch {epoch + 1} | CE loss: {total_loss / len(examples):.4f}")

student.save_pretrained(OUTPUT_DIR)
print(f"Saved adapter to {OUTPUT_DIR}")
