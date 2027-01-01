"""Turn a model's reply into correct / wrong / unclear."""

import re
from fractions import Fraction

ANSWER_LINE = re.compile(r"answer\s*(?:is\s*)?[:=]\s*(.+)", re.IGNORECASE)
# \frac{3}{4}, and also the short form \frac34, where each part is a single digit
LATEX_FRACTION = re.compile(
    r"\\[dt]?frac\s*(?:\{\s*(-?\d+)\s*\}|(\d))\s*(?:\{\s*(-?\d+)\s*\}|(\d))"
)
NUMBER = re.compile(r"-?\d+\s*/\s*\d+|-?\d*\.\d+|-?\d+")


def extract_answer(reply):
    """Return the text of the number on the last 'Answer:' line, or None."""
    text = reply.replace("**", "").replace("\u2212", "-")
    lines = ANSWER_LINE.findall(text)
    if not lines:
        return None
    line = LATEX_FRACTION.sub(lambda m: f"{m[1] or m[2]}/{m[3] or m[4]}", lines[-1])
    line = re.sub(r"(?<=\d),(?=\d{3}\b)", "", line)
    # "3/4 = 0.75" and "3/4 (0.75)" state one answer twice, so the first number is used.
    match = NUMBER.search(line)
    if not match:
        return None
    number = re.sub(r"\s", "", match.group())
    return number + "%" if line[match.end():].lstrip().startswith(("%", r"\%")) else number


def same_number(given, expected):
    """Compare a given number with an exact one, allowing correctly rounded decimals."""
    expected = Fraction(expected)
    percent = given.endswith("%")
    digits = given.rstrip("%")
    try:
        value = Fraction(digits)
    except ZeroDivisionError:
        return False
    decimals = len(digits.split(".")[1]) if "." in digits else 0
    if percent:
        value, decimals = value / 100, decimals + 2
    if decimals < 2:
        return value == expected
    return abs(value - expected) <= Fraction(1, 2 * 10**decimals)


def score(reply, correct_answer):
    given = extract_answer(reply)
    if given is None:
        return "unclear"
    return "correct" if same_number(given, correct_answer) else "wrong"
