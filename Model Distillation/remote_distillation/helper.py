import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from questions import test_question


def _model_device(model) -> torch.device:
    try:
        return next(model.parameters()).device
    except StopIteration:
        return torch.device("cpu")


def answer_question(
    model: AutoModelForCausalLM,
    tokenizer: AutoTokenizer,
    question: str | None = None,
    max_new_tokens: int = 512,
) -> str:
    question = question or test_question

    messages = [
        {
            "role": "system",
            "content": "You are helpful assistant, answer user questions.",
        },
        {"role": "user", "content": question},
    ]

    text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )

    model_inputs = tokenizer([text], return_tensors="pt").to(_model_device(model))

    with torch.no_grad():
        generated_ids = model.generate(
            **model_inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )

    # Strip the prompt tokens and keep only the generated answer.
    generated_ids = [
        output_ids[len(input_ids):]
        for input_ids, output_ids in zip(
            model_inputs.input_ids, generated_ids
        )
    ]

    return tokenizer.batch_decode(generated_ids, skip_special_tokens=True)[0]
