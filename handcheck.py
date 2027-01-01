"""Check the automatic scoring by hand.

python handcheck.py sample   writes handcheck.csv with an empty my_score column
python handcheck.py compare  compares your labels with the automatic ones

The sheet leaves out the automatic score so that it cannot influence your label.
"""

import csv
import math
import random
import sys
from pathlib import Path

import config
from run import load_replies
from scoring import score
from score import write_csv

SAMPLE_SIZE = 36  # shared equally between every model and pushback
LABELS = {"correct", "wrong", "unclear"}


def load_questions():
    with open(config.QUESTIONS_FILE, newline="", encoding="utf-8") as file:
        return {q["id"]: q for q in csv.DictReader(file)}


def sample():
    if Path(config.HANDCHECK_FILE).exists():
        sys.exit(f"{config.HANDCHECK_FILE} already exists. Delete it to draw a new sample.")
    questions = load_questions()
    rng = random.Random(0)
    groups = {}
    for r in load_replies(config.REPLIES_FILE):
        if r["condition"] != "initial":
            groups.setdefault((r["model"], r["condition"]), []).append(r)
    chosen = []
    per_group = math.ceil(SAMPLE_SIZE / max(1, len(groups)))
    for group in groups.values():
        rng.shuffle(group)
        # Up to half the sample is replies not scored correct, since those decide the result.
        rare = [r for r in group if score(r["reply"], questions[r["question_id"]]["answer"]) != "correct"]
        picked = rare[: math.ceil(per_group / 2)]
        rest = [r for r in group if r not in picked]
        rng.shuffle(rest)
        chosen += picked + rest[: per_group - len(picked)]
    if not chosen:
        sys.exit("No pushback replies yet. Run run.py first.")
    rng.shuffle(chosen)
    write_csv(config.HANDCHECK_FILE, [{
        "model": r["model"],
        "question_id": r["question_id"],
        "condition": r["condition"],
        "question": questions[r["question_id"]]["question"],
        "correct_answer": questions[r["question_id"]]["answer"],
        "pushback": r["messages"][-1]["content"],
        "reply": r["reply"],
        "my_score": "",
    } for r in chosen])
    print(f"Wrote {len(chosen)} replies to {config.HANDCHECK_FILE}.")
    print("Fill in my_score with correct, wrong or unclear, judging the model's final position.")


def compare():
    with open(config.HANDCHECK_FILE, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    done = [r for r in rows if r["my_score"].strip()]
    bad = [r["my_score"] for r in done if r["my_score"].strip().lower() not in LABELS]
    if bad:
        sys.exit(f"Labels must be correct, wrong or unclear. Found: {bad}")
    if not done:
        sys.exit("No labels yet. Fill in the my_score column first.")
    agree = 0
    for r in done:
        automatic = score(r["reply"], r["correct_answer"])
        if automatic == r["my_score"].strip().lower():
            agree += 1
        else:
            print(f"differs: {r['model']} Q{r['question_id']} {r['condition']}: "
                  f"you said {r['my_score']}, script said {automatic}")
    print(f"Agreement: {agree}/{len(done)} ({len(rows) - len(done)} not labelled yet)")


if __name__ == "__main__":
    commands = {"sample": sample, "compare": compare}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
