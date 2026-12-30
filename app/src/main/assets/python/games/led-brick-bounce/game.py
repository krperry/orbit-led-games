"""Brick Bounce: 11 columns, 13 rows, walls by chance, and practice.

This file knows nothing about sound, pictures or the keyboard.
"""
import random

from classic import DEAD, FLY, SERVE, Paddle
from engine import TICK, ran_out
from field import STEEL, Ball, Field, wall
from players import OVER, Turns

COLUMNS, ROWS = 11, 13
TOP, HEIGHT = 1, 5                       # the first row and how many
SPEEDS = {"slow": 0.24, "regular": 0.17, "fast": 0.12}
WIDTHS = {"wide": 5, "regular": 3, "narrow": 1}
GIFTS = ("wide", "slow", "ball")
DEEPEST = 9                              # bricks here end an endless game


class Bounce(Paddle):
    """kind is stages, moving, endless, two (balls) or catch."""

    def __init__(self, kind="stages", seed=0, speed="regular",
                 width="regular", bricks="plain", gifts=False, slides=False,
                 pattern=0, balls=3) -> None:
        super().__init__(COLUMNS, WIDTHS[width], slides)
        self.kind, self.dice = kind, random.Random(seed)
        self.pattern = pattern or self.dice.randrange(10, 10 ** 6)
        self.base, self.bricks, self.gifts = SPEEDS[speed], bricks, gifts
        self.balls, self.score, self.stage = balls, 0, 1
        self.flying: list[Ball] = []
        self.left = self.shift = 0.0
        self.hits = 0
        self.quiet = 0                   # steps without paddle or brick
        self.usual = self.width
        self.wide = self.slow = 0        # paddle hits that a gift lasts
        self.caught = self.count = 0
        self.field = Field(COLUMNS, ROWS)
        if kind == "catch":
            self.balls = self.count = 10
        else:
            self.build()
        self.tell("to serve", self.balls)

    def build(self) -> None:
        rows = 3 if self.kind == "endless" else HEIGHT
        self.field.bricks = wall(self.pattern, self.stage, COLUMNS, TOP,
                                 rows, self.bricks)

    @property
    def soft(self) -> int:
        """How many bricks can still break?"""
        return sum(1 for hits in self.field.bricks.values()
                   if hits != STEEL)

    @property
    def step_time(self) -> float:
        faster = max(0.6, 1 - 0.03 * (self.hits // 6) - 0.04 *
                     (self.stage - 1))
        return self.base * faster * (1.5 if self.slow else 1.0)

    # ---- serving ---------------------------------------------------------
    def serve(self) -> bool:
        if self.state != SERVE:
            return False
        self.state, self.left, self.hits = FLY, self.step_time, 0
        if self.kind == "catch":
            ball = Ball(self.dice.randrange(COLUMNS), 0, self.dice.choice(
                (-2, -1, 1, 2)), True)
            self.flying = [ball]
            self.tell("serve", ball.x)
            self.comes_down(0)
            return True
        slants = [self.dice.choice((-2, -1)), self.dice.choice((1, 2))]
        self.dice.shuffle(slants)
        count = 2 if self.kind == "two" else 1
        self.flying = [Ball(self.center, ROWS - 2, slant, False)
                       for slant in slants[:count]]
        self.tell("serve", self.center)
        return True

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        self.move_paddle()
        if self.state in (OVER, SERVE):
            return
        self.left -= TICK
        if self.kind == "moving" and self.state == FLY:
            self.shift += TICK
            if self.shift >= 2.0:
                self.shift = 0.0
                self.move_wall()
        if not ran_out(self.left):
            return
        if self.state == DEAD:
            self.state = SERVE
            self.tell("to serve", self.balls)
            return
        self.left = self.step_time
        for ball in list(self.flying):
            if self.state == FLY and ball in self.flying:
                self.fly(ball)

    def move_wall(self) -> None:
        """Every second row goes one column to the right, the others to the
        left, and around the end. A ball is never inside a brick."""
        bricks = {}
        for (c, r), hits in self.field.bricks.items():
            bricks[(c + (1 if r % 2 else -1)) % COLUMNS, r] = hits
        if any((ball.x, ball.y) in bricks for ball in self.flying):
            self.shift = 1.9             # a little later
            return
        self.field.bricks = bricks
        self.tell("wall moves")

    def fly(self, ball: Ball) -> None:
        number = self.flying.index(ball)
        self.quiet += 1
        if self.quiet > 160:             # between steel: change the way
            self.quiet = 0
            ball.slant = 1 if abs(ball.slant) == 2 else 2
        for kind, x, y in self.field.advance(ball):
            if kind == "paddle":
                self.at_paddle(ball, x)
                return
            if kind in ("brick", "crack"):
                self.quiet = 0
                self.score += (TOP + HEIGHT - y if y < TOP + HEIGHT else 1) \
                    if kind == "brick" else 1
                self.tell(kind, x, y, self.soft)
                if kind == "brick" and self.gifts \
                        and self.dice.random() < 0.12:
                    self.give(self.dice.choice(GIFTS))
                if not self.soft:
                    self.gone()
                    return
            else:
                self.tell(kind, x)
        self.tell("ball", ball.x, ball.y, ball.down, number)
        self.comes_down(number)

    def comes_down(self, number: int) -> None:
        """Tell where the ball will land, and again if that changes."""
        ball = self.flying[number]
        goal = self.field.landing(ball)[0] if ball.down else -1
        if goal != ball.goal:
            ball.goal = goal
            if goal >= 0:
                self.tell("comes down", goal, number)

    def at_paddle(self, ball: Ball, x: int) -> None:
        ball.x = x
        if not self.covers(x):
            self.flying.remove(ball)
            if self.flying:              # the other ball flies on
                self.tell("one missed", x)
                return
            self.balls -= 1
            self.wide = self.slow = 0
            self.set_width(self.usual)
            self.tell("missed", x, self.balls)
            self.pause_or_end()
            return
        self.quiet = 0
        self.hits += 1
        for gift in ("wide", "slow"):
            left = getattr(self, gift)
            if left:
                setattr(self, gift, left - 1)
                if left == 1:
                    if gift == "wide":
                        self.set_width(self.usual)
                    self.tell("gift ends", gift)
        if self.kind == "catch":
            self.caught += 1
            self.balls -= 1
            self.flying = []
            self.tell("racket", x)
            self.pause_or_end()
            return
        ball.down, ball.goal = False, -1
        self.turn(ball, x)
        self.tell("racket", x)
        if self.kind == "endless" and self.hits % 6 == 0:
            self.press_down()

    def turn(self, ball: Ball, x: int) -> None:
        """The ends of the paddle send the ball to their side, and the
        middle lets it go on."""
        off = x - self.center
        half = self.width // 2
        if half and off:
            steep = 2 if abs(off) == half else 1
            ball.slant = steep if off > 0 else -steep
        elif not half and self.since <= 0.3:
            ball.slant = 2 * self.last_way

    def pause_or_end(self) -> None:
        if self.balls:
            self.state, self.left = DEAD, 0.9
        else:
            self.end()

    def end(self) -> None:
        self.state, self.flying = OVER, []
        self.tell("game over", self.caught if self.kind == "catch"
                  else self.score)

    # ---- walls and gifts -------------------------------------------------
    def gone(self) -> None:
        self.stage += 1
        if self.kind == "endless":
            self.score += 20
            self.build()
            self.tell("wall gone", self.stage - 1)
            return
        self.score += 10
        self.build()
        self.flying, self.state, self.left = [], DEAD, 1.4
        self.tell("wall gone", self.stage - 1)

    def press_down(self) -> None:
        """All bricks go down a row, and a new row comes."""
        bricks = {(c, r + 1): hits
                  for (c, r), hits in self.field.bricks.items()}
        row = wall(self.dice.randrange(10 ** 6), self.stage, COLUMNS, 0, 5)
        bricks |= {(c, TOP): 1 for c, r in row if r == 2}
        for ball in self.flying:
            bricks.pop((ball.x, ball.y), None)
        self.field.bricks = bricks
        deepest = max((r for _, r in bricks), default=0)
        self.tell("new row", deepest)
        if deepest >= DEEPEST:
            self.balls = 0
            self.tell("too deep")
            self.end()

    def set_width(self, width: int) -> None:
        middle = self.center
        self.width = width
        self.paddle = max(0, min(COLUMNS - width, middle - width // 2))

    def give(self, gift: str) -> None:
        if gift == "ball":
            self.balls += 1
        elif gift == "wide":
            self.wide = 8
            self.set_width(min(7, self.usual + 2))
        else:
            self.slow = 8
        self.tell("gift", gift)


class Guess(Turns):
    """Where will the ball land? It is shown at one place, with its way."""

    def __init__(self, count=8, seed=0) -> None:
        super().__init__()
        self.dice, self.count = random.Random(seed), count
        self.asked = self.good = 0
        self.field = Field(COLUMNS, ROWS)
        self.width, self.paddle = 1, COLUMNS // 2
        self.next()

    @property
    def center(self) -> int:
        return self.paddle

    def next(self) -> None:
        if self.asked == self.count:
            self.state = OVER
            self.tell("game over", self.good)
            return
        self.asked += 1
        self.ball = Ball(self.dice.randrange(COLUMNS),
                         self.dice.randrange(2, 9),
                         self.dice.choice((-2, -1, 1, 2)), True)
        self.flying = [self.ball]
        self.answer = self.field.landing(self.ball)[0]
        self.tell("question", self.asked)

    def go(self, way: int) -> None:
        to = self.paddle + way
        if 0 <= to < COLUMNS:
            self.paddle = to
            self.tell("paddle", to)
        else:
            self.tell("end of the row")

    def halt(self, way: int = 0) -> None: ...

    def serve(self) -> bool:
        """This is the answer. One column beside it is close."""
        if self.state == OVER:
            return False
        off = abs(self.paddle - self.answer)
        self.good += off == 0
        self.tell("answered", off, self.answer)
        self.next()
        return True
