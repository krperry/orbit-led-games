"""Games of checkers and draughts: turns, draws, shots and practice.

This file knows nothing about sound, pictures or the keyboard.
"""
import datetime
import random

import shots
from brain import LEVELS, choose
from players import OVER, Turns
from rules import (BLACK, ENGLISH, KING, MAN, WHITE, Position, Rules, read)


class Checkers(Turns):
    """human is the side of the player, or 0 if two people play."""

    def __init__(self, seed=0, level=2, human=BLACK, rules: Rules = ENGLISH,
                 pace=0.6, start: Position | None = None) -> None:
        super().__init__(pace)
        self.dice = random.Random(seed)
        self.level = LEVELS[level - 1]
        self.human, self.rules = human, rules
        self.p = start or Position(rules)
        self.start = self.p.copy()
        self.record: list[tuple] = []    # (move, how it is written)
        self.keys = [self.p.key]
        self.quiet = [0]                 # moves without a man or a jump
        self.so_far: tuple = ()          # the squares of a jump at work
        self.winner, self.reason = 0, ""
        self.legal = self.p.moves()
        self.tell("start")
        self.go_on()

    @property
    def side(self) -> int:
        return self.p.side

    @property
    def computer(self) -> int:
        return -self.human

    @property
    def must_jump(self) -> bool:
        return bool(self.legal and self.legal[0][1])

    def cells(self) -> list[int]:
        """The board as you see it. In the middle of a jump the man already
        stands on its new square."""
        cells = list(self.p.cells)
        if self.so_far:
            piece = cells[self.so_far[0]]
            cells[self.so_far[0]] = 0
            cells[self.so_far[-1]] = piece
        return cells

    # ---- moves -----------------------------------------------------------
    def able(self) -> list[tuple]:
        """The moves that go on as the jump began."""
        count = len(self.so_far)
        return [m for m in self.legal if m[0][:count] == self.so_far]

    def play(self, start: int, to: int) -> bool:
        """One step or jump of a person, or a long jump at once if there is
        only one way."""
        if self.state == OVER or self.moving or self.side == self.computer:
            return False
        path = self.so_far or (start,)
        moves = [m for m in self.able() if m[0][0] == path[0]]
        if self.so_far and start != self.so_far[-1]:
            moves = []
        count = len(path)
        next_ones = [m for m in moves if m[0][count] == to]
        if next_ones:
            whole = [m for m in next_ones if len(m[0]) == count + 1]
            if whole:
                self.do(whole[0])
            else:
                self.so_far = (*path, to)
                self.tell("jump on", to)
            return True
        ends = [m for m in moves if m[0][-1] == to]
        if len({tuple(sorted(m[1])) for m in ends}) == 1:
            self.do(ends[0])
            return True
        self.tell("illegal", start, to, bool(ends))
        return False

    def do(self, move: tuple) -> None:
        p, side = self.p, self.side
        path, taken = move
        man = abs(p.cells[path[0]]) == MAN
        written = p.write(move)
        kings = sum(abs(p.cells[s]) == KING for s in taken)
        p.make(move)
        self.so_far = ()
        self.record.append((move, written))
        self.keys.append(p.key)
        self.quiet.append(0 if man or taken else self.quiet[-1] + 1)
        self.legal = p.moves()
        crowned = man and abs(p.cells[path[-1]]) == KING
        self.tell("moved", side, move, man, crowned, kings)
        self.look_for_the_end()
        self.go_on()

    def go_on(self) -> None:
        if self.state != OVER and self.side == self.computer:
            self.later()

    def step(self) -> None:
        if self.state == OVER or self.side != self.computer:
            return
        work = (list(self.p.cells), self.side, self.rules, self.level,
                self.dice.randrange(10 ** 9), self.keys[:-1])
        self.think(lambda: choose(*work), self.answer)

    def answer(self, move: tuple) -> None:
        if self.state != OVER:
            self.do(move)

    # ---- the end ---------------------------------------------------------
    def finish(self, winner: int, reason: str) -> None:
        self.state, self.winner, self.reason = OVER, winner, reason
        self.wait, self.so_far = 0.0, ()
        self.tell("game over", winner, reason)

    def look_for_the_end(self) -> None:
        p = self.p
        if not self.legal:
            self.finish(-p.side, "no man left" if not p.men(p.side)
                        else "no move left")
        elif self.keys.count(p.key) >= 3:
            self.finish(0, "three times the same board")
        elif self.quiet[-1] >= 2 * self.rules.quiet:
            self.finish(0, f"{self.rules.quiet} moves of each side with "
                        "kings only and no jump")
        elif self.few() and self.quiet[-1] >= 2 * self.few():
            self.finish(0, f"{self.few()} moves of each side in this "
                        "ending")

    def few(self) -> int:
        """In draughts, a king against at most three men with a king is a
        draw after 16 moves of each side, or 5 against two or one."""
        p = self.p
        if not self.rules.flying:
            return 0
        for side in (BLACK, WHITE):
            alone, others = p.men(side), p.men(-side)
            if len(alone) == 1 == len(p.men(side, KING)) \
                    and len(others) <= 3 and p.men(-side, KING):
                return 16 if len(others) == 3 else 5
        return 0

    def resign(self) -> bool:
        if self.state == OVER or self.moving:
            return False
        self.finish(-self.side, "resigned")
        return True

    def undo(self) -> bool:
        """Take back a jump at work, or the last move, and with a computer
        also its answer."""
        count = 2 if self.computer else 1
        if self.state == OVER or self.moving:
            return False
        if self.so_far:
            self.so_far = ()
        elif len(self.record) < count:
            return False
        else:
            for _ in range(count):
                self.p.unmake()
                for kept in (self.record, self.keys, self.quiet):
                    kept.pop()
            self.legal = self.p.moves()
        self.tell("undone")
        return True

    # ---- the past --------------------------------------------------------
    def at(self, count: int) -> Position:
        """The position after so many moves."""
        p = self.start.copy()
        for move, _ in self.record[:count]:
            p.make(move)
        return p

    def moves_text(self) -> str:
        """1. 11-15 23-19 2. 8-11, and so on."""
        parts = []
        for i, (_, written) in enumerate(self.record):
            if i % 2 == 0:
                parts.append(f"{i // 2 + 1}.")
            parts.append(written)
        return " ".join(parts)

    def pdn(self, first: str, second: str, date: datetime.date) -> str:
        """The usual text for programs of checkers. 1-0 means that the
        side which began has won. No names of people."""
        begins = self.rules.first
        names = {begins: first, -begins: second}
        result = "*"
        if self.state == OVER:
            result = "1/2-1/2" if not self.winner else \
                "1-0" if self.winner == begins else "0-1"
        tags = [("Event", "LED Checkers"),
                ("Date", date.strftime("%Y.%m.%d")),
                ("Black", names[BLACK]), ("White", names[WHITE]),
                ("Result", result), ("GameType", str(self.rules.number))]
        lines, line = [], ""
        for word in [*self.moves_text().split(), result]:
            if len(line) + len(word) > 78:
                lines.append(line)
                line = ""
            line = f"{line} {word}".strip()
        return "\n".join([*(f'[{name} "{value}"]' for name, value in tags),
                          "", *lines, line, ""])


