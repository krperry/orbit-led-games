"""The two handhelds: a paddle under a wall (1980), and one button (1979).

The numbers that nobody has written down are guesses, and marked so.
"""
import random

from engine import TICK, Engine, ran_out
from field import Ball, Field
from players import OVER

SERVE, FLY, DEAD = "serve", "fly", "dead"
STEP = {"AM": 0.26, "PRO": 0.18}         # seconds for a row; a guess
POINTS = (3, 2, 1)                       # for the three rows; a guess
MOVED = 0.3                              # seconds that a step still counts


class Paddle(Engine):
    """A paddle that goes step by step, or goes on while a key is held.
    With slides it goes on until it is stopped."""
    FIRST, NEXT = 0.22, 0.09             # seconds until it goes on

    def __init__(self, columns: int, width: int, slides=False) -> None:
        super().__init__()
        self.columns, self.width, self.slides = columns, width, slides
        self.paddle = (columns - width) // 2     # its first column
        self.way, self.wait = 0, 0.0
        self.since = 9.0                 # seconds since the last step
        self.last_way = 0
        self.state = SERVE

    @property
    def moving(self) -> bool:
        return self.state in (FLY, DEAD)

    @property
    def center(self) -> int:
        return self.paddle + self.width // 2

    def covers(self, column: int) -> bool:
        return self.paddle <= column < self.paddle + self.width

    def go(self, way: int) -> None:
        """An arrow is pressed."""
        if self.state == OVER:
            return
        if self.slides and self.way:     # the second press stops it
            same, self.way = self.way == way, 0
            if same:
                return
        self.step_paddle(way)
        self.way, self.wait = way, self.FIRST

    def halt(self, way: int = 0) -> None:
        """An arrow is let go."""
        if not self.slides and way in (0, self.way):
            self.way = 0

    def step_paddle(self, way: int) -> None:
        to = self.paddle + way
        if 0 <= to <= self.columns - self.width:
            self.paddle, self.since, self.last_way = to, 0.0, way
            self.tell("paddle", self.center)
        else:
            self.way = 0
            self.tell("end of the row")

    def move_paddle(self) -> None:
        self.since += TICK
        if self.way:
            self.wait -= TICK
            if ran_out(self.wait):
                self.wait = self.NEXT
                self.step_paddle(self.way)


