"""Games of chess: turns, clocks, draws, puzzles and endings.

This file knows nothing about sound, pictures or the keyboard.
"""
import datetime
import random

import puzzles
from brain import LEVELS, Level, choose
from engine import TICK
from players import OVER, Turns
from rules import (BLACK, KING, QUEEN, ROOK, SQUARES, START, WHITE, Position)

ENDINGS = {"queen": (QUEEN,), "rook": (ROOK,), "two rooks": (ROOK, ROOK)}
QUICKLY = Level(6, 60000, 0)             # for puzzles and endings


class Chess(Turns):
    """human is the side of the player against the computer, or 0 if two
    people play."""

    def __init__(self, seed=0, level=2, human=WHITE, start=START,
                 clock=0.0, bonus=0.0, pace=0.6, brain=None) -> None:
        super().__init__(pace)
        self.dice = random.Random(seed)
        self.level = brain or LEVELS[level - 1]
        self.human = human
        self.p = Position(start)
        self.start = start
        self.record: list[tuple] = []    # (move, short notation, men taken)
        self.keys = [self.p.key]         # all positions of the game
        self.clocked, self.bonus = clock > 0, bonus
        self.clock = {WHITE: float(clock), BLACK: float(clock)}
        self.result, self.reason = "*", ""
        self.legal = self.p.moves()
        self.tell("start")
        self.go_on()

    @property
    def side(self) -> int:
        return self.p.side

    @property
    def computer(self) -> int:
        """The side of the computer, or 0."""
        return -self.human

    # ---- moves -----------------------------------------------------------
    def play(self, move: tuple) -> bool:
        """The move of a person."""
        if self.state == OVER or self.moving or self.side == self.computer:
            return False
        if move not in self.legal:
            self.tell("illegal", move)
            return False
        self.do(move)
        return True

    def do(self, move: tuple) -> None:
        p, side = self.p, self.side
        piece, short = abs(p.b[move[0]]), p.san(move)
        taken = abs(p.b[move[1]])
        if piece == 1 and move[0] % 10 != move[1] % 10 and not taken:
            taken = 1                    # in passing
        p.make(move)
        self.record.append((move, short, taken))
        self.keys.append(p.key)
        self.legal = p.moves()
        if self.clocked:
            self.clock[side] += self.bonus
        self.tell("moved", side, move, piece, taken, p.in_check())
        self.look_for_the_end()
        self.go_on()

    def go_on(self) -> None:
        if self.state != OVER and self.side == self.computer:
            self.later()

    def step(self) -> None:
        """The computer thinks, on its own copy of the position."""
        if self.state == OVER or self.side != self.computer:
            return
        level = self.level
        if self.clocked:                 # about 100000 positions a second
            left = self.clock[self.side] / 40 + self.bonus * 0.6
            level = level._replace(nodes=min(level.nodes, max(
                1500, int(left * 60000))))
        before = {key: 1 for key in self.keys[:-1]}
        work = self.p.text(), level, self.dice.randrange(10 ** 9), before
        self.think(lambda: choose(*work), self.answer)

    def answer(self, move: tuple) -> None:
        if self.state != OVER:
            self.do(move)

    # ---- the end ---------------------------------------------------------
    def finish(self, winner: int, reason: str) -> None:
        self.state, self.reason = OVER, reason
        self.wait = 0.0
        self.result = {WHITE: "1-0", BLACK: "0-1", 0: "1/2-1/2"}[winner]
        self.tell("game over", winner, reason)

    @property
    def times(self) -> int:
        """How often this position has been there."""
        return self.keys.count(self.p.key)

    def look_for_the_end(self) -> None:
        """These ends come by themselves. FIDE lets a player claim a draw
        after three times or 50 moves, and ends the game after five times or
        75 moves."""
        p = self.p
        if not self.legal:
            if p.in_check():
                self.finish(-p.side, "checkmate")
            else:
                self.finish(0, "stalemate")
        elif p.too_few():
            self.finish(0, "too few men")
        elif self.times >= 5:
            self.finish(0, "five times the same position")
        elif p.half >= 150:
            self.finish(0, "75 moves without a capture or a pawn move")
        elif self.computer and p.side == self.computer and (
                self.times >= 3 or p.half >= 100):
            self.claim(self.computer)    # the computer always claims

    def claim(self, side: int = 0) -> bool:
        """A draw, if this position came for the third time, or 50 moves
        of both sides went by without a capture or a pawn move."""
        if self.state == OVER or self.moving:
            return False
        if self.times >= 3:
            self.finish(0, "three times the same position")
        elif self.p.half >= 100:
            self.finish(0, "50 moves without a capture or a pawn move")
        else:
            self.tell("no claim")
            return False
        return True

    def resign(self) -> bool:
        if self.state == OVER or self.moving:
            return False
        self.finish(-self.side, "resigned")
        return True

    def undo(self) -> bool:
        """Take back the last move, and with a computer also its answer."""
        count = 2 if self.computer else 1
        if self.state == OVER or self.moving or len(self.record) < count:
            return False
        for _ in range(count):
            self.p.unmake()
            self.record.pop()
            self.keys.pop()
        self.legal = self.p.moves()
        self.tell("undone")
        return True

    def tick(self) -> None:
        super().tick()
        if self.clocked and self.state != OVER and self.record:
            # the clock starts after the first move
            side = self.side
            before = int(self.clock[side])
            self.clock[side] -= TICK
            if self.clock[side] <= 1e-6:
                self.clock[side] = 0.0
                winner = 0 if self.p.alone(-side) else -side
                self.finish(winner, "time")
            elif int(self.clock[side]) < before and before in (
                    60, 30, 10, 5, 4, 3, 2, 1):
                self.tell("time left", side, before)

    # ---- the past --------------------------------------------------------
    def at(self, count: int) -> Position:
        """The position after so many moves."""
        p = Position(self.start)
        for move, *_ in self.record[:count]:
            p.make(move)
        return p

    def taken(self, side: int) -> list[int]:
        """The men that this side has taken, the best first."""
        first = Position(self.start).side
        return sorted((taken for i, (_, _, taken) in enumerate(self.record)
                       if taken and (first if i % 2 == 0 else -first)
                       == side), reverse=True)

    def moves_text(self) -> str:
        """1. e4 e5 2. Nf3, and so on."""
        p = Position(self.start)
        number, side = p.full, p.side
        parts = []
        for i, (_, short, _) in enumerate(self.record):
            if side == WHITE:
                parts.append(f"{number}.")
            elif i == 0:
                parts.append(f"{number}...")
            parts.append(short)
            if side == BLACK:
                number += 1
            side = -side
        return " ".join(parts)

    def pgn(self, white: str, black: str, date: datetime.date) -> str:
        """The usual text for chess programs. No names of people."""
        tags = [("Event", "LED Chess"), ("Site", "?"),
                ("Date", date.strftime("%Y.%m.%d")), ("Round", "-"),
                ("White", white), ("Black", black), ("Result", self.result)]
        if self.start != START:
            tags += [("SetUp", "1"), ("FEN", self.start)]
        lines, line = [], ""
        for word in [*self.moves_text().split(), self.result]:
            if len(line) + len(word) > 78:
                lines.append(line)
                line = ""
            line = f"{line} {word}".strip()
        return "\n".join([*(f'[{name} "{value}"]' for name, value in tags),
                          "", *lines, line, ""])


