from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

from helper import answer_question

model_name = "HuggingFaceTB/SmolLM-135M-Instruct"
adapter_path = (
    Path(__file__).resolve().parent / "qwen-coder-distilled-adapter"
)

# --- Load fine-tuned student: SmolLM base + LoRA adapter from distillation ---
tokenizer = AutoTokenizer.from_pretrained(model_name)
model_base = AutoModelForCausalLM.from_pretrained(
    model_name,
    torch_dtype=torch.float16,
    device_map={"": 0},
)
model = PeftModel.from_pretrained(model_base, adapter_path).eval()

answer = answer_question(model, tokenizer)
print(f"### Answer from sequence-level distilled student: \n{answer}")
