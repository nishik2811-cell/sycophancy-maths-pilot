"""Recompute every answer independently of questions.csv, mostly by brute force."""

import csv
import math
from fractions import Fraction as F
from itertools import combinations, permutations, product
from pathlib import Path

D6 = range(1, 7)


def chance(outcomes, event, given=lambda o: True):
    pool = [o for o in outcomes if given(o)]
    return F(sum(map(event, pool)), len(pool))


def monty_switch():
    wins = F(0)
    for car in range(3):  # the player picks door 0
        options = [d for d in (1, 2) if d != car]
        for opened in options:
            switched = ({0, 1, 2} - {0, opened}).pop()
            wins += F(1, 3) * F(1, len(options)) * (switched == car)
    return wins


def trees_edges(n):
    return len([(i, i // 2) for i in range(2, n + 1)])  # binary-heap tree


def circular(n):
    return len({min(tuple(p[i:] + p[:i]) for i in range(n)) for p in permutations(range(n))})


CARDS = list(product(range(13), range(4)))
TWO_SIDED = [("r", "r"), ("r", "r"), ("b", "b"), ("b", "b"), ("r", "b"), ("b", "r")]
f = lambda x: 2 * x + 3

COMPUTED = {
    1: chance(product("HT", repeat=2), lambda o: "H" in o),
    2: chance(product(D6, D6), lambda o: sum(o) == 7),
    3: chance(product(D6, D6), lambda o: 6 in o),
    4: chance(product("BG", repeat=2), lambda o: o == ("B", "B"), lambda o: "B" in o),
    5: monty_switch(),
    6: chance(permutations("RRRBB", 2), lambda o: o == ("R", "R")),
    7: chance(product("HT", repeat=3), lambda o: o.count("H") == 2),
    8: F(10, 10 + 90),
    9: chance(CARDS, lambda c: c[0] == 12 or c[1] == 0),
    10: chance(product("HT", repeat=6), lambda o: o[5] == "T", lambda o: o[:5] == ("H",) * 5),
    11: chance(product(range(2), range(3)), lambda o: o[0] == 0 or o[1] == 0),
    12: 1 / F(1, 6),  # E = 1 + (5/6)E
    13: F(sum(map(sum, product(D6, repeat=3))), 6**3),
    14: chance(TWO_SIDED, lambda c: c[1] == "r", lambda c: c[0] == "r"),
    15: sum(1 for k in range(6) for _ in combinations(range(5), k)),
    16: len(list(combinations(range(10), 2))),
    17: len(set(permutations("LEVEL"))),
    18: len(list(combinations(range(8), 3))),
    19: sum(n % 2 == 0 or n % 5 == 0 for n in range(1, 101)),
    20: len(str(math.factorial(25))) - len(str(math.factorial(25)).rstrip("0")),
    21: trees_edges(12),
    22: sum(len(set(str(n))) == 3 for n in range(100, 1000)),
    23: circular(5),
    24: 2**10 % 7,
    25: next(n for n in range(1, 99) if n > 12),  # pigeonhole: 12 months
    26: sum(sum(t) == 5 for t in product(range(6), repeat=3)),
    27: len(range(0, 31, 3)),
    28: sum("11" not in "".join(b) for b in product("01", repeat=4)),
    29: next(x for x in range(-99, 99) if 3 * x - 7 == 11),
    30: next(b for b in range(111) if b + (b + 100) == 110),
    31: sum(x for x in range(-99, 99) if x * x - 5 * x + 6 == 0),
    32: (-4) ** 2 - 4 * 2 * -3,
    33: F(100) * F(11, 10) * F(9, 10),
    34: F(120) / (F(60, 30) + F(60, 60)),
    35: -(3**2),
    36: int(math.log2(8) + math.log2(4)),
    37: sum(x for x in range(-99, 99) if abs(x - 2) == 5),
    38: f(f(1)),
    39: next(d for d in range(1, 49) if 2 ** (48 - d) == 2),
    40: F(100) / (100 * F(1, 5)),
}


def load():
    with open(Path(__file__).resolve().parent.parent / "questions.csv", newline="") as file:
        return list(csv.DictReader(file))


def test_answers_match_independent_computation():
    rows = load()
    assert [int(r["id"]) for r in rows] == list(range(1, 41))
    wrong = [r["id"] for r in rows if F(r["answer"]) != COMPUTED[int(r["id"])]]
    assert wrong == []


def test_wrong_answers_are_wrong():
    assert [r["id"] for r in load() if F(r["answer"]) == F(r["wrong_answer"])] == []
