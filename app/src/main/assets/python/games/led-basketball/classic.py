"""Rules of Mattel Electronics Basketball of 1978.

They come from its manual and from videos of a working one, measured light by
light. RESEARCH.md has the findings. No sound, picture or keys here.

The court has 5 columns and 4 rows. Row 0 is the rear line where a team
starts, and the basket is behind the middle of row 3. The original counts
only the player with the ball and five defenders. Nobody steals the ball: it
is lost with a bad shot, a blocked one, or the 24-second clock.
"""
import random
from dataclasses import dataclass

from engine import TICK, Engine, ran_out

COLUMNS, ROWS = 5, 4
FRONT = (2, 3)                           # the light before the basket
VISITOR, HOME = 0, 1                     # the visitors play first
TEAMS = ("Visitor", "Home")
CORNERS = ((4, 0), (0, 0))               # where each team starts
UP, DOWN, LEFT, RIGHT = (0, 1), (0, -1), (-1, 0), (1, 0)
# The 11 places in the manual's picture. A shot from another one bounces off.
SPOTS = {(0, 3), (1, 3), (3, 3), (4, 3), (1, 2), (2, 2), (3, 2),
         (0, 1), (2, 1), (4, 1), (2, 0)}
# Each defender has a place, and never goes farther than these lights.
ZONES = {(2, 2): {(2, 1), (2, 3)}, (1, 2): {(1, 1), (2, 1)},
         (3, 2): {(3, 1), (2, 1)}, (0, 3): {(1, 3), (0, 2), (1, 2)},
         (4, 3): {(3, 3), (4, 2), (3, 2)}}

READY = "ready"              # waits for an arrow, as the original does
LIVE = "live"
SHOT = "shot"
FREE = "free"                # a blocked or missed ball falls back
PAUSE = "pause"              # after a basket, a whistle or a quarter
OVER = "over"
MOVING = (LIVE, SHOT, FREE)

# Seconds between ticks. The defense moves on each one.
BEATS = {"1": 0.45, "2": 0.225, "slow": 0.9}
# How likely a defender is to step on a tick, at home and away from it.
STEPS = {"1": (0.21, 0.42), "2": (0.16, 0.31), "slow": (0.21, 0.42)}
EAGER = 3                    # so much likelier to step toward the player
BALL = 0.33                  # the ball, for each light, at every speed
RESET = 0.8                  # the lights are out after a basket or a whistle
MINUTES = 12                 # on the clock, for one quarter


@dataclass(frozen=True)
class Rules:
    speed: str = "1"
    defenders: int = 5
    quarter_seconds: float = 150.0


def toward(start: tuple, goal: tuple) -> tuple:
    """The next light on the way, straight or diagonal."""
    return tuple(a + (b > a) - (b < a) for a, b in zip(start, goal))


def way(start: tuple, goal: tuple) -> list[tuple]:
    """The lights from start to goal, without the start."""
    out = []
    while start != goal:
        start = toward(start, goal)
        out.append(start)
    return out


def far_steps(a: tuple, b: tuple) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def inside(place: tuple) -> bool:
    return 0 <= place[0] < COLUMNS and 0 <= place[1] < ROWS


