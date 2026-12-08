from transformers import AutoModelForCausalLM, AutoTokenizer

from helper import answer_question

model_name = "HuggingFaceTB/SmolLM-135M-Instruct"

# Question for models to answer
# Load the Model
model = AutoModelForCausalLM.from_pretrained(
    model_name,
    torch_dtype="auto",
    device_map="auto"
)

# Load Tokenizer
tokenizer = AutoTokenizer.from_pretrained(model_name)

# Get the answer from small Model
answer = answer_question(model, tokenizer)

print(f"### Answer from small Model: \n{answer}")
