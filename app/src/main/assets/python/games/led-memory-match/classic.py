"""The four games of Bandai's Pair Match, after its manual.

32 panels lie in six rows of six without the corners. Behind them are eight
sounds, each four times.
"""
import random

from game import Pairs, deal, grid

CORNERS = ((0, 0), (0, 5), (5, 0), (5, 5))
PLACES = [p for p in grid(6, 6) if p not in CORNERS]
SOUNDS = 8
RED, GREEN = 0, 1
MATCHING, SANDWICH, BRIDGE, SQUARE = "1234"
WAYS = ((0, 1), (1, 0), (1, 1), (1, -1))
READY = "ready"


class PairMatch(Pairs):
    def __init__(self, kind=MATCHING, two=False, seed=0, level=1,
                 pace=1.2) -> None:
        dice = random.Random(seed)
        hides = deal(dice, 32, list(range(SOUNDS)))
        super().__init__(PLACES, hides, ("Red", "Green"),
                         None if two else GREEN, seed, level, pace,
                         close=pace)
        self.kind = kind
        self.state = READY
        if not two:
            self.begin(GREEN)            # the machine goes first

    def start(self, seat: int) -> None:
        """With two players, the first to press START begins."""
        if self.state == READY:
            self.begin(seat)

    # ---- the special rules -----------------------------------------------
    def after_match(self, pair) -> None:
        mine = self.actor
        if self.kind == SANDWICH:
            taken = self.sandwiched(pair, mine)
            for place in taken:
                self.owner[place] = mine
            if taken:
                self.tell("sandwich", mine, taken)
        elif self.kind == BRIDGE and self.bridge(mine):
            self.finish("bridge", mine)
        elif self.kind == SQUARE and self.square(mine):
            self.finish("square", mine)

    def sandwiched(self, pair, mine: int) -> list[tuple]:
        """Rows of the other colour between a new panel and an old one."""
        found = set()
        for row, column in pair:
            for dr, dc in WAYS:
                for sign in (1, -1):
                    line, r, c = [], row, column
                    while True:
                        r, c = r + dr * sign, c + dc * sign
                        owner = self.owner.get((r, c))
                        if owner is None:
                            break
                        if owner == mine:
                            found.update(line)
                            break
                        line.append((r, c))
        return sorted(found)

    def bridge(self, mine: int) -> bool:
        """Side by side from one edge to the opposite one."""
        lit = {p for p, owner in self.owner.items() if owner == mine}
        for axis in (0, 1):
            reached = [p for p in lit if p[axis] == 0]
            seen = set(reached)
            while reached:
                row, column = reached.pop()
                for near in ((row + 1, column), (row - 1, column),
                             (row, column + 1), (row, column - 1)):
                    if near in lit and near not in seen:
                        seen.add(near)
                        reached.append(near)
            if any(p[axis] == 5 for p in seen):
                return True
        return False

    def square(self, mine: int) -> bool:
        """Two by two, and nothing more of this colour beside it."""
        lit = {p for p, owner in self.owner.items() if owner == mine}
        for row, column in lit:
            block = {(row + r, column + c) for r in (0, 1) for c in (0, 1)}
            around = {(r + dr, c + dc) for r, c in block for dr, dc in (
                (0, 1), (1, 0), (0, -1), (-1, 0))} - block
            if block <= lit and not around & lit:
                return True
        return False

    def worth(self, place):
        """The machine prefers panels that help it in this game."""
        if self.level == 0 or self.kind == MATCHING:
            return 0
        if self.kind == SANDWICH:
            return len(self.sandwiched([place], GREEN))
        row, column = place
        near = ((row + 1, column), (row - 1, column), (row, column + 1),
                (row, column - 1))
        return sum(self.owner.get(p) == GREEN for p in near)