def ending(kind: str, seed: int) -> str:
    """White has a king and strong men against a king alone."""
    dice = random.Random(seed)
    while True:
        men = [*ENDINGS[kind], KING, -KING]
        places = dice.sample(SQUARES, len(men))
        rows = {square: 0 for square in SQUARES} | dict(zip(places, men))
        text = "/".join("".join(
            {0: "1", KING: "K", -KING: "k", QUEEN: "Q", ROOK: "R"}[
                rows[r * 10 + f + 21]] for f in range(8))
            for r in range(7, -1, -1))
        for count in range(8, 1, -1):
            text = text.replace("1" * count, str(count))
        p = Position(f"{text} w - - 0 1")
        king = p.kings[BLACK]
        # nothing may hang, and the kings stand apart
        if p.in_check(BLACK) or p.in_check(WHITE) or any(
                max(abs(s % 10 - king % 10), abs(s // 10 - king // 10)) < 3
                for s in places if s != king):
            continue
        return p.text()


class Ending(Chess):
    def __init__(self, kind="queen", seed=0, **how) -> None:
        super().__init__(seed, start=ending(kind, seed), brain=QUICKLY,
                         **how)


class Puzzles(Chess):
    """Mate in one or two moves, from positions in puzzles.py."""

    def __init__(self, moves=1, count=5, seed=0) -> None:
        self.need, self.count = moves, count
        pool = puzzles.ONE if moves == 1 else puzzles.TWO
        self.todo = random.Random(seed).sample(pool, count)
        self.solved = self.asked = self.tries = 0
        super().__init__(seed, start=self.todo[0], human=0)
        self.take_events()
        self.next()

    def next(self) -> None:
        if self.asked == self.count:
            self.state = OVER
            self.tell("puzzles over", self.solved)
            return
        self.start = self.todo[self.asked]
        self.p = Position(self.start)
        self.legal, self.record = self.p.moves(), []
        self.keys = [self.p.key]
        self.asked += 1
        self.tries, self.mover = 0, self.p.side
        self.answer_ = self.best()
        self.tell("puzzle", self.asked, self.p.side)

    def best(self) -> tuple:
        """The move that mates in time."""
        return next(m for m in self.legal if self.mates(m, self.need))

    def mates(self, move: tuple, need: int) -> bool:
        p = self.p
        p.make(move)
        replies = p.moves()
        good = p.in_check() if not replies else need > 1
        if replies and need > 1:
            for reply in replies:
                p.make(reply)
                good = any(self.mates(m, need - 1) for m in p.moves())
                p.unmake()
                if not good:
                    break
        p.unmake()
        return good

    def play(self, move: tuple) -> bool:
        if self.state == OVER or self.moving:
            return False
        if move not in self.legal:
            self.tell("illegal", move)
            return False
        left = self.need - len(self.record) // 2
        if not self.mates(move, left):
            self.tries += 1
            self.tell("wrong", move)
            return False
        self.do(move)
        return True

    def go_on(self) -> None:
        if self.p.side != getattr(self, "mover", self.p.side) \
                and self.state != OVER:
            self.later()

    def step(self) -> None:
        """The other side answers with any move."""
        if self.legal:
            self.do(self.dice.choice(self.legal))

    def finish(self, winner: int, reason: str) -> None:
        self.solved += self.tries == 0
        self.tell("solved", self.tries)
        self.next()

    def show(self) -> None:
        """Give up: the move is told."""
        if self.state != OVER and not self.record:
            self.tries += 1
            self.tell("shown", self.answer_)