class Shots(Checkers):
    """Find the move that wins two men."""

    def __init__(self, count=5, seed=0) -> None:
        self.count = count
        self.todo = random.Random(seed).sample(shots.SHOTS, count)
        self.asked = self.good = self.tries = 0
        super().__init__(seed, human=0, start=read(self.todo[0]))
        self.take_events()
        self.next()

    def next(self) -> None:
        if self.asked == self.count:
            self.state = OVER
            self.tell("shots over", self.good)
            return
        self.p = read(self.todo[self.asked])
        self.legal, self.so_far = self.p.moves(), ()
        self.asked += 1
        self.tries = 0
        self.best = shots.shot(self.p)
        self.tell("shot", self.asked, self.side)

    def play(self, start: int, to: int) -> bool:
        """A move that wins nothing counts as refused."""
        tries = self.tries
        return super().play(start, to) and self.tries <= tries

    def do(self, move: tuple) -> None:
        if move != self.best:
            self.so_far = ()
            self.tries += 1
            self.tell("wrong", move)
            return
        self.good += self.tries == 0
        self.solve()

    def show(self) -> None:
        """Give up: the answer is told."""
        if self.state != OVER:
            self.tries += 1
            self.solve()

    def solve(self) -> None:
        p, words = self.p.copy(), []
        p.make(self.best)
        line = (self.best, *shots.best_line(p, shots.DEEP)[1])
        p = self.p.copy()
        for move in line:
            words.append(p.write(move))
            p.make(move)
        self.tell("solved", tuple(words), self.tries)
        self.next()


class Jumps(Checkers):
    """One man of yours and a long jump. Type or choose each square."""

    def __init__(self, count=5, seed=0, rules: Rules = ENGLISH) -> None:
        self.count = count
        self.asked = self.good = self.tries = 0
        super().__init__(seed, human=0, rules=rules)
        self.take_events()
        self.next()

    def next(self) -> None:
        if self.asked == self.count:
            self.state = OVER
            self.tell("jumps over", self.good)
            return
        while True:
            cells = [0] * self.p.count
            squares = self.dice.sample(range(self.p.count), 9)
            cells[squares[0]] = KING
            for square in squares[1:]:
                cells[square] = -MAN
            p = Position(self.rules, cells, BLACK)
            jumps = p.jumps()
            if len(jumps) == 1 and 3 <= len(jumps[0][1]) <= 5:
                break
        self.p, self.legal, self.so_far = p, jumps, ()
        self.asked += 1
        self.tries = 0
        self.tell("chain", self.asked, len(jumps[0][1]))

    def play(self, start: int, to: int) -> bool:
        path = self.legal[0][0]
        count = len(self.so_far) or 1
        if self.state == OVER:
            return False
        if to != path[count] or start != path[count - 1]:
            self.tries += 1
            self.tell("wrong", ((start, to), ()))
            return False
        self.so_far = path[:count + 1]
        if len(self.so_far) < len(path):
            self.tell("jump on", to)
            return True
        self.good += self.tries == 0
        self.tell("solved", (self.p.write(self.legal[0]),), self.tries)
        self.next()
        return True

    def show(self) -> None:
        if self.state != OVER:
            self.tries += 1
            self.tell("solved", (self.p.write(self.legal[0]),), self.tries)
            self.next()


class Numbers(Turns):
    """Find a square by its number."""

    def __init__(self, count=8, seed=0, rules: Rules = ENGLISH) -> None:
        super().__init__()
        self.dice, self.count, self.rules = random.Random(seed), count, rules
        self.asked = self.good = 0
        self.ask()

    def ask(self) -> None:
        self.square = self.dice.randrange(self.rules.size ** 2 // 2)
        self.asked += 1
        self.tell("asked", self.square)

    def reply(self, square: int) -> None:
        if self.state == OVER:
            return
        right = square == self.square
        self.good += right
        self.tell("checked", right, square, self.square)
        if self.asked == self.count:
            self.state = OVER
            self.tell("numbers over", self.good)
        else:
            self.ask()
