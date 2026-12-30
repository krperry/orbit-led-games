"""Looks for a way to leave few lights. The hints and the tests use it.

A position is one number with a bit for each light, which is fast. The search
goes on from the best positions after each jump, and forgets the others. So it
finds good ways soon, but it cannot prove that there is none.
"""
import random

from boards import Board, Place

Jump = tuple[Place, str]


class Solver:
    def __init__(self, board: Board, corners: bool) -> None:
        self.bits = {place: 1 << i for i, place in enumerate(board.places)}
        self.jumps = []                  # three bits, and what it is called
        middle = ((board.wide - 1) / 2, (board.high - 1) / 2)
        self.far = {self.bits[p]: abs(p[0] - middle[0]) ** 2
                    + abs(p[1] - middle[1]) ** 2 for p in board.places}
        for (x, y), start in self.bits.items():
            for way, (dx, dy) in board.ways(corners).items():
                over = self.bits.get((x + dx, y + dy))
                end = self.bits.get((x + 2 * dx, y + 2 * dy))
                if over and end:
                    self.jumps.append((start, over, end, ((x, y), way)))

    def position(self, dots) -> int:
        return sum(self.bits[place] for place in dots)

    def search(self, dots, width: int = 200, seed: int = 0) -> list[Jump]:
        """The jumps of the best way that was found."""
        dice = random.Random(seed)
        # Lights at the edge are hard to get rid of, so they go first.
        cost = {bit: far + 2 + dice.random() * 2
                for bit, far in self.far.items()}
        moves = [(start | over, end, start | over | end,
                  cost[end] - cost[start] - cost[over], name)
                 for start, over, end, name in self.jumps]
        now = {self.position(dots): (0.0, None)}
        while True:
            after: dict[int, tuple] = {}
            for lights, (value, path) in now.items():
                for need, end, change, gain, name in moves:
                    if lights & need == need and not lights & end:
                        new = lights ^ change
                        if new not in after:
                            after[new] = value + gain, (name, path)
            if not after:
                break
            if len(after) > width:
                best = sorted(after.items(), key=lambda one: one[1][0]
                              + dice.random() * 3)
                after = dict(best[:width])
            now = after
        path, found = min(now.values(), key=lambda one: one[0])[1], []
        while path:
            found.append(path[0])
            path = path[1]
        return found[::-1]
