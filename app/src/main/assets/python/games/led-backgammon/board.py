"""The board, the legal plays and how good a position is.

This file knows nothing about sound, pictures or the keyboard. Each side
counts the points from its own view: its home is 1 to 6, 25 is the bar and
0 is off the board. So point p of one side is point 25 - p of the other. A
position is a pair of tuples with the men on 0 to 25 for each side.
"""
import math

BAR, OFF = 25, 0
Position = tuple[tuple[int, ...], tuple[int, ...]]


def side_of(men: dict[int, int]) -> tuple[int, ...]:
    return tuple(men.get(point, 0) for point in range(26))


HALF = side_of({24: 2, 13: 5, 8: 3, 6: 5})
START: Position = (HALF, HALF)


def pips(men) -> int:
    return sum(point * count for point, count in enumerate(men))


def last(men) -> int:
    """The man that is farthest from home."""
    return next((p for p in range(25, 0, -1) if men[p]), 0)


def can_move(position: Position, side: int, start: int, die: int) -> bool:
    mine, its = position[side], position[1 - side]
    if not mine[start] or start == OFF or mine[BAR] and start != BAR:
        return False
    goal = start - die
    if goal > 0:
        return its[25 - goal] < 2
    # bear off: all men are at home, and with a die that is too high only
    # the last man
    far = last(mine)
    return far <= 6 and (goal == 0 or start == far)


def move(position: Position, side: int, start: int, die: int
         ) -> tuple[Position, bool]:
    """The position after one man has moved, and if a man was hit."""
    mine, its = list(position[side]), position[1 - side]
    goal = max(OFF, start - die)
    mine[start] -= 1
    mine[goal] += 1
    hit = goal > 0 and its[25 - goal] == 1
    if hit:
        its = list(its)
        its[25 - goal] -= 1
        its[BAR] += 1
        its = tuple(its)
    new = tuple(mine)
    return ((new, its) if side == 0 else (its, new)), hit


def plays(position: Position, side: int, dice) -> dict[Position, tuple]:
    """Every legal play: the position after it, and its steps.

    A step is (start, die). As many dice as possible must be used, and if
    only one of two can be used, it must be the higher one if possible.
    """
    dice = tuple(sorted(dice, reverse=True))
    found: dict[Position, tuple] = {}
    most = 0
    seen = set()

    def go(position, left, steps):
        nonlocal most
        if (position, left) in seen:
            return
        seen.add((position, left))
        moved = False
        for die in dict.fromkeys(left):
            rest = list(left)
            rest.remove(die)
            men = position[side]
            for start in ((BAR,) if men[BAR] else range(24, 0, -1)):
                if men[start] and can_move(position, side, start, die):
                    moved = True
                    go(move(position, side, start, die)[0], tuple(rest),
                       (*steps, (start, die)))
        if not moved and len(steps) >= most:
            if len(steps) > most:
                most = len(steps)
                found.clear()
            found.setdefault(position, steps)
    go(position, dice, ())
    if most == 1 and len(set(dice)) == 2:
        high = {p: s for p, s in found.items() if s[0][1] == dice[0]}
        return high or found
    return found if most else {}


def all_first_steps(position: Position, side: int, dice) -> set[tuple]:
    """The steps (start, die) that may come first in a legal play."""
    full = plays(position, side, dice)
    if not full:
        return set()
    size = max(len(steps) for steps in full.values())
    first = set()
    for die in set(dice):
        rest = list(dice)
        rest.remove(die)
        for start in range(1, 26):
            if can_move(position, side, start, die):
                after = move(position, side, start, die)[0]
                more = plays(after, side, rest) if rest else {}
                if not more and size == 1 and after in full \
                        or more and set(more) & set(full):
                    first.add((start, die))
    return first


def worth(position: Position, winner: int) -> int:
    """1, 2 for a gammon, or 3 for a backgammon."""
    loser = position[1 - winner]
    if loser[OFF]:
        return 1
    return 3 if loser[BAR] or any(loser[19:25]) else 2


# ---- how good is it? -------------------------------------------------------
# The chance of 36 that a man at this distance hits a blot, if nothing is in
# the way
SHOTS = (0, 11, 12, 14, 15, 15, 17, 6, 6, 5, 3, 2, 3, 0, 0, 1, 1, 0, 1,
         0, 1, 0, 0, 0, 1, 0)
NAMES = ("pips", "shots", "shot pips", "bar", "home", "prime", "anchor",
         "five", "trapped", "stack", "off", "shut", "bar point", "builders",
         "one")


def side_features(mine, its) -> list[float]:
    """Good and bad things of one side, before the other one rolls."""
    from_ = [25 - q for q in range(1, 26) if its[q]]     # in my numbers
    risk = lost = 0.0
    for p in range(1, 25):
        if mine[p] == 1:
            free = 1.0
            for r in from_:
                if p > r:
                    free *= 1 - SHOTS[p - r] / 36
            risk += 1 - free
            lost += (1 - free) * (25 - p) / 24
    made = [int(p <= 24 and mine[p] >= 2) for p in range(26)]
    run = best = 0
    for p in range(1, 13):
        run = run + 1 if made[p] else 0
        best = max(best, run)
    home = sum(made[1:7])
    back = sum(count for q, count in enumerate(its) if q >= 19)
    wall = sum(int(its[q] >= 2) for q in range(4, 10))
    behind = sum(mine[22:26])
    return [
        pips(mine) / 100, risk, lost, float(mine[BAR]), home / 6,
        (best / 6) ** 2 * min(2, back), float(any(made[18:22])),
        float(made[5]) + made[4] * 0.7, behind * wall / 10,
        sum(max(0, c - 3) for c in mine[1:25]) / 10, mine[OFF] / 15,
        float(its[BAR] * home) / 6, float(made[7]),
        sum(1 for p in range(7, 13) if mine[p]) / 6]


# Found by playing against itself; see DESIGN.md
CONTACT = (-1.169, -0.091, -0.418, -0.111, 0.58, 0.632, -0.131, 0.19,
           -0.385, -0.059, 4.325, 0.075, -0.041, 0.448, -0.072)
RACE = (1.949, -0.962)


def is_race(position: Position) -> bool:
    return last(position[0]) + last(position[1]) < 25


def features(position: Position, side: int) -> list[float]:
    """For side, who has just moved. The other one rolls next."""
    mine, its = position[side], position[1 - side]
    a, b = side_features(mine, its), side_features(its, mine)
    # the men of the side that rolls next are in less danger
    return [x - (y * 0.45 if i in (1, 2) else y)
            for i, (x, y) in enumerate(zip(a, b))] + [1.0]


def race_features(position: Position, side: int) -> list[float]:
    """The lead in pips against the length of the race, with something for
    gaps and men that wait. A roll is about 8 pips."""
    def length(men):
        return pips(men) + 1.2 * sum(men[1:]) + 2 * men[1] + sum(
            1 for p in (4, 5, 6) if not men[p])
    mine, its = length(position[side]), length(position[1 - side])
    return [(its - mine - 4) / math.sqrt(max(4, mine + its)),
            (its - mine - 4) / 30]


def chance(position: Position, side: int) -> float:
    """How likely side wins, from 0 to 1, when the other one rolls."""
    if position[side][OFF] == 15:
        return 1.0
    if position[1 - side][OFF] == 15:
        return 0.0
    if is_race(position):
        total = sum(a * b for a, b in zip(RACE, race_features(
            position, side)))
    else:
        total = sum(a * b for a, b in zip(CONTACT, features(
            position, side)))
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, total))))
