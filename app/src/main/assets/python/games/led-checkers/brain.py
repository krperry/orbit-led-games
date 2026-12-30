"""How the computer looks ahead in checkers and in draughts.

It counts positions and not time, so the same seed gives the same game on
every computer.
"""
import random
from typing import NamedTuple

from rules import BLACK, KING, Position

WIN = 100000


class Level(NamedTuple):
    depth: int
    nodes: int                           # positions at most
    noise: int                           # luck, in hundredths of a man


# The original has the levels 1 and 2
LEVELS = [Level(2, 2000, 60), Level(5, 8000, 12), Level(7, 20000, 5),
          Level(9, 50000, 2), Level(14, 130000, 0), Level(20, 330000, 0)]


class Stop(Exception):
    pass


class Brain:
    def __init__(self, p: Position, level: Level, seed: int = 0,
                 before=()) -> None:
        self.p, self.level = p, level
        self.dice = random.Random(seed)
        self.before = set(before)        # positions that were there
        self.nodes, self.score = 0, 0
        self.table: dict = {}
        size, half = p.rules.size, p.rules.size // 2
        self.king = 330 if p.rules.flying else 145
        # a man is worth more farther on, and on its own back row
        self.black = []
        for square in range(p.count):
            row = square // half
            middle = 4 if 1 <= square % half <= half - 2 else 0
            self.black.append(100 + (12 if row == 0 else 2 * row) + middle
                              + (10 if row == size - 2 else 0))
        self.white = self.black[::-1]
        self.center = [
            min(len(line) for line in rays if line) * 2
            + sum(1 for line in rays if line) for rays in p.rays]

    def value(self) -> int:
        """What the position is worth for the side that moves."""
        score = black = white = 0
        for square, piece in enumerate(self.p.cells):
            if not piece:
                continue
            if piece == 1:
                score += self.black[square]
                black += 1
            elif piece == -1:
                score -= self.white[square]
                white += 1
            elif piece == KING:
                score += self.king + self.center[square]
                black += 1
            else:
                score -= self.king + self.center[square]
                white += 1
        # whoever is ahead likes to trade
        score += (black - white) * 60 // (black + white)
        return score if self.p.side == BLACK else -score

    def search(self, depth: int, low: int, high: int, ply: int) -> int:
        self.nodes += 1
        if self.nodes > self.level.nodes:
            raise Stop
        p = self.p
        jumps = p.jumps()
        if depth <= 0 and not jumps or ply > 40:
            return self.value()
        moves = jumps or p.moves()
        if not moves:
            return ply - WIN
        key = p.key
        if ply and key in self.before:
            return 0
        kept = self.table.get(key)
        first = None
        if kept:
            deep, kind, score, first = kept
            if deep >= depth and abs(score) < WIN - 100 and (
                    kind == 0 or kind == 1 and score >= high
                    or kind == -1 and score <= low):
                return score
        if first in moves:
            moves.remove(first)
            moves.insert(0, first)
        best, choice, start = -WIN, moves[0], low
        for move in moves:
            p.make(move)
            try:
                score = -self.search(depth - 1, -high, -low, ply + 1)
            finally:
                p.unmake()
            if score > best:
                best, choice = score, move
                low = max(low, score)
                if low >= high:
                    break
        kind = 1 if best >= high else -1 if best <= start else 0
        self.table[key] = depth, kind, best, choice
        return best

    def choose(self) -> tuple:
        p = self.p
        moves = p.moves()
        if len(moves) == 1:
            return moves[0]
        self.dice.shuffle(moves)
        noise = self.level.noise
        luck = {move: self.dice.randint(-noise, noise) for move in moves}
        best = moves[0]
        for depth in range(1, self.level.depth + 1):
            scores = {}
            low = -WIN
            try:
                for move in moves:
                    p.make(move)
                    try:
                        score = -self.search(depth - 1, -WIN,
                                             -low + 2 * noise, 1)
                    finally:
                        p.unmake()
                    scores[move] = score + luck[move]
                    low = max(low, score)
            except Stop:
                if scores and next(iter(scores)) == best:
                    # the best move so far was looked at first
                    best = max(scores, key=scores.get)
                break
            moves.sort(key=lambda m: -scores[m])
            best, self.score = moves[0], scores[moves[0]]
            if abs(self.score) > WIN - 100:
                break
        return best


def choose(cells, side, rules, level, seed=0, before=()) -> tuple:
    """The computer's move. It works on its own copy of the board."""
    return Brain(Position(rules, cells, side), level, seed, before).choose()