class Blast(Paddle):
    """7 columns and 7 rows of lights: three rows of bricks and, at the
    bottom, a paddle of one light."""

    def __init__(self, skill="AM", seed=0, balls=5, tempo=1.0, slides=False
                 ) -> None:
        super().__init__(7, 1, slides)
        self.dice = random.Random(seed)
        self.time = STEP[skill] / tempo
        self.balls, self.score, self.walls = balls, 0, 0
        self.left = 0.0
        self.ball: Ball | None = None
        self.hits = 0                    # of the paddle, with this ball
        self.build()
        self.tell("to serve", balls)

    def build(self) -> None:
        self.field = Field(7, 7)
        self.field.bricks = {(c, r): 1 for c in range(7) for r in range(3)}

    @property
    def step_time(self) -> float:
        """It gets faster with each eight hits, and with each wall."""
        return self.time * max(0.5, 1 - 0.07 * (self.hits // 8)
                               - 0.08 * self.walls)

    def serve(self) -> bool:
        if self.state != SERVE:
            return False
        slant = self.dice.choice((-2, 2))
        self.ball = Ball(self.paddle, 5, slant, False)
        self.state, self.left, self.hits = FLY, self.step_time, 0
        self.tell("serve", self.ball.x)
        return True

    def tick(self) -> None:
        self.move_paddle()
        if self.state == OVER or self.state == SERVE:
            return
        self.left -= TICK
        if not ran_out(self.left):
            return
        if self.state == DEAD:
            self.state = SERVE
            self.tell("to serve", self.balls)
            return
        self.left = self.step_time
        self.fly()

    def fly(self) -> None:
        ball = self.ball
        for kind, x, y in self.field.advance(ball):
            if kind == "paddle":
                self.at_paddle(x)
                return
            if kind == "brick":
                self.score = min(999, self.score + POINTS[y])
                self.tell("brick", x, y, len(self.field.bricks))
                if not self.field.bricks:
                    self.walls += 1
                    self.build()
                    self.ball, self.state = None, DEAD
                    self.left = 1.2
                    self.tell("wall gone", self.walls)
                    return
            else:
                self.tell(kind, x)
        self.tell("ball", ball.x, ball.y, ball.down)
        if ball.down and ball.goal < 0:
            ball.goal = self.field.landing(ball)[0]
            self.tell("comes down", ball.goal, 0)

    def at_paddle(self, x: int) -> None:
        ball = self.ball
        ball.x = x
        if not self.covers(x):
            self.balls -= 1
            self.ball = None
            self.tell("missed", x, self.balls)
            if self.balls:
                self.state, self.left = DEAD, 1.0
            else:
                self.state = OVER
                self.tell("game over", self.score)
            return
        ball.down, ball.goal = False, -1
        self.hits += 1
        # moving the paddle changes the way of the ball; a guess
        if self.since <= MOVED:
            way = 2 * self.last_way
            ball.slant = 0 if ball.slant == -way else way
        self.tell("racket", x)


# ---- one button ------------------------------------------------------------
# The places of the round lights, as x and y in the window
LIGHTS = {"top0": (12.3, 48), "top1": (18.3, 48), "top2": (24.3, 48),
          "top3": (30.3, 48),
          "a0": (10.6, 60.5), "a1": (14.6, 58), "a2": (18.3, 56.5),
          "a3": (24.3, 56.5), "a4": (28, 58), "a5": (32, 60.5),
          "b0": (10.6, 68), "b1": (16.5, 63.5), "b2": (18.7, 61.8),
          "b3": (23.9, 61.8), "b4": (26.1, 63.5), "b5": (32, 68),
          "c0": (15.1, 70.7), "c1": (19.2, 68.8), "c2": (23.4, 68.8),
          "c3": (27.5, 70.7), "hit": (21.3, 75.5), "out": (21.3, 79.3)}
# The way from the paddle to each of the eight columns. The lights lie so
# that these lines are straight, with a bounce at a wall for four of them.
WAYS = (("c1", "b1", "a1"), ("c3", "b5", "b4", "a1"), ("c1", "b2", "a2"),
        ("c3", "a5", "a3"), ("c0", "a0", "a2"), ("c2", "b3", "a3"),
        ("c0", "b0", "b1", "a4"), ("c2", "b4", "a4"))
PRO = {"PRO 1": 0.2, "PRO 2": 0.13}      # seconds for a light; the clock of
#                                          PRO 2 is 1.54 times as fast


class OneButton(Engine):
    """Eight columns of three bricks. When the ball is at the line, press
    HIT. When in that moment you press decides where the ball goes."""

    def __init__(self, skill="PRO 1", seed=0, balls=3, tempo=1.0) -> None:
        super().__init__()
        self.dice = random.Random(seed)
        self.time = PRO[skill] / tempo
        self.balls, self.score, self.walls = balls, 0, 0
        self.bricks = {(c, r) for c in range(8) for r in range(3)}
        self.state, self.left = SERVE, 0.0
        self.way, self.at, self.up = 0, -1, True
        self.behind = False              # is the ball above the wall?
        self.tired = 0.0                 # after a swing that hit nothing
        self.tell("to serve", balls)

    @property
    def moving(self) -> bool:
        return self.state in (FLY, DEAD)

    @property
    def light(self) -> str:
        """The light of the ball, or nothing."""
        if self.state != FLY:
            return ""
        if self.behind:
            return f"top{self.way // 2}"
        if self.at < 0:
            return "hit" if self.at == -1 else "out"
        return WAYS[self.way][min(self.at, len(WAYS[self.way]) - 1)]

    def serve(self) -> bool:
        if self.state != SERVE:
            return False
        self.way, self.at, self.up = self.dice.randrange(8), 0, True
        self.state, self.left, self.behind = FLY, self.time, False
        self.tell("serve", self.way)
        return True

    # the ball may be hit in the second half of the last light before the
    # line, and while the light at the line is on
    @property
    def window(self) -> float:
        """How far the moment for a hit is over, 0 to 1, or -1."""
        if self.state != FLY or self.up or self.behind:
            return -1.0
        gone = 1 - self.left / self.time
        if self.at == 0 and gone >= 0.5:
            return (gone - 0.5) / 1.5
        if self.at == -1:
            return min(0.999, (0.5 + gone) / 1.5)
        return -1.0

    def hit(self) -> bool:
        if self.state != FLY or self.tired > 0:
            return False
        moment = self.window
        if moment < 0:
            self.tired = 0.25            # too early: no quick second try
            self.tell("air")
            return False
        self.way = int(moment * 8)
        self.at, self.up, self.left = 0, True, self.time
        self.tell("racket", self.way)
        return True

    def tick(self) -> None:
        self.tired = max(0.0, self.tired - TICK)
        if self.state in (OVER, SERVE):
            return
        open_ = self.window >= 0
        self.left -= TICK
        if not open_ and self.window >= 0:
            self.tell("hit it")
        if not ran_out(self.left):
            return
        self.left = self.time
        if self.state == DEAD:
            self.state = SERVE
            self.tell("to serve", self.balls)
        elif self.behind:
            self.from_behind()
        elif self.up:
            self.at += 1
            if self.at == len(WAYS[self.way]):
                self.at -= 1
                self.at_wall()
            else:
                self.tell("ball", self.at, True)
        else:
            self.at -= 1
            if self.at < -2:
                self.lose()
            elif self.at >= -1:
                self.tell("ball", self.at, False)

    def lose(self) -> None:
        self.balls -= 1
        self.tell("missed", self.balls)
        if self.balls:
            self.state, self.left = DEAD, 1.0
        else:
            self.end()

    def end(self) -> None:
        self.state = OVER
        self.tell("game over", self.score)

    def at_wall(self) -> None:
        """The lowest brick of the column breaks. Without one the ball goes
        through, above the wall."""
        rows = [r for c, r in self.bricks if c == self.way]
        if rows:
            self.up = False
            self.break_(self.way, max(rows))
        else:
            self.behind = True
            self.tell("behind", self.way)

    def from_behind(self) -> None:
        """It falls on any column: on a brick, or down through a gap."""
        self.way = self.dice.randrange(8)
        rows = [r for c, r in self.bricks if c == self.way]
        if rows:
            self.break_(self.way, min(rows))
        else:
            self.behind, self.up = False, False
            self.at = len(WAYS[self.way]) - 1
            self.tell("ball", self.at, False)

    def break_(self, column: int, row: int) -> None:
        self.bricks.discard((column, row))
        self.score += 1
        self.tell("brick", column, row, len(self.bricks))
        if self.score == 99:             # the display has two digits
            self.end()
        elif not self.bricks:
            self.walls += 1
            self.bricks = {(c, r) for c in range(8) for r in range(3)}
            self.state, self.left = DEAD, 1.2
            self.tell("wall gone", self.walls)
