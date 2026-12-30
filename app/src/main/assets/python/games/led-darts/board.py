"""The dartboard: where a dart lands, and what it is worth.

All lengths are millimetres from the middle, x to the right and y up. The
measures are those of the World Darts Federation.
"""
import math
from functools import lru_cache

NUMBERS = (20, 1, 18, 4, 13, 6, 10, 15, 2, 17,
           3, 19, 7, 16, 8, 11, 14, 9, 12, 5)        # clockwise from the top
INNER, OUTER = 6.35, 15.9                # the two bulls
TRIPLE, DOUBLE = (99.0, 107.0), (162.0, 170.0)
BULL = 25
MISS = (0, 0)

# A target or a hit is (number, times): (20, 3) is the triple 20, (25, 2) is
# the middle of the bull and MISS is off the board.


def hit(x: float, y: float) -> tuple[int, int]:
    """What is there?"""
    far = math.hypot(x, y)
    if far <= INNER:
        return BULL, 2
    if far <= OUTER:
        return BULL, 1
    if far > DOUBLE[1]:
        return MISS
    turn = math.degrees(math.atan2(x, y)) % 360
    number = NUMBERS[int((turn + 9) // 18) % 20]
    if TRIPLE[0] <= far <= TRIPLE[1]:
        return number, 3
    return number, 2 if far >= DOUBLE[0] else 1


def middle(target: tuple[int, int]) -> tuple[float, float]:
    """The middle of a target. For a single it is the large part."""
    number, times = target
    if number == BULL:
        return (0.0, 0.0) if times == 2 else (0.0, (INNER + OUTER) / 2)
    far = {1: (TRIPLE[1] + DOUBLE[0]) / 2, 2: sum(DOUBLE) / 2,
           3: sum(TRIPLE) / 2}[times]
    turn = math.radians(18 * NUMBERS.index(number))
    return far * math.sin(turn), far * math.cos(turn)


def worth(target: tuple[int, int]) -> int:
    return target[0] * target[1]


def name(target: tuple[int, int]) -> str:
    """Triple 20, double 16, 5, bull, outer bull or a miss."""
    number, times = target
    if target == MISS:
        return "no score"
    if number == BULL:
        return "bull" if times == 2 else "outer bull"
    return ("", "", "double ", "triple ")[times] + str(number)


def short(target: tuple[int, int]) -> str:
    """T20, D16, 5, BULL or 25."""
    number, times = target
    if number == BULL:
        return "BULL" if times == 2 else "25"
    return ("", "", "D", "T")[times] + str(number)


# ---- finishing -------------------------------------------------------------
FINALS = [(n, 2) for n in (20, 16, 8, 10, 12, 18, 4, 14, 6, 2, 17, 19, 15,
                           13, 11, 9, 7, 5, 3, 1)] + [(BULL, 2)]
SINGLES = [(n, 1) for n in range(20, 0, -1)] + [(BULL, 1)]
TRIPLES = [(n, 3) for n in range(20, 0, -1)] + [(BULL, 2)]


@lru_cache(None)
def finish(left: int, darts: int, double: bool = True) -> tuple:
    """A good way to come to zero with so many darts, or (). The fewest
    darts come first, then the doubles that players like."""
    last = FINALS if double else [*SINGLES, *FINALS, *TRIPLES]
    for target in last:
        if worth(target) == left:
            return (target,)
    if darts >= 2:
        for final in last:
            for first in (*SINGLES, *TRIPLES):
                if worth(first) + worth(final) == left:
                    return first, final
    if darts >= 3:
        for first in (*TRIPLES, *SINGLES):
            rest = finish(left - worth(first), 2, double) \
                if left > worth(first) else ()
            if rest:
                return (first, *rest)
    return ()
