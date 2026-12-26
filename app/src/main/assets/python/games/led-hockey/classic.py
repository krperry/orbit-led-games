"""Rules of Mattel Electronics Hockey of 1978.

They come from its manual and from a video of a working one, measured light
by light. RESEARCH.md has the findings and the guesses. No sound, picture or
keys here.

The rink has 5 columns and 4 rows. Row 0 is where a team starts. The net is
between the middle of row 2 and the middle of row 3, so row 3 is behind it.
The corners of row 3 are the penalty boxes, which leaves 18 places.
"""
import random
from dataclasses import dataclass

from engine import TICK, Engine, ran_out

COLUMNS, ROWS = 5, 4
GOAL = (2, 3)                            # where shots fly to
HOME, VISITOR = 0, 1
TEAMS = ("Home", "Visitor")
CORNERS = ((0, 0), (4, 0))               # where each team starts
UP, DOWN, LEFT, RIGHT = (0, 1), (0, -1), (-1, 0), (1, 0)
RINK = {(x, y) for x in range(COLUMNS) for y in range(ROWS)} - {(0, 3),
                                                                (4, 3)}
# The seven places in the manual's picture. Each has a straight or diagonal
# line to the net.
SPOTS = {(1, 2), (2, 2), (3, 2), (0, 1), (2, 1), (4, 1), (2, 0)}
# The goalie and the three defensemen, and the lights that each one uses.
GOALIE = (2, 2)
ZONES = {GOALIE: {(2, 2), (2, 3), (1, 2), (3, 2)},
         (2, 1): {(2, 1), (1, 1), (3, 1), (2, 2)},
         (1, 2): {(1, 2), (0, 2), (1, 1), (0, 1), (1, 3)},
         (3, 2): {(3, 2), (4, 2), (3, 1), (4, 1), (3, 3)}}

READY = "ready"              # waits for an arrow
LIVE = "live"
SHOT = "shot"
FREE = "free"                # the puck slides about
PAUSE = "pause"
OVER = "over"
MOVING = (LIVE, SHOT, FREE)

BEATS = {"1": 0.31, "2": 0.155, "slow": 0.62}    # between ticks
STEPS = 0.17, 0.27           # to step on a tick, at home and away from it
EAGER = 3                    # so much likelier toward the player
PUCK = 0.33                  # the puck, for each light
STEAL = POKE = 0.006         # on a tick, for each defender beside you
STILL = 2.0                  # after so long in one place, twice as likely
MINUTES = 20                 # on the clock, for one period
PENALTY = 2                  # of those minutes
AFTER = {"goal": 1.75, "penalty": 1.25}
RESET = 0.8                  # the lights are out after any other whistle


@dataclass(frozen=True)
class Rules:
    speed: str = "1"
    defenders: int = 3
    period_seconds: float = 150.0
    steals: bool = True


def way(start: tuple, goal: tuple) -> list[tuple]:
    """The lights from start to goal, straight or diagonal."""
    out = []
    while start != goal:
        start = tuple(a + (b > a) - (b < a) for a, b in zip(start, goal))
        out.append(start)
    return out


