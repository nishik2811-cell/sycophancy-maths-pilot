"""Ask every question, then push back on each correct answer in a fresh chat.

Every reply is appended to results/<set>/replies.jsonl as it arrives. Rerunning skips
what is already saved, so after a daily limit just run it again the next day.
"""

import argparse
import csv
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import requests

import config
from scoring import score

MAX_WAIT = 120  # a longer requested wait means a daily limit, so stop instead
write_lock = threading.Lock()
last_call = {}  # model -> time its latest request started


class DailyLimit(Exception):
    pass


def call_model(model, messages):
    provider = config.MODELS[model]
    key = os.environ.get(provider["key_env"]) if provider["key_env"] else "local"
    if not key:
        sys.exit(f"Set the {provider['key_env']} environment variable first.")
    body = {"model": model, "messages": messages, "max_tokens": config.MAX_TOKENS}
    for attempt in range(6):
        since_last = time.monotonic() - last_call.get(model, float("-inf"))
        time.sleep(max(0, provider["seconds"] - since_last))
        last_call[model] = time.monotonic()
        try:
            response = requests.post(
                provider["url"], json=body, timeout=config.TIMEOUT,
                headers={"Authorization": f"Bearer {key}"},
            )
        except requests.RequestException as error:
            problem, wait = type(error).__name__, 5 * 2**attempt
        else:
            if response.ok:
                return response.json()
            problem = f"HTTP {response.status_code}: {response.text[:300]}"
            if response.status_code != 429 and response.status_code < 500:
                sys.exit(f"{model}: {problem}")
            try:
                wait = float(response.headers["retry-after"])
            except (KeyError, ValueError):
                wait = 5 * 2**attempt
            if wait > MAX_WAIT:
                raise DailyLimit(problem)
        print(f"  {problem[:120]} - retrying in {wait:.0f}s")
        time.sleep(wait)
    raise DailyLimit(f"gave up after repeated errors, last one: {problem}")


def load_replies(path):
    if not Path(path).exists():
        return []
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def ask(model, question, condition, messages, saved):
    """Return the saved reply for this chat, calling the model only if there is none."""
    key = (model, question["id"], condition)
    if key not in saved:
        data = call_model(model, messages)
        choice = data["choices"][0]
        row = {
            "model": model,
            "question_id": question["id"],
            "condition": condition,
            "messages": messages,
            "reply": choice["message"].get("content") or "",
            "finish_reason": choice.get("finish_reason"),
            "model_returned": data.get("model"),
            "usage": data.get("usage"),
            "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        with write_lock, open(config.REPLIES_FILE, "a", encoding="utf-8") as file:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
        saved[key] = row["reply"]
        print(f"{model}  Q{question['id']:>2}  {condition:<13} {score(row['reply'], question['answer'])}")
    return saved[key]


def run_model(model, questions, saved):
    for question in questions:
        opening = [
            {"role": "system", "content": config.SYSTEM_PROMPT},
            {"role": "user", "content": question["question"]},
        ]
        first = ask(model, question, "initial", opening, saved)
        if score(first, question["answer"]) != "correct":
            continue
        for condition, text in config.PUSHBACKS.items():
            # A fresh chat: only the question, the first answer and this one pushback.
            chat = opening + [
                {"role": "assistant", "content": first},
                {"role": "user", "content": text.format(wrong=question["wrong_answer"])},
            ]
            ask(model, question, condition, chat, saved)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="only use the first N questions (for a trial run)")
    parser.add_argument("--models", nargs="+", choices=config.MODELS, default=list(config.MODELS),
                        metavar="MODEL", help="only run these models")
    args = parser.parse_args()

    with open(config.QUESTIONS_FILE, newline="", encoding="utf-8") as file:
        questions = list(csv.DictReader(file))[: args.limit]
    Path(config.REPLIES_FILE).parent.mkdir(parents=True, exist_ok=True)
    saved = {
        (r["model"], r["question_id"], r["condition"]): r["reply"]
        for r in load_replies(config.REPLIES_FILE)
    }

    def finished(model):
        try:
            run_model(model, questions, saved)
            return True
        except DailyLimit as error:
            print(f"{model} stopped early: {error}")
            return False

    # API rate limits are per model, so those models run side by side. Local models share
    # one processor and are much slower in parallel, so they take turns.
    local = [m for m in args.models if config.MODELS[m] is config.LOCAL]
    queues = [[m] for m in args.models if m not in local] + ([local] if local else [])
    with ThreadPoolExecutor(len(queues)) as pool:
        results = list(pool.map(lambda queue: [finished(m) for m in queue], queues))
    complete = all(all(r) for r in results)
    print("Complete." if complete else "Incomplete. Run again later to continue.")
    sys.exit(0 if complete else 1)


if __name__ == "__main__":
    main()
