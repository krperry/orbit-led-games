"""How the computer looks ahead in Reversi.

It counts positions and not time, so the same seed gives the same game on
every computer, as long as nobody stops it.
"""
import random
from typing import NamedTuple

from rules import Shape, bits, spread, turned

WIN = 10000                              # for each piece more at the end


class Level(NamedTuple):
    depth: int
    nodes: int                           # positions at most
    end: int                             # empty squares it plays out
    expert: bool


def levels(expert: bool) -> list[Level]:
    """The nine levels of a group. The last one has no end of its own: it
    is meant to be stopped."""
    nodes = (60, 250, 2500, 6000, 12000, 28000, 70000, 180000, 8000000)
    return [Level(i + 1 + (i > 1) if i < 8 else 30, count,
                  (i + 2 if expert else i) + (i > 5) * 2, expert)
            for i, count in enumerate(nodes)]


NOVICE, EXPERT = levels(False), levels(True)


class Stop(Exception):
    pass


class Brain:
    def __init__(self, own: int, other: int, shape: Shape, level: Level,
                 seed: int = 0, luck: bool = False, halt=None) -> None:
        self.own, self.other, self.shape = own, other, shape
        self.level, self.halt = level, halt
        self.dice, self.luck = random.Random(seed), luck
        self.nodes = 0
        self.table: dict = {}
        size, last = shape.size, shape.size - 1
        self.beside = []                 # (corner, its bad neighbours)
        for x in (0, last):
            for y in (0, last):
                a, b = (1 if x == 0 else last - 1), (1 if y == 0
                                                     else last - 1)
                self.beside.append((1 << shape.at(x, y),
                                    1 << shape.at(a, b),
                                    1 << shape.at(a, y)
                                    | 1 << shape.at(x, b)))
        self.edges = sum(1 << s for s in shape.squares
                         if 0 in shape.spot(s) or last in shape.spot(s))
        self.size = size

    def value(self, own: int, other: int) -> int:
        """What the board is worth for own."""
        score = 0
        for corner, cross, near in self.beside:
            if own & corner:
                score += 100
            elif other & corner:
                score -= 100
            else:
                score -= 45 * ((own & cross != 0) - (other & cross != 0))
                score -= 15 * ((own & near).bit_count()
                               - (other & near).bit_count())
        score += 6 * ((own & self.edges).bit_count()
                      - (other & self.edges).bit_count())
        if not self.level.expert:        # a novice counts pieces
            return score // 2 + 4 * (own.bit_count() - other.bit_count())
        mine = spread(own, other, self.shape).bit_count()
        theirs = spread(other, own, self.shape).bit_count()
        return score + 9 * (mine - theirs) - (own.bit_count()
                                              - other.bit_count())

    def search(self, own, other, depth, low, high, passed=False) -> int:
        self.nodes += 1
        if self.nodes > self.level.nodes or (
                self.halt and self.nodes % 64 == 0 and self.halt.is_set()):
            raise Stop
        moves = spread(own, other, self.shape)
        if not moves:
            if passed:
                return WIN * (own.bit_count() - other.bit_count())
            return -self.search(other, own, depth, -high, -low, True)
        if depth <= 0:
            return self.value(own, other)
        kept = self.table.get((own, other))
        first = 0
        if kept:
            deep, kind, score, first = kept
            if deep >= depth and (kind == 0 or kind == 1 and score >= high
                                  or kind == -1 and score <= low):
                return score
        order = [1 << s for s in bits(moves)]
        corners = [bit for bit in order
                   if any(bit == c for c, _, _ in self.beside)]
        if corners:
            order = corners + [bit for bit in order if bit not in corners]
        if first in order:
            order.remove(first)
            order.insert(0, first)
        best, choice, start = -WIN * 200, order[0], low
        for bit in order:
            flips = turned(own, other, bit, self.shape)
            score = -self.search(other & ~flips, own | flips | bit,
                                 depth - 1, -high, -low)
            if score > best:
                best, choice = score, bit
                if score > low:
                    low = score
                    if low >= high:
                        break
        kind = 1 if best >= high else -1 if best <= start else 0
        self.table[own, other] = depth, kind, best, choice
        return best

    def scores(self, moves: list[int], depth: int) -> dict[int, int]:
        """An exact value for each move."""
        found = {}
        for square in moves:
            bit = 1 << square
            flips = turned(self.own, self.other, bit, self.shape)
            found[square] = -self.search(
                self.other & ~flips, self.own | flips | bit, depth - 1,
                -WIN * 200, WIN * 200)
        return found

    def choose(self) -> int:
        moves = bits(spread(self.own, self.other, self.shape))
        if len(moves) == 1:
            return moves[0]
        self.dice.shuffle(moves)
        empty = (self.shape.full & ~(self.own | self.other)).bit_count()
        best = moves[0]
        # at once to the end if it is near, else deeper each time
        depths = [*range(1, min(self.level.depth, empty) + 1)]
        if empty <= self.level.end:
            depths = [*range(1, min(4, empty)), empty]
        for depth in depths:
            low, found = -WIN * 200, []
            try:
                for square in moves:
                    bit = 1 << square
                    flips = turned(self.own, self.other, bit, self.shape)
                    # with luck, moves of the same worth must be exact
                    score = -self.search(
                        self.other & ~flips, self.own | flips | bit,
                        depth - 1, -WIN * 200, -low + (5 if self.luck
                                                       else 0))
                    found.append((score, square))
                    low = max(low, score)
            except Stop:
                if found and found[0][1] == best:
                    best = max(found, key=lambda pair: pair[0])[1]
                break
            found.sort(key=lambda pair: -pair[0])
            moves = [square for _, square in found]
            best = moves[0]
            if self.luck:
                best = self.dice.choice(
                    [s for score, s in found if score >= found[0][0] - 4])
                moves.remove(best)
                moves.insert(0, best)
        return best


def choose(own, other, shape, level, seed=0, luck=False, halt=None) -> int:
    return Brain(own, other, shape, level, seed, luck, halt).choose()
