import json
import time
from pathlib import Path

from questions import prompts
from teacher_api import ask_teacher, get_client

OUTPUT_FILE = Path(__file__).resolve().parent / "distill_train.jsonl"

client = get_client()

# Write incrementally so a crash doesn't lose already-collected answers.
with OUTPUT_FILE.open("w", encoding="utf-8") as f:
    for i, prompt in enumerate(prompts, start=1):
        print(f"[{i}/{len(prompts)}] {prompt}")
        answer = ask_teacher(client, prompt)
        f.write(
            json.dumps(
                {"prompt": prompt, "response": answer},
                ensure_ascii=False,
            )
            + "\n"
        )
        f.flush()
        time.sleep(0.5)

print(f"\nWrote {len(prompts)} examples to {OUTPUT_FILE}")
