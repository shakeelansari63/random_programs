from questions import test_question
from teacher_api import TEACHER_MODEL, ask_teacher, get_client

# Ask the remote (Groq) teacher model the same Golang question used locally.
client = get_client()
answer = ask_teacher(client, test_question)

print(f"### Answer from remote teacher Model ({TEACHER_MODEL}): \n{answer}")
