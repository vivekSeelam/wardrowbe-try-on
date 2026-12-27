"""Check the Gemini key and models without making a paid picture. Never prints the key."""

import os
import sys

import httpx


def explain(response: httpx.Response) -> str:
    text = response.text.lower()
    if response.status_code == 402 or "credit" in text or "billing" in text:
        return "Gemini says there is no credit or billing. Add credit in Google AI Studio."
    if response.status_code in (400, 401, 403):
        return "Gemini rejected the key. Copy it again into .env, then recreate the containers."
    if response.status_code == 404:
        return "This model is not available to the key. Check the model name in .env."
    if response.status_code == 429:
        return "Gemini says too many requests or no quota. Check billing, then try again."
    return f"Gemini answered with HTTP {response.status_code}."


def main() -> int:
    key = os.environ.get("AI_API_KEY", "").strip()
    if not key:
        print("FAIL: AI_API_KEY is empty. Paste the key into .env, then recreate the containers.")
        return 1
    failed = False
    with httpx.Client(timeout=40) as client:
        checks = {
            "Clothing and outfit AI": lambda: client.post(
                os.environ["AI_BASE_URL"].rstrip("/") + "/chat/completions",
                headers={"Authorization": f"Bearer {key}"},
                json={
                    "model": os.environ["AI_TEXT_MODEL"],
                    "messages": [{"role": "user", "content": "Reply with OK"}],
                },
            ),
            "Try-on model": lambda: client.get(
                f"{os.environ['AI_IMAGE_BASE_URL'].rstrip('/')}/models/{os.environ['AI_IMAGE_MODEL']}",
                headers={"x-goog-api-key": key},
            ),
        }
        for name, call in checks.items():
            try:
                response = call()
            except httpx.HTTPError as error:
                print(f"FAIL: {name}: could not reach Gemini ({type(error).__name__}).")
                failed = True
                continue
            if response.is_success:
                print(f"OK: {name}")
            else:
                print(f"FAIL: {name}: {explain(response)}")
                failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
