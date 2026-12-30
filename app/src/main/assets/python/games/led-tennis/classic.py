"""The electronic tennis of 1980, after its manual.

This file knows nothing about sound, pictures or the keyboard. The court has
seven columns and twelve rows of lights. Columns 0 and 6 are the lanes for
doubles. Rows 0 to 5 are the far court and 6 to 11 the near one, with the
net between them.
"""
import random

from engine import TICK, Engine
from players import OVER
from scoring import Tennis

SERVE, TOSS, FLY, DEAD = "serve", "toss", "fly", "dead"
NEAR, FAR = 0, 1
LEFT, MIDDLE, RIGHT = "left", "middle", "right"
STEP = {"AM": 0.27, "PRO": 0.19}         # seconds from row to row
BLINK, DARK, LIT = 0.4, 0.55, 0.42       # the ball is thrown up to serve
MISS = {"AM": 0.15, "PRO": 0.08}         # the machine fails to return


def button(column: int) -> str:
    return LEFT if column < 3 else RIGHT if column > 3 else MIDDLE


def end(side: int) -> int:
    return 11 if side == NEAR else 0


class Court(Engine):
    def __init__(self, people=1, doubles=False, mode="AM", seed=0) -> None:
        super().__init__()
        self.dice, self.mode = random.Random(seed), mode
        self.doubles = doubles and people > 1    # only for people
        self.machine = FAR if people == 1 else None
        self.score = Tennis()
        self.pause = 1.0
        self.tries, self.aim = 0, 0
        self.to_serve()

    @property
    def moving(self) -> bool:
        """Must somebody be quick, or does the machine do something?"""
        return self.state in (TOSS, FLY, DEAD) or (
            self.state == SERVE and self.score.server == self.machine)

    @property
    def step(self) -> float:
        return STEP[self.mode]

    # ---- the serve -------------------------------------------------------
    def to_serve(self) -> None:
        """The ball waits on the server's right, and after an odd number of
        points on the left. The far side looks the other way."""
        side = self.score.server
        right = (side == NEAR) != self.score.odd
        self.column, self.row = (4 if right else 2), end(side)
        self.hitter, self.state = side, SERVE
        self.left = self.pause + 0.8
        self.tell("to serve", side, button(self.column), self.tries)

    def toss(self) -> None:
        self.state = TOSS
        self.passed = 0.0
        self.lit_again = False
        self.tell("toss", self.score.server)

    def press(self, side: int, which: str) -> bool:
        """One of the three buttons of a side."""
        if side == self.machine:
            return False
        if self.state == SERVE and side == self.score.server:
            if self.tries and self.left > self.pause + 0.3:
                return False             # a late press is no new toss
            if which != button(self.column):
                self.tell("wrong button", which)
                return False
            self.toss()
        elif self.state == TOSS and side == self.score.server:
            self.serve(which)
        elif self.state == FLY and side != self.hitter:
            return self.swing(side, which)
        return True

    def serve(self, which: str) -> None:
        if which != button(self.column):
            return
        since = self.passed - BLINK - DARK
        if self.passed < BLINK:
            return                       # the ball still goes up
        if since < 0:
            self.fault("net")
        elif since > LIT * 0.8:
            self.fault("long")
        else:
            self.tries = 0
            self.hit(self.dice.choice((1, 2) if self.column == 4
                                      else (4, 5)), "serve")

    def fault(self, why: str) -> None:
        """A bad serve. The second one loses the point."""
        self.tries += 1
        if self.tries == 2:
            self.tell("fault", why, 2)
            self.point(1 - self.score.server, "double fault")
        else:
            self.tell("fault", why, 1)
            self.pause = 1.2
            self.to_serve()

    # ---- the ball flies --------------------------------------------------
    def hit(self, aim: int, kind: str = "hit") -> None:
        side = self.score.server if kind == "serve" else 1 - self.hitter
        self.hitter, self.aim, self.state = side, aim, FLY
        self.start = self.column, self.row
        self.dwell, self.passed = self.step, 0.0
        self.swung = False
        self.plan = self.machine_plan() if side != self.machine else None
        self.tell(kind, side, self.column)

    @property
    def way(self) -> int:
        return -1 if self.hitter == NEAR else 1

    def in_court(self, side: int) -> bool:
        return self.row >= 6 if side == NEAR else self.row <= 5

    def margin(self) -> float:
        """How much of the time at a light is too early, and the same for
        too late. It is hard near the net and in the outer lanes."""
        far = abs(self.row - 5.5) - 0.5
        return 0.34 - 0.048 * far + (0.05 if self.column in (0, 6) else 0)

    def swing(self, side: int, which: str) -> bool:
        """Return the ball, at any light of your own court."""
        if not self.in_court(side) or self.swung:
            return False
        if which != button(self.column):
            self.tell("air", side)
            self.swung = True            # until the next light
            return False
        share = self.passed / self.dwell
        margin = self.margin()
        if share < margin * (0.5 if self.row == end(side) else 1):
            self.tell("net", side)
            self.point(1 - side, "net")
        elif share > 1 - margin:
            self.tell("long", side)
            self.point(1 - side, "long")
        else:
            lanes = range(0, 7) if self.doubles else range(1, 6)
            self.hit(self.dice.choice(
                [c for c in lanes if c != self.column]))
        return True

    def tick(self) -> None:
        if self.state == SERVE:
            self.left -= TICK
            if self.score.server == self.machine and self.left <= 0:
                self.toss()
                self.plan = BLINK + DARK + LIT * (
                    1 if self.dice.random() < 0.08 else 0.35)
        elif self.state == TOSS:
            self.passed += TICK
            if not self.lit_again and self.passed >= BLINK + DARK:
                self.lit_again = True
                self.tell("hit it", self.score.server, self.column)
            if self.score.server == self.machine \
                    and self.passed >= self.plan:
                self.serve(button(self.column))
            elif self.passed > BLINK + DARK + LIT:
                self.fault("missed")
        elif self.state == FLY:
            self.fly()
        elif self.state == DEAD:
            self.left -= TICK
            if self.left <= 0:
                self.pause = 0.8
                self.to_serve()

    def fly(self) -> None:
        self.passed += TICK
        other = 1 - self.hitter
        if self.plan and self.row == self.plan[0] \
                and self.passed >= self.plan[1] * self.dwell:
            self.plan = None
            self.swing(other, button(self.column))
            return
        if self.passed < self.dwell - 1e-6:
            return
        if self.row == end(other):
            self.tell("missed", other)
            self.point(self.hitter, "missed")
            return
        self.row += self.way
        self.passed, self.swung = 0.0, False
        column, row = self.start
        share = (self.row - row) / (end(other) - row)
        self.column = round(column + (self.aim - column) * share)
        at_end = self.row == end(other)
        self.dwell = self.step * (2.3 if at_end else 1)
        self.tell("ball", self.column, self.row, at_end,
                  self.in_court(other))

    def machine_plan(self) -> tuple | None:
        """At which light the machine hits, and when. None: it misses."""
        if self.machine is None:
            return None
        if self.dice.random() < MISS[self.mode]:
            return self.dice.choice((None, (0, 0.01), (0, 0.97)))
        return self.dice.choice((0, 0, 0, 1, 2)), 0.5

    # ---- points ----------------------------------------------------------
    def point(self, side: int, why: str) -> None:
        self.tries = 0
        won = self.score.point(side)
        self.state, self.left = DEAD, 1.0
        self.tell("point", side, why, won)
        if won == "match":
            self.state = OVER
            self.tell("game over", side)
