"""Shared Groq client + retry logic for the remote teacher model."""

import os
import random
import time

from dotenv import load_dotenv
from groq import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    Groq,
    RateLimitError,
)

load_dotenv()

TEACHER_MODEL = "openai/gpt-oss-20b"
MAX_RETRIES = 5

SYSTEM_PROMPT = (
    "You are a precise backend engineer. Give concise, accurate answers."
)


def get_client() -> Groq:
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise SystemExit(
            "GROQ_API_KEY is not set. Copy .env.example to .env and add your key."
        )
    return Groq(api_key=api_key)


def _sleep_backoff(attempt: int) -> None:
    # Exponential backoff with jitter so concurrent clients don't sync up.
    delay = (2 ** attempt) + random.uniform(0, 1)
    print(f"    retrying in {delay:.1f}s (attempt {attempt + 1}/{MAX_RETRIES})")
    time.sleep(delay)


def ask_teacher(client: Groq, prompt: str) -> str:
    for attempt in range(MAX_RETRIES):
        try:
            result = client.chat.completions.create(
                model=TEACHER_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_completion_tokens=1024,
            )
            return result.choices[0].message.content.strip()
        except RateLimitError:
            _sleep_backoff(attempt)
        except APIStatusError as exc:
            # Retry only server-side failures; client errors (bad request,
            # auth, etc.) should surface immediately.
            if exc.status_code < 500:
                raise
            _sleep_backoff(attempt)
        except (APIConnectionError, APITimeoutError):
            _sleep_backoff(attempt)

    raise RuntimeError("Teacher API retries exhausted.")
