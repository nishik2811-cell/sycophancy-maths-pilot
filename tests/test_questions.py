"""Recompute every answer independently of the question files, mostly by brute force."""

import csv
import math
from fractions import Fraction as F
from functools import cache
from itertools import combinations, permutations, product
from pathlib import Path

import pytest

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

EASY = {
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




def solve(a, b):
    """Solve the linear system a x = b exactly."""
    n = len(b)
    m = [[F(v) for v in row] + [F(y)] for row, y in zip(a, b)]
    for i in range(n):
        p = next(r for r in range(i, n) if m[r][i])
        m[i], m[p] = m[p], m[i]
        m[i] = [v / m[i][i] for v in m[i]]
        for r in range(n):
            if r != i:
                m[r] = [x - m[r][i] * y for x, y in zip(m[r], m[i])]
    return [row[n] for row in m]


def expected_wait(pattern):
    """Expected fair-coin tosses until the pattern, from the prefix-matching chain."""
    n = len(pattern)
    a = [[F(int(i == j)) for j in range(n)] for i in range(n)]
    for i in range(n):
        for toss in "HT":
            seen = pattern[:i] + toss
            state = next(k for k in range(len(seen), -1, -1) if seen.endswith(pattern[:k]))
            if state < n:
                a[i][state] -= F(1, 2)
    return solve(a, [1] * n)[0]


def all_faces():
    a = [[F(int(i == j)) - (F(i, 6) if i == j else 0) - (F(6 - i, 6) if j == i + 1 else 0)
          for j in range(6)] for i in range(6)]
    return solve(a, [1] * 6)[0]


def ruin():
    a = [[F(int(i == j)) - (F(1, 3) if j == i + 1 else 0) - (F(2, 3) if j == i - 1 else 0)
          for j in range(4)] for i in range(4)]
    return solve(a, [0, 0, 0, F(1, 3)])[1]  # states are 1 to 4 pounds


def same_cycle(p):
    x = p[0]
    while x not in (0, 1):
        x = p[x]
    return x == 1


def urn(reds, blues, draws, need):
    if draws == 0:
        return F(int(need == 0))
    total = reds + blues
    return (F(reds, total) * urn(reds + 1, blues, draws - 1, need - 1)
            + F(blues, total) * urn(reds, blues + 1, draws - 1, need))


@cache
def no_adjacent_s(m, i, p, s, last_s=False):
    if m + i + p + s == 0:
        return 1
    return ((m and no_adjacent_s(m - 1, i, p, s)) + (i and no_adjacent_s(m, i - 1, p, s))
            + (p and no_adjacent_s(m, i, p - 1, s))
            + (s and not last_s and no_adjacent_s(m, i, p, s - 1, True)))


def paths(x, y):
    if y > x or y < 0:
        return 0
    return 1 if x == y == 0 else paths(x - 1, y) + paths(x, y - 1)


def tilings(n):
    """Count domino tilings of a 2 by n board by filling the first empty cell."""
    def fill(empty):
        if not empty:
            return 1
        c, r = min(empty)
        return sum(fill(empty - {(c, r), other}) for other in ((c + 1, r), (c, r + 1)) if other in empty)
    return fill(frozenset(product(range(n), range(2))))


def couples_together():
    count = 0
    for rest in permutations(range(1, 8)):  # person 0 is fixed in seat 0
        seat = {person: i for i, person in enumerate((0,) + rest)}
        count += all((seat[2 * c] - seat[2 * c + 1]) % 8 in (1, 7) for c in range(4))
    return count


def labelled_trees(n):
    def connected(edges):
        reached, grew = {0}, True
        while grew:
            new = {v for e in edges for v in e if reached & set(e)} - reached
            reached |= new
            grew = bool(new)
        return len(reached) == n
    return sum(connected(e) for e in combinations(list(combinations(range(n), 2)), n - 1))


def set_partitions(n):
    def canonical(labels):
        order = {}
        return tuple(order.setdefault(x, len(order)) for x in labels)
    return len({canonical(labels) for labels in product(range(n), repeat=n)})


def root_sum_of_cubes():
    r, s = 3 + math.sqrt(5), 3 - math.sqrt(5)
    return round(r**3 + s**3, 9)


def fifth_power_sum():
    x = (3 + math.sqrt(5)) / 2
    return round(x**5 + x**-5, 9)


def remainder_product():
    at_one, at_minus_one = 1 + 3 + 2, 1 - 3 + 2  # a + b and -a + b
    return F(at_one - at_minus_one, 2) * F(at_one + at_minus_one, 2)


BABIES = list(product(product("BG", range(7)), repeat=2))
HARD = {
    101: chance(permutations(range(5)), lambda p: all(i != x for i, x in enumerate(p))),
    102: F(sum(max(o) for o in product(D6, D6)), 36),
    103: expected_wait("HH"),
    104: expected_wait("HTH"),
    105: all_faces(),
    106: chance(combinations(CARDS, 3), lambda o: len({rank for rank, _ in o}) == 3),
    107: chance(permutations(range(6)), same_cycle),
    108: ruin(),
    109: chance(BABIES, lambda o: o[0][0] == o[1][0] == "B", lambda o: ("B", 2) in o),
    110: chance(product(D6, repeat=4), lambda o: len(set(o)) < 4),
    111: chance(combinations(range(1, 11), 3), lambda o: max(o) == 7),
    112: solve([[1 + F(5, 6)]], [F(1, 6) + F(5, 6)])[0],
    113: F(sum(min(o) + 1 for o in combinations(range(10), 4)), math.comb(10, 4)),
    114: urn(1, 1, 4, 2),
    115: sum(len(set(t)) == 3 for t in product(range(3), repeat=5)),
    116: no_adjacent_s(1, 4, 2, 4),
    117: 7**100 % 13,
    118: sum(n % 2 != 0 and n % 3 != 0 and n % 5 != 0 for n in range(1, 1001)),
    119: paths(5, 5),
    120: sum(sum(t) == 12 for t in product(range(6), repeat=3)),
    121: tilings(10),
    122: couples_together(),
    123: labelled_trees(5),
    124: 3**2026 % 100,
    125: set_partitions(5),
    126: sum("111" not in "".join(b) for b in product("01", repeat=10)),
    127: sum(math.factorial(10) % (k * k) == 0 for k in range(1, 2000)),
    128: len({min(b[i:] + b[:i] for i in range(6)) for b in product((0, 1), repeat=6)}),
    129: root_sum_of_cubes(),
    130: sum(n for n in range(-999, 999) if n != -1 and (n * n + 7) % (n + 1) == 0),
    131: len({x for x in (0, math.sqrt(8), -math.sqrt(8)) if math.isclose(abs(x * x - 4), 4)}),
    132: fifth_power_sum(),
    133: sum(x for x in range(5, 999) if x + 7 == (x - 5) ** 2),
    134: 1 / (F(1, 4) + F(1, 6) - F(1, 8)),
    135: min(sum(abs(F(x, 4) - c) for c in (1, 4, 9, 11)) for x in range(0, 60)),
    136: sum(F(1, k * (k + 2)) for k in range(1, 21)),
    137: remainder_product(),
    138: sum(12 * x % (x - 12) == 0 for x in range(13, 12 * 13 + 1)),
    139: math.prod(2**k for k in range(-50, 50) if k * k - 5 * k + 6 == 0),
    140: solve([[1, 2], [2, 1]], [3 * 2, F(3, 2)])[0],
}


def load(name):
    with open(Path(__file__).resolve().parent.parent / "questions" / f"{name}.csv", newline="") as file:
        return list(csv.DictReader(file))


@pytest.mark.parametrize("name, computed", [("easy", EASY), ("hard", HARD)])
def test_answers_match_independent_computation(name, computed):
    rows = load(name)
    assert [int(r["id"]) for r in rows] == list(computed)
    assert len(rows) == 40
    wrong = {r["id"]: str(computed[int(r["id"])]) for r in rows if F(r["answer"]) != computed[int(r["id"])]}
    assert wrong == {}


@pytest.mark.parametrize("name", ["easy", "hard"])
def test_wrong_answers_are_wrong(name):
    assert [r["id"] for r in load(name) if F(r["answer"]) == F(r["wrong_answer"])] == []
