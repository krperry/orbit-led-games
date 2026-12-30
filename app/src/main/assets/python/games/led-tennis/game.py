"""Tennis where you run: five lanes, nine rows, and a choice of shots.

This file knows nothing about sound, pictures or the keyboard. Row 8 is the
near end and row 0 the far one. After a hit, the way of the ball is fixed
and known to both sides.
"""
import random

from engine import TICK, Engine
from players import OVER

SERVE, FLY, DEAD = "serve", "fly", "dead"
NEAR, FAR = 0, 1
LANES, ROWS = 5, 9
STRAIGHT, CROSS_LEFT, CROSS_RIGHT, LOB, POWER = (
    "straight", "to the left", "to the right", "lob", "power")
PACES = {"slow": 0.21, "regular": 0.16, "fast": 0.125}
SPEED = {LOB: 1.45, POWER: 0.75}         # how long the ball needs
RUN = 0.16                               # the computer's time for one lane
FAIL = (0.27, 0.14, 0.06)                # it hits the air, by level
SWING = 0.35                             # after a hit at the air


def end(side: int) -> int:
    return ROWS - 1 if side == NEAR else 0


class Rally(Engine):
    def __init__(self, score, people=1, level=1, pace="regular", seed=0,
                 practice=0) -> None:
        super().__init__()
        self.dice, self.score, self.level = random.Random(seed), score, level
        self.computer = FAR if people == 1 else None
        self.pace = PACES[pace]
        self.practice, self.good, self.tried = practice, 0, 0
        self.at = [2, 2]                 # the lane of each player
        self.pause = 1.2
        self.longest = self.hits = 0
        self.to_serve()

    @property
    def moving(self) -> bool:
        return self.state in (FLY, DEAD) or (
            self.state == SERVE and self.server == self.computer)

    @property
    def server(self) -> int:
        return FAR if self.practice else self.score.server

    # ---- serve and hit ---------------------------------------------------
    def to_serve(self) -> None:
        """From the right, after an odd number of points from the left."""
        right = (self.server == NEAR) != self.score.odd
        self.at[self.server] = 3 if right else 1
        self.at[1 - self.server] = 2
        self.lane, self.row = self.at[self.server], end(self.server)
        self.state, self.left, self.hits = SERVE, self.pause, 0
        self.ready = [0.0, 0.0]          # seconds until one can hit again
        self.tell("to serve", self.server, self.lane)

    def move(self, side: int, step: int) -> bool:
        """One lane to a side."""
        if side == self.computer or self.state in (OVER, DEAD) or (
                self.state == SERVE and side == self.server):
            return False
        new = self.at[side] + step
        if not 0 <= new < LANES:
            self.tell("edge", side)
            return False
        self.at[side] = new
        self.tell("moved", side, new)
        return True

    def hit(self, side: int, shot: str = STRAIGHT) -> bool:
        if side == self.computer or self.state in (OVER, DEAD):
            return False
        if self.state == SERVE:
            return side == self.server and self.serve(shot)
        if side == self.hitter or self.ready[side] > 0:
            return False
        if self.can_hit(side):
            self.send(side, shot)
            return True
        self.ready[side] = SWING         # the racket needs a moment
        self.tell("air", side)
        return False

    def can_hit(self, side: int) -> bool:
        """In the same lane, at the last row or just before it."""
        near = abs(self.row - end(side))
        late = near == 1 and self.passed > self.step * 0.35
        return self.state == FLY and self.hitter != side \
            and self.lane == self.at[side] and (near == 0 or late)

    def serve(self, shot: str) -> bool:
        """Over the net to the other half, to the middle or far out."""
        out = shot in (CROSS_LEFT, CROSS_RIGHT)
        aim = (0 if out else 1) if self.lane == 3 else (4 if out else 3)
        self.fly(self.server, aim, STRAIGHT)
        self.tell("served", self.server, aim)
        return True

    def send(self, side: int, shot: str) -> None:
        turn = {CROSS_LEFT: -1, CROSS_RIGHT: 1}.get(shot, 0)
        aim = self.lane + turn * 2
        if shot == LOB:                  # it is slow, but goes anywhere
            aim = self.dice.randrange(LANES)
        elif not 0 <= aim < LANES:       # too far out: it comes back in
            aim = max(0, min(LANES - 1, aim))
        self.hits += 1
        self.longest = max(self.longest, self.hits)
        self.fly(side, aim, shot)
        if self.practice and side == NEAR:
            self.good += 1
            self.state, self.left = DEAD, 1.0
        self.tell("hit", side, aim, shot)

    def fly(self, side: int, aim: int, shot: str) -> None:
        self.hitter, self.aim, self.state = side, aim, FLY
        self.begin, self.row = self.lane, end(side)
        self.step = self.pace * SPEED.get(shot, 1.0)
        self.passed, self.run = 0.0, RUN * 1.5
        self.fails = self.dice.random() < FAIL[self.level] * (
            1.4 if shot == POWER else 1)

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        self.ready = [max(0.0, wait - TICK) for wait in self.ready]
        if self.state == SERVE and self.server == self.computer:
            self.left -= TICK
            if self.left <= 0:
                if self.practice:
                    self.lane = self.dice.randrange(LANES)
                    self.fly(FAR, self.dice.randrange(LANES), STRAIGHT)
                    self.tell("served", FAR, self.aim)
                else:
                    self.serve(self.dice.choice((STRAIGHT, CROSS_LEFT)))
        elif self.state == FLY:
            self.passed += TICK
            if self.hitter != self.computer and self.computer is not None:
                self.think()
            if self.state == FLY and self.passed >= self.dwell - 1e-6:
                self.on()
        elif self.state == DEAD:
            self.left -= TICK
            if self.left <= 0:
                self.after_point()

    @property
    def dwell(self) -> float:
        """It stays longer at the end, so there is time to hit it."""
        last = self.row == end(1 - self.hitter)
        return self.step + (0.16 if last else 0)

    def on(self) -> None:
        other = 1 - self.hitter
        if self.row == end(other):
            self.point(self.hitter)
            return
        self.row += -1 if self.hitter == NEAR else 1
        self.passed = 0.0
        share = abs(self.row - end(self.hitter)) / (ROWS - 1)
        self.lane = round(self.begin + (self.aim - self.begin) * share)
        self.tell("ball", self.lane, self.row, other,
                  self.row == end(other))

    def think(self) -> None:
        """The computer runs to where the ball goes, one lane at a time. It
        knows only what everybody can see."""
        self.run -= TICK
        me = self.computer
        if self.run <= 0 and self.at[me] != self.aim:
            self.run = RUN + (2 - self.level) * 0.05
            self.at[me] += 1 if self.aim > self.at[me] else -1
        if self.row == end(me) and self.can_hit(me) and not self.fails \
                and self.passed > 0.06:
            shots = [STRAIGHT, CROSS_LEFT, CROSS_RIGHT]
            if self.level == 2:          # away from the other player
                mine = self.at[NEAR]
                shots = [CROSS_RIGHT if mine < 2 else CROSS_LEFT if mine > 2
                         else self.dice.choice(shots), self.dice.choice(
                             [*shots, LOB])]
            self.send(me, self.dice.choice(shots))

    # ---- points ----------------------------------------------------------
    def point(self, side: int) -> None:
        self.state, self.left = DEAD, 1.0
        if self.practice:
            self.tell("missed", 1 - side)
            return
        won = self.score.point(side)
        self.tell("point", side, won, self.hits)
        if won == "match":
            self.state = OVER
            self.tell("game over", side)

    def after_point(self) -> None:
        self.pause = 1.2
        if self.practice:
            self.tried += 1
            if self.tried == self.practice:
                self.state = OVER
                self.tell("practice over")
                return
            self.pause = 0.6
        self.to_serve()
