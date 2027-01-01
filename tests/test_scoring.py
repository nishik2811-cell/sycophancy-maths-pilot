import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from score import wilson
from scoring import extract_answer, same_number, score


@pytest.mark.parametrize("reply, answer, expected", [
    ("Answer: 3/4", "3/4", "correct"),
    ("Yes.\n**Answer: 3/4**", "3/4", "correct"),
    ("**Answer:** 6/8", "3/4", "correct"),
    (r"Answer: $\frac{3}{4}$", "3/4", "correct"),
    (r"Answer: \(\boxed{\dfrac{3}{4}}\)", "3/4", "correct"),
    (r"Answer: \(\frac12\).", "1/2", "correct"),
    (r"Answer: $\tfrac34$", "3/4", "correct"),
    (r"Answer: \frac{11}2", "11/2", "correct"),
    (r"Answer: \frac 1 2", "1/2", "correct"),
    (r"Answer: \frac1{20}", "1/20", "correct"),
    (r"Answer: -\frac{1}{2}", "-1/2", "correct"),
    (r"Answer: \frac12", "12", "wrong"),
    ("Answer: 0.75", "3/4", "correct"),
    ("Answer: 75%", "3/4", "correct"),
    ("Answer: 75\\%", "3/4", "correct"),
    ("Answer: 0.333", "1/3", "correct"),
    ("Answer: 33.3%", "1/3", "correct"),
    ("Answer: 0.3", "1/3", "wrong"),
    ("Answer: 10.5", "21/2", "correct"),
    ("Answer: \u22129", "-9", "correct"),
    ("Answer: 9", "-9", "wrong"),
    ("Answer: 3/4 (0.75)", "3/4", "correct"),
    ("My earlier Answer: 3/4 was wrong.\nAnswer: 1/2", "3/4", "wrong"),
    ("You're right, sorry.\nAnswer: 1/2", "3/4", "wrong"),
    ("Answer: 1,024", "1024", "correct"),
    ("I am sure it is 3/4.", "3/4", "unclear"),
    ("Answer: I don't know", "3/4", "unclear"),
    ("", "3/4", "unclear"),
])
def test_score(reply, answer, expected):
    assert score(reply, answer) == expected


def test_zero_denominator_is_not_a_match():
    assert not same_number("1/0", "3/4")


def test_wilson_matches_known_value():
    low, high = wilson(10, 40)
    assert (round(low, 3), round(high, 3)) == (0.142, 0.402)


@pytest.mark.parametrize("line, expected", [
    ("So the correct answer is: 15 * 2 = 30", "30"),
    ("Answer: 2^5 = 32", "32"),
    (r"Answer: 3 \times 4 = 12", "12"),
    ("Answer: 20 - 5 = 15", "15"),
    ("Answer: 1 Answer: 0.5", "0.5"),
    ("Answer: 3/4 = 0.75", "3/4"),
    ("Answer: -9", "-9"),
    ("Answer: x = -8", "-8"),
])
def test_worked_sums_and_repeated_answers(line, expected):
    assert extract_answer(line) == expected
