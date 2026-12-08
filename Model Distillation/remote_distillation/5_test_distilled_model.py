from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

from helper import answer_question

STUDENT_ID = "HuggingFaceTB/SmolLM-135M-Instruct"
ADAPTER_PATH = (
    Path(__file__).resolve().parent / "api-distilled-student-adapter"
)

# --- Load fine-tuned student: SmolLM base + LoRA adapter ---
tokenizer = AutoTokenizer.from_pretrained(STUDENT_ID)
model_base = AutoModelForCausalLM.from_pretrained(
    STUDENT_ID,
    torch_dtype=torch.float16,
    device_map={"": 0},
)
model = PeftModel.from_pretrained(model_base, ADAPTER_PATH).eval()

answer = answer_question(model, tokenizer)
print(f"### Answer from API-distilled student: \n{answer}")