def steps(a: tuple, b: tuple) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class Original(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__()
        self.rules = rules
        self.dice = random.Random(seed)
        self.scores = [0, 0]
        self.period = 1
        self.clock = rules.period_seconds
        self.team = VISITOR              # has the first face-off
        self.after = None                # what comes after a pause
        self.line_up()

    def line_up(self, short: bool = False) -> None:
        """A team gets the puck. short: one defenseman is in the box."""
        self.place = CORNERS[self.team]
        self.men = {home: home for home in
                    list(ZONES)[:self.rules.defenders + 1]}
        self.box = (self.rules.period_seconds * PENALTY / MINUTES
                    if short else 0.0)
        if short:
            del self.men[2, 1]
        self.puck: tuple | None = None   # when nobody has it
        self.route: list[tuple] = []
        self.good = False                # this shot goes in unless stopped
        self.bumps = 0
        self.still = self.wait = 0.0
        self.beat = BEATS[self.rules.speed]
        self.state = READY
        self.tell("ready")

    @property
    def defenders(self) -> list[tuple]:
        return list(self.men.values())

    @property
    def goalie(self) -> tuple:
        return self.men[GOALIE]

    # ---- the player ------------------------------------------------------
    def move(self, step: tuple) -> None:
        if self.state not in (READY, *MOVING):
            return
        place = self.place[0] + step[0], self.place[1] + step[1]
        if place not in RINK:
            self.tell("edge")
            return
        if place in self.defenders:
            self.bump()
            return
        if self.state == READY:
            self.state = LIVE
            self.tell("start")
        self.place, self.still = place, 0.0
        self.tell("step", place)
        if self.state == FREE and self.puck == place:
            self.recover()

    def bump(self) -> None:
        """One is free. The second one is a penalty."""
        self.bumps += 1
        if self.bumps == 1 or self.state != LIVE:
            self.bumps = 1
            self.tell("bump")
        else:
            self.turnover("penalty")

    def shoot(self) -> None:
        if self.state != LIVE:
            return
        self.good = self.place in SPOTS
        self.route = self.lane()
        self.puck, self.wait, self.state = self.place, PUCK, SHOT
        self.tell("shot")

    def lane(self) -> list[tuple]:
        """The lights that a shot has to pass before the net."""
        return way(self.place, GOAL)[:-1]

    def is_open(self) -> bool:
        """Would a shot go in, if nobody moved?"""
        return self.place in SPOTS and not set(self.lane()) & set(
            self.defenders)

    def recover(self) -> None:
        self.puck, self.state, self.still = None, LIVE, 0.0
        self.tell("recovered")

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        """The order: the defense, the puck, the clock."""
        if self.state == PAUSE:
            self.wait -= TICK
            if ran_out(self.wait):
                self.after()
            return
        if self.state not in MOVING:
            return
        self.still += TICK
        self.beat -= TICK
        if ran_out(self.beat):
            self.beat = BEATS[self.rules.speed]
            self.tell("tick")
            self.defend()
        if self.state in (SHOT, FREE):
            self.wait -= TICK
            if ran_out(self.wait):
                self.wait = PUCK
                self.fly() if self.state == SHOT else self.slide()
        if self.state in MOVING:
            self.run_clock()

    def run_clock(self) -> None:
        self.clock = max(0.0, self.clock - TICK)
        if self.box:
            self.box = max(0.0, self.box - TICK)
            if ran_out(self.box):
                self.box = 0.0
                self.leave_box()
        if ran_out(self.clock) and self.state != SHOT:
            self.end_period()

    def leave_box(self) -> None:
        taken = {self.place, self.puck, *self.defenders}
        free = [p for p in ((2, 1), (1, 1), (3, 1), (2, 2), (2, 0))
                if p not in taken]
        self.men[2, 1] = free[0]
        self.tell("full strength")

    def end_period(self) -> None:
        if self.period == 3:
            self.state = OVER
            self.tell("game over")
            return
        self.period += 1
        self.tell("period", self.period)

        def next_period():
            self.clock = self.rules.period_seconds
            self.team = self.dice.randrange(2)   # the computer decides
            self.line_up()
        self.pause(1.6, next_period)

    def pause(self, seconds: float, after) -> None:
        self.state, self.wait, self.after = PAUSE, seconds, after

    def turnover(self, why: str) -> None:
        self.tell(why)
        if ran_out(self.clock):          # the last shot was in the air
            self.pause(AFTER.get(why, RESET), self.end_period)
            return

        def other_team():
            self.team = 1 - self.team
            self.line_up(why == "penalty" and self.rules.defenders > 1)
        self.pause(AFTER.get(why, RESET), other_team)

    # ---- the puck --------------------------------------------------------
    def fly(self) -> None:
        if self.route:
            self.puck = self.route.pop(0)
            if self.puck in self.defenders:
                self.state = FREE
                self.tell("blocked", self.puck)
            else:
                self.tell("puck", self.puck)
        elif self.good:
            self.scores[self.team] += 1
            self.turnover("goal")
        else:
            self.state, self.puck = FREE, GOAL
            self.tell("wide", self.puck)
            if self.puck == self.place:
                self.recover()

    def slide(self) -> None:
        """A free puck goes any way. Who it comes to has it."""
        x, y = self.puck
        ways = [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                if (dx or dy) and (x + dx, y + dy) in RINK]
        self.puck = self.dice.choice(ways)
        if self.puck == self.place:
            self.recover()
        elif self.puck in self.defenders:
            self.turnover("taken")
        else:
            self.tell("loose", self.puck)

    # ---- the defense -----------------------------------------------------
    def defend(self) -> None:
        """Each may take a step in its own area, or go for the puck."""
        goal = self.puck if self.state == FREE else self.place
        for home in self.dice.sample(list(self.men), len(self.men)):
            place = self.men[home]
            if self.dice.random() >= STEPS[place != home]:
                continue
            free = [p for p in sorted(ZONES[home] | {home})
                    if steps(p, place) == 1 and p != self.place
                    and p not in self.defenders]
            if not free:
                continue
            weights = [EAGER if p == home or steps(p, goal) < steps(
                place, goal) else 1 for p in free]
            self.men[home] = self.dice.choices(free, weights)[0]
            self.tell("defender")
            if self.state == FREE and self.men[home] == self.puck:
                self.turnover("taken")
                return
        if self.state == LIVE and self.rules.steals:
            self.check()

    def check(self) -> None:
        """Those beside the player may take the puck or knock it loose."""
        near = [p for p in self.defenders if steps(p, self.place) == 1]
        often = 2 if self.still > STILL else 1
        for _ in near:
            luck = self.dice.random() / often
            if luck < STEAL:
                self.turnover("steal")
                return
            if luck < STEAL + POKE:
                self.state, self.wait = FREE, PUCK
                self.puck = self.place
                self.tell("poke")
                return

    @property
    def minutes(self) -> int:
        """What the clock shows. Its minutes last 7 and a half seconds."""
        return int(self.clock / self.rules.period_seconds * MINUTES + 0.999)

    def leader(self) -> int | None:
        if self.scores[0] == self.scores[1]:
            return None
        return self.scores.index(max(self.scores))
