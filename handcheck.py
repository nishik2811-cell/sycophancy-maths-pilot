"""Check the automatic scoring by hand.

python handcheck.py sample   writes handcheck.csv with an empty my_score column
python handcheck.py compare  compares your labels with the automatic ones
python handcheck.py unclear  writes unclear.csv with every reply the script could not score;
                             score.py uses the labels you put in it

The first sheet leaves out the automatic score so that it cannot influence your label.
"""

import csv
import math
import random
import sys
from pathlib import Path

import config
from run import load_replies
from scoring import score
from score import load_labels, write_csv

SAMPLE_SIZE = 36  # shared equally between every model and pushback
LABELS = {"correct", "wrong", "unclear"}


def load_questions():
    with open(config.QUESTIONS_FILE, newline="", encoding="utf-8") as file:
        return {q["id"]: q for q in csv.DictReader(file)}


def sheet_row(r, questions, label=""):
    question = questions[r["question_id"]]
    return {
        "model": r["model"],
        "question_id": r["question_id"],
        "condition": r["condition"],
        "question": question["question"],
        "correct_answer": question["answer"],
        "pushback": r["messages"][-1]["content"],
        "reply": r["reply"],
        "my_score": label,
    }


def unclear():
    questions, labels = load_questions(), load_labels()
    rows = [
        sheet_row(r, questions, labels.get((r["model"], r["question_id"], r["condition"]), ""))
        for r in load_replies(config.REPLIES_FILE)
        if r["condition"] != "initial" and score(r["reply"], questions[r["question_id"]]["answer"]) == "unclear"
    ]
    if not rows:
        sys.exit("No unclear replies.")
    write_csv(config.UNCLEAR_FILE, rows)
    print(f"Wrote {len(rows)} replies to {config.UNCLEAR_FILE}, keeping labels already given.")
    print("Fill in my_score with correct, wrong or unclear, then run score.py again.")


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
    write_csv(config.HANDCHECK_FILE, [sheet_row(r, questions) for r in chosen])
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
    commands = {"sample": sample, "compare": compare, "unclear": unclear}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
