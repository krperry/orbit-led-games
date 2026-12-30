"""Darts on a full board: 301, 501, cricket, around the clock, practice.

You choose a target. Then a mark swings from left to right over it, and you
stop it; then another one from below to above. Where they stop, the dart
lands. This file knows nothing about sound, pictures or the keyboard.
"""
import random

from board import BULL, NUMBERS, finish, hit, middle, worth
from engine import TICK
from players import OVER, Turns

REACH = 60.0                             # the marks swing so far, in mm
SWEEP = {"slow": 2.0, "regular": 1.4, "fast": 0.9}   # seconds one way
WOBBLE = {"off": 0.0, "small": 5.0, "large": 12.0}   # of the hand, in mm
SKILL = (38.0, 20.0, 9.0)                # of the computer, in mm
CRICKET = (20, 19, 18, 17, 16, 15, BULL)
CLOCK = (*range(1, 21), BULL)
PRACTICE = {"doubles": 2, "triples": 3, "bull": 0}


class Darts(Turns):
    """kind is 301, 501, cricket, clock, or a practice. computer is the
    number of the player that the computer has, or -1."""

    def __init__(self, kind="301", seed=0, players=2, computer=1,
                 double=True, sweep="regular", wobble="off", skill=1,
                 count=10, pace=0.8) -> None:
        super().__init__(pace)
        self.dice = random.Random(seed)
        self.kind, self.double = kind, double
        self.practice = kind in PRACTICE
        players = 1 if self.practice else players
        self.computer = computer if players > 1 else -1
        self.sweep, self.wobble = SWEEP[sweep], WOBBLE[wobble]
        self.skill = SKILL[skill]
        start = int(kind) if kind.isdigit() else 0
        self.left = [start] * players    # or points, or steps of the clock
        self.marks = [dict.fromkeys(CRICKET, 0) for _ in range(players)]
        self.thrown = [0] * players
        self.count, self.good = count, 0
        self.now, self.darts = 0, 3
        self.turn: list[tuple] = []      # (hit, x, y) of this turn
        self.before = start
        self.aim = ""                    # "", "side" or "height"
        self.time, self.x = 0.0, 0.0
        self.winner = -1
        self.wanted = (20, 1)            # the target of a practice
        self.tell("start")
        if self.practice:
            self.darts = count
            self.next_target()

    @property
    def mine(self) -> bool:
        return self.state != OVER and self.now != self.computer

    # ---- aiming ----------------------------------------------------------
    def place(self) -> float:
        """Where the mark is now, from -1 to 1. It starts at -1."""
        way = self.time / self.sweep % 2
        return 2 * way - 1 if way < 1 else 3 - 2 * way

    def press(self, target: tuple[int, int]) -> bool:
        """Begin to aim at this target, stop one mark, or the other."""
        if self.moving or not self.mine:
            return False
        if not self.aim:
            self.target = self.wanted if self.practice else target
            self.aim, self.time = "side", 0.0
            self.tell("aims", "side")
        elif self.aim == "side":
            self.x = self.place() * REACH
            self.aim, self.time = "height", 0.0
            self.tell("aims", "height")
        else:
            y = self.place() * REACH
            self.aim = ""
            self.throw(self.target, self.x + self.dice.gauss(0, 1)
                       * self.wobble, y + self.dice.gauss(0, 1)
                       * self.wobble)
        return True

    def cancel(self) -> bool:
        """The dart stays in your hand."""
        if not self.aim:
            return False
        self.aim = ""
        self.tell("cancelled")
        return True

    def tick(self) -> None:
        super().tick()
        if self.aim:
            before = self.place()
            self.time += TICK
            if before * self.place() <= 0 and before:
                self.tell("middle")

    def throw(self, target, x: float, y: float) -> None:
        """The dart lands so far from the middle of the target."""
        a, b = middle(target)
        found = hit(a + x, b + y)
        self.turn.append((found, a + x, b + y))
        self.thrown[self.now] += 1
        self.darts -= 1
        self.tell("lands", self.now, target, found, round(x), round(y))
        if self.practice:
            self.after_practice(target, found)
            return
        end = {"cricket": self.after_cricket, "clock": self.after_clock}.get(
            self.kind, self.after_number)(found)
        if end == "win":
            self.state, self.winner = OVER, self.now
            self.tell("game over", self.now)
        elif end == "bust" or not self.darts:
            self.next_player()
        elif self.now == self.computer:
            self.later()

    def next_player(self) -> None:
        self.tell("turn ends", self.now, self.left[self.now])
        self.now = (self.now + 1) % len(self.left)
        self.darts, self.turn = 3, []
        self.before = self.left[self.now]
        self.tell("turn begins", self.now)
        if self.now == self.computer:
            self.later(1.5)

    # ---- the rules -------------------------------------------------------
    def after_number(self, found) -> str:
        """301 and 501: down to zero, and with a double at the end."""
        left = self.left[self.now] - worth(found)
        if left < 0 or self.double and (
                left == 1 or left == 0 and found[1] != 2):
            self.left[self.now] = self.before
            self.tell("bust", self.now, self.before)
            return "bust"
        self.left[self.now] = left
        self.tell("left", self.now, left)
        return "" if left else "win"

    def after_cricket(self, found) -> str:
        """Three marks close a number. More of them are points, as long as
        somebody else has it open."""
        number, times = found
        marks = self.marks[self.now]
        if number in marks:
            new = min(times, 3 - marks[number])
            marks[number] += new
            others = [m[number] for i, m in enumerate(self.marks)
                      if i != self.now]
            points = 0
            if min(others) < 3:
                points = (times - new) * number
                self.left[self.now] += points
            self.tell("marks", self.now, number, marks[number], points)
        else:
            self.tell("no mark", self.now)
        done = min(marks.values()) == 3
        return "win" if done and self.left[self.now] == max(self.left) \
            else ""

    def after_clock(self, found) -> str:
        """1 to 20 in order, and then the bull. Any ring counts."""
        step = self.left[self.now]
        right = found[0] == CLOCK[step]
        self.left[self.now] += right
        if self.left[self.now] == len(CLOCK):
            return "win"
        self.tell("clock", self.now, right, CLOCK[self.left[self.now]])
        return ""

    def after_practice(self, target, found) -> None:
        right = found == target or self.kind == "bull" and found[0] == BULL
        self.good += right
        self.tell("practised", right, found)
        if self.darts:
            self.next_target()
        else:
            self.state = OVER
            self.tell("practice over", self.good)

    def next_target(self) -> None:
        self.wanted = (BULL, 2) if self.kind == "bull" else (
            self.dice.choice(NUMBERS), PRACTICE[self.kind])
        self.turn = self.turn[-3:]
        self.tell("wanted", self.wanted)

    # ---- the computer ----------------------------------------------------
    def choose(self) -> tuple[int, int]:
        """A sensible target for whoever throws now."""
        me = self.left[self.now]
        if self.kind == "clock":
            return CLOCK[me], 1
        if self.kind == "cricket":
            marks = self.marks[self.now]
            others = [m for i, m in enumerate(self.marks) if i != self.now]
            open_ = [n for n in CRICKET if marks[n] < 3]
            points = [n for n in CRICKET if marks[n] == 3
                      and min(m[n] for m in others) < 3]
            behind = me < max(self.left)
            number = points[0] if points and (behind or not open_) else \
                open_[0] if open_ else 20
            return number, 2 if number == BULL else 3
        way = finish(me, self.darts, self.double)
        if way:
            return way[0]
        if me > 62:
            return 20, 3
        # leave a double for the next turn
        for number in range(20, 0, -1):
            rest = me - number
            if rest in (32, 40, 16, 24, 36, 20, 8) or not self.double \
                    and rest > 0:
                return number, 1
        for number in range(1, 21):
            if me - number >= 2 and (me - number) % 2 == 0:
                return number, 1
        return 1, 1

    def step(self) -> None:
        if self.state != OVER and self.now == self.computer:
            self.throw(self.choose(), self.dice.gauss(0, self.skill),
                       self.dice.gauss(0, self.skill))