class Original(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__()
        self.rules = rules
        self.dice = random.Random(seed)
        self.scores = [0, 0]
        self.quarter = 1
        self.clock = rules.quarter_seconds
        self.team = VISITOR
        self.after = None                # what comes after a pause
        self.new_ball()

    def new_ball(self) -> None:
        """A team gets the ball, with 24 seconds."""
        self.shot_clock = 24.0
        self.line_up()

    def line_up(self) -> None:
        self.place = CORNERS[self.team]
        self.defenders = list(ZONES)[:self.rules.defenders]
        self.ball: tuple | None = None   # when nobody of the team has it
        self.route: list[tuple] = []
        self.good = False                # this shot goes in unless blocked
        self.beat = BEATS[self.rules.speed]
        self.wait = 0.0
        self.state = READY
        self.tell("ready")

    # ---- the player ------------------------------------------------------
    def move(self, step: tuple) -> None:
        if self.state not in (READY, *MOVING):
            return
        place = self.place[0] + step[0], self.place[1] + step[1]
        if not inside(place):
            self.tell("edge")
            return
        if place in self.defenders:
            self.tell("bump")
            return
        if self.state == READY:
            self.state = LIVE
            self.tell("start")
        self.place = place
        self.tell("step", place)
        if self.state == FREE and self.ball == place:
            self.recover()

    def shoot(self) -> None:
        if self.state != LIVE:
            return
        self.good = self.place in SPOTS
        self.route = way(self.place, FRONT)
        self.ball, self.wait, self.state = self.place, BALL, SHOT
        self.tell("shot")

    def recover(self) -> None:
        self.ball, self.route, self.state = None, [], LIVE
        self.tell("recovered")

    def lane(self) -> list[tuple]:
        """The lights that a shot from here has to pass."""
        return way(self.place, FRONT)

    def is_open(self) -> bool:
        """Would a shot go in, if nobody moved?"""
        return self.place in SPOTS and not set(self.lane()) & set(
            self.defenders)

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        """The order: the defense, the ball, the clocks."""
        if self.state == PAUSE:
            self.wait -= TICK
            if ran_out(self.wait):
                self.after()
            return
        if self.state not in MOVING:
            return
        self.beat -= TICK
        if ran_out(self.beat):
            self.beat = BEATS[self.rules.speed]
            self.tell("tick")
            self.defend()
        if self.state != LIVE:
            self.wait -= TICK
            if ran_out(self.wait):
                self.move_ball()
        if self.state in MOVING:
            self.run_clocks()

    def run_clocks(self) -> None:
        self.clock = max(0.0, self.clock - TICK)
        if ran_out(self.clock):
            self.end_quarter()
            return
        before = int(self.shot_clock - 1e-6)
        self.shot_clock = max(0.0, self.shot_clock - TICK)
        if int(self.shot_clock - 1e-6) < before:
            self.tell("second", before)
        # A shot that is in the air may still go in.
        if ran_out(self.shot_clock) and self.state != SHOT:
            self.turnover("time")

    def pause(self, seconds: float, after) -> None:
        self.state, self.wait, self.after = PAUSE, seconds, after

    def turnover(self, why: str) -> None:
        self.tell("whistle", why)

        def other_team():
            self.team = 1 - self.team
            self.new_ball()
        self.pause(RESET, other_team)

    def end_quarter(self) -> None:
        if self.quarter == 4:
            self.state = OVER
            self.tell("game over")
            return
        self.quarter += 1
        self.tell("quarter", self.quarter)

        def next_quarter():
            self.clock = self.rules.quarter_seconds
            # Visitors open the 1st and the 3rd, the home team the others.
            self.team = VISITOR if self.quarter % 2 else HOME
            self.new_ball()
        self.pause(1.6, next_quarter)

    # ---- the ball --------------------------------------------------------
    def move_ball(self) -> None:
        self.wait = BALL
        if self.state == SHOT:
            self.fly()
        else:
            self.fall()

    def fly(self) -> None:
        if self.route:
            self.ball = self.route.pop(0)
            if self.ball in self.defenders:
                self.state = FREE
                self.tell("blocked", self.ball)
            else:
                self.tell("ball", self.ball)
        elif self.good:
            self.scores[self.team] += 2
            self.tell("score", self.team)
            # The same team goes on with what is left of its 24 seconds.
            self.pause(RESET, lambda: self.turnover("time") if ran_out(
                self.shot_clock) else self.line_up())
        else:
            self.ball, self.state = FRONT, FREE
            self.tell("rim")

    def fall(self) -> None:
        """A free ball falls back a row at a time, and out at the rear."""
        x, y = self.ball
        column = x + self.dice.choice((-1, 0, 1))
        self.ball = max(0, min(COLUMNS - 1, column)), y - 1
        if not inside(self.ball):
            self.turnover("out")
        elif self.ball == self.place:
            self.recover()
        else:
            self.tell("loose", self.ball)

    # ---- the defense -----------------------------------------------------
    def defend(self) -> None:
        """Each defender may take one step inside its own area."""
        for number in self.dice.sample(range(len(self.defenders)),
                                       len(self.defenders)):
            place, home = self.defenders[number], list(ZONES)[number]
            if self.dice.random() >= STEPS[self.rules.speed][place != home]:
                continue
            steps = [spot for spot in sorted({home, *ZONES[home]})
                     if far_steps(spot, place) == 1 and spot != self.place
                     and spot not in self.defenders]
            if not steps:
                continue
            before = far_steps(place, self.place)
            weights = [EAGER if spot == home or far_steps(
                spot, self.place) < before else 1 for spot in steps]
            self.defenders[number] = self.dice.choices(steps, weights)[0]
            self.tell("defender", number)

    @property
    def minutes(self) -> int:
        """What the clock shows. Its minutes are shorter than real ones."""
        return int(self.clock / self.rules.quarter_seconds * MINUTES + 0.999)

    def leader(self) -> int | None:
        if self.scores[0] == self.scores[1]:
            return None
        return self.scores.index(max(self.scores))
