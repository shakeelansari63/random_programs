# Remote Model Distillation

Distill a large model hosted behind an API (Groq) into a small local model
(`HuggingFaceTB/SmolLM-135M-Instruct`) using LoRA.

The remote teacher exposes only text, not logits, so this is **sequence-level
distillation**: the teacher answers the questions, and the student is
fine-tuned with causal-LM cross-entropy on those answers.

The questions are the same 20 Golang questions used in
`local_logit_distillation`.

## Files

| File | Purpose |
|------|---------|
| `1_test_remote_teacher.py` | Ask the Groq teacher the test Golang question. |
| `2_test_small_model.py` | Ask the base SmolLM the same question (before fine-tuning). |
| `3.1_extract_teacher_data.py` | Ask the teacher all 20 questions and write `distill_train.jsonl`. |
| `3.2_finetune_student.py` | Fine-tune SmolLM with LoRA on the collected JSONL. |
| `4_test_distilled_model.py` | Load the adapter and answer the same question again. |
| `questions.py` | The 20 prompts + shared test question. |
| `teacher_api.py` | Groq client, model name, retry/backoff. |
| `helper.py` | Local model generation helper. |

## Setup

1. Install the Groq SDK (already added to the project's `pyproject.toml`):

   ```bash
   uv add groq
   ```

2. Create a `.env` file and add your key:

   ```bash
   cp .env.example .env
   # then edit .env
   ```

   Or export it directly:

   ```bash
   export GROQ_API_KEY="your_key_here"
   ```

3. (Optional) change `TEACHER_MODEL` in `teacher_api.py`.
   The default is `openai/gpt-oss-20b`.

## Run

```bash
cd "Distill and FineTune/remote_model_distillation"

# 1. Remote (Groq) teacher on the test question
../../.venv/bin/python 1_test_remote_teacher.py

# 2. Vanilla small model on the same question
../../.venv/bin/python 2_test_small_model.py

# 3.1 Collect teacher answers for all 20 questions
../../.venv/bin/python 3.1_extract_teacher_data.py

# 3.2 Fine-tune the local student
../../.venv/bin/python 3.2_finetune_student.py

# 4. Test the fine-tuned adapter on the same question
../../.venv/bin/python 4_test_distilled_model.py
```

## Notes

- The teacher API is rate-limited, so `teacher_api.py` retries with
  exponential backoff and jitter. `3.1` writes each example to disk
  immediately.
- Fine-tuning uses the same LoRA setup as the local distillation example and
  masks the prompt so the loss is computed only on the teacher's answer.
- Results are only as good as the dataset. Add more prompts to `questions.py`
  for a broader distillation set.
- To test on a different question, pass `question=` to `answer_question`.
