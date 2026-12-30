"""How the computer chooses its moves: it looks ahead, with alpha-beta.

It counts the positions it looks at and not the time, so the same position,
level and seed always give the same move.
"""
import random
from typing import NamedTuple

from rules import (BLACK, KING, PAWN, SQUARES, TABLES, WHITE, WORTH,
                   Position, mirror)

MATE = 30000


class Level(NamedTuple):
    depth: int                 # moves ahead
    nodes: int                 # positions at most
    noise: int                 # luck, in hundredths of a pawn
    swaps: bool = True         # does it look at captures to the end?


# 1 to 3 are those of the original; 4 to 8 are for the new games
LEVELS = (Level(1, 3000, 60), Level(2, 8000, 20), Level(3, 20000, 8),
          Level(4, 40000, 4), Level(5, 80000, 2), Level(8, 160000, 0),
          Level(10, 320000, 0), Level(12, 640000, 0))


class Stop(Exception):
    """All positions of this level are used up."""


def pawns(position: Position) -> int:
    """Free pawns are good, doubled ones are bad. For white."""
    b, total = position.b, 0
    files = {WHITE: [0] * 12, BLACK: [0] * 12}
    found = {WHITE: [], BLACK: []}
    for square in SQUARES[8:56]:
        piece = b[square]
        if piece == 1 or piece == -1:
            files[piece][square % 10] += 1
            found[piece].append(square)
    for side in (WHITE, BLACK):
        value = 0
        for square in found[side]:
            file, rank = square % 10, square // 10
            if files[side][file] > 1:
                value -= 9
            if not files[side][file - 1] and not files[side][file + 1]:
                value -= 10
            if not any(abs(s % 10 - file) < 2 and
                       (s // 10 - rank) * side > 0 for s in found[-side]):
                far = rank - 2 if side == WHITE else 9 - rank
                value += 6 * far + 2 * far * far
        total += value * side
    return total


class Brain:
    def __init__(self, position: Position, level: Level, seed: int = 0,
                 before: dict | None = None) -> None:
        self.p, self.level = position, level
        self.dice = random.Random(seed)
        self.nodes = 0
        self.table: dict[int, tuple] = {}
        self.pawn_table: dict[int, int] = {}
        self.killers = [[None, None] for _ in range(64)]
        self.history: dict[tuple, int] = {}
        self.seen = dict(before or {})   # positions of the game so far
        self.score = 0

    # ---- how good is it? -------------------------------------------------
    def value(self) -> int:
        """For the side that moves, in hundredths of a pawn."""
        p = self.p
        score, big = p.score, p.big
        white, black = p.kings[WHITE], p.kings[BLACK]
        share = min(1.0, big / 5200)     # 1 in the opening, 0 at the end
        early, late = TABLES[KING], TABLES[7]
        score += int(share * (early[white] - early[mirror(black)])
                     + (1 - share) * (late[white] - late[mirror(black)]))
        key = 0
        for square in SQUARES[8:56]:
            piece = p.b[square]
            if piece == 1 or piece == -1:
                key = (key * 131 + square * piece) & 0xFFFFFFFFFFFFFFF
        if key not in self.pawn_table:
            self.pawn_table[key] = pawns(p)
        score += self.pawn_table[key]
        if big < 2600 and abs(score) > 250:      # drive the king away
            lost = black if score > 0 else white
            file, rank = lost % 10 - 1, lost // 10 - 2
            edge = max(abs(file - 3.5), abs(rank - 3.5))
            near = max(abs(white % 10 - black % 10),
                       abs(white // 10 - black // 10))
            score += int(edge * 22 - near * 9) * (1 if score > 0 else -1)
        return score * p.side + 8

    # ---- looking ahead ---------------------------------------------------
    def order(self, moves: list, first, ply: int) -> list:
        b, history = self.p.b, self.history
        killers = self.killers[ply] if ply < 64 else ()

        def rank(move):
            if move == first:
                return 1 << 30
            taken = abs(b[move[1]])
            if taken or move[2]:
                return (1 << 20) + WORTH[taken] * 10 + WORTH[move[2]] \
                    - abs(b[move[0]])
            if move in killers:
                return 1 << 19
            return history.get(move, 0)
        moves.sort(key=rank, reverse=True)
        return moves

    def quiet(self, low: int, high: int) -> int:
        """Only captures, until nothing hangs."""
        self.nodes += 1
        if self.nodes > self.level.nodes:
            raise Stop
        best = self.value()
        if best >= high or not self.level.swaps:
            return best
        low = max(low, best)
        p = self.p
        for move in self.order(p.tries(captures=True), None, 64):
            if best + WORTH[abs(p.b[move[1]])] + WORTH[move[2]] + 180 < low:
                continue                 # even this would not be enough
            try:
                score = -self.quiet(-high, -low) if p.make(move) else None
            finally:
                p.unmake()
            if score is not None and score > best:
                best = score
                low = max(low, score)
                if low >= high:
                    break
        return best

    def search(self, depth: int, low: int, high: int, ply: int,
               skipped: bool = False) -> int:
        p = self.p
        if ply and (p.half >= 100 or self.seen.get(p.key) or p.big < 400
                    and not any(abs(p.b[s]) == PAWN for s in SQUARES)
                    and p.too_few()):
            return 0                     # a draw, or it could become one
        check = p.in_check()
        if check:
            depth += 1
        if depth <= 0:
            return self.quiet(low, high)
        self.nodes += 1
        if self.nodes > self.level.nodes:
            raise Stop
        known = self.table.get(p.key)
        first = None
        if known:
            far, kind, score, first = known
            if far >= depth and ply and abs(score) < MATE - 200 and (
                    kind == 0 or kind == 1 and score >= high
                    or kind == -1 and score <= low):
                return score
        if depth >= 3 and not check and not skipped and ply \
                and p.big > 1200 and self.value() >= high:
            # what if we did nothing? If that is good enough, a move is too
            kept = p.passing, p.key
            p.side, p.passing = -p.side, 0
            p.key ^= 0x5A5A5A5A
            try:
                score = -self.search(depth - 3, -high, -high + 1, ply + 1,
                                     True)
            finally:
                p.side = -p.side
                p.passing, p.key = kept
            if score >= high and score < MATE - 200:
                return score
        best, best_move, start = -MATE * 2, None, low
        key = p.key
        self.seen[key] = self.seen.get(key, 0) + 1
        try:
            for i, move in enumerate(self.order(p.tries(), first, ply)):
                if not p.make(move):
                    p.unmake()
                    continue
                try:
                    if best_move is None:
                        score = -self.search(depth - 1, -high, -low, ply + 1)
                    else:
                        less = 1 if depth >= 3 and i > 5 and not check \
                            and not p.undo[-1][2] else 0
                        score = -self.search(depth - 1 - less, -low - 1,
                                             -low, ply + 1)
                        if score > low and (less or score < high):
                            score = -self.search(depth - 1, -high, -low,
                                                 ply + 1)
                finally:
                    p.unmake()
                if score > best:
                    best, best_move = score, move
                    low = max(low, score)
                    if low >= high:
                        if not p.b[move[1]] and ply < 64:
                            self.killers[ply] = [move, self.killers[ply][0]]
                            self.history[move] = self.history.get(
                                move, 0) + depth * depth
                        break
        finally:
            self.seen[key] -= 1
        if best_move is None:
            return ply - MATE if check else 0
        kind = 1 if best >= high else -1 if best <= start else 0
        self.table[key] = depth, kind, best, best_move
        return best

    def choose(self) -> tuple | None:
        """The best move, deeper and deeper until the level says stop."""
        p = self.p
        moves = p.moves()
        if not moves:
            return None
        if len(moves) == 1:
            return moves[0]
        self.dice.shuffle(moves)
        luck = {m: self.dice.randint(0, self.level.noise) for m in moves}
        moves = self.order(moves, None, 0)
        best = moves[0]
        depth = 0
        size = len(p.undo)
        for depth in range(1, self.level.depth + 1):
            rated, low = [], -MATE * 2
            try:
                for move in moves:
                    p.make(move)
                    gain = luck[move]
                    score = -self.search(depth - 1, -MATE * 2,
                                         -(low - gain), 1) + gain
                    p.unmake()
                    rated.append((score, move))
                    low = max(low, score)
            except Stop:
                while len(p.undo) > size:
                    p.unmake()
                if rated:                # the best one of before was first
                    self.score, best = max(rated, key=lambda one: one[0])
                break
            self.score, best = max(rated, key=lambda one: one[0])
            moves.sort(key=lambda m: m != best)
            if abs(self.score) > MATE - 200:
                break
        return best


def choose(text: str, level: Level, seed: int, before: dict) -> tuple:
    """Works on its own copy of the position, beside the game."""
    return Brain(Position(text), level, seed, before).choose()
