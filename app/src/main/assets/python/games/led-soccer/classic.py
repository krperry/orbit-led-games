"""Rules of Mattel Electronics Soccer of 1978.

They come from its manual and from videos of a working one. RESEARCH.md has
the findings and the guesses. No sound, picture or keys here.

The field has 5 columns and 4 rows. Row 0 is the rear line where a team
starts, and the goal is behind the middle of row 3. The computer plays five
blockers and a goalkeeper. The blockers never attack. The goalkeeper does.
"""
import random
from dataclasses import dataclass

from engine import TICK, Engine, ran_out

COLUMNS, ROWS = 5, 4
GOAL = (2, 4)                            # behind the last row
VISITOR, HOME = 0, 1                     # the visitors play first
TEAMS = ("Visitor", "Home")
CORNERS = ((4, 0), (0, 0))               # where each team starts
UP, DOWN, LEFT, RIGHT = (0, 1), (0, -1), (-1, 0), (1, 0)
# The 12 places in the manual's picture. A kick from another one goes wide.
SPOTS = {(1, 3), (2, 3), (3, 3), *((x, 2) for x in range(5)),
         (0, 1), (2, 1), (4, 1), (2, 0)}


def box(columns: tuple, rows: tuple) -> set[tuple]:
    return {(x, y) for x in columns for y in rows}


# The manual's letters, and the part of the field that each one keeps to.
ZONES = {"C": box((1, 2), (1, 2)), "D": box((2, 3), (1, 2)),
         "E": box((0, 1, 2, 3, 4), (2, 3)),
         "A": box((0,), (2, 3)), "B": box((4,), (2, 3))}
KEEPER = box((1, 2, 3), (2, 3))
WANDERERS = ("A", "B")                   # these two move at random
# Where they line up, for each team that starts.
STARTS = ({"A": (0, 2), "E": (1, 2), "D": (3, 2), "B": (4, 2), "C": (1, 1)},
          {"A": (0, 2), "C": (1, 2), "E": (3, 2), "B": (4, 2), "D": (3, 1)})

READY = "ready"              # waits for an arrow, as the original does
LIVE = "live"
SHOT = "shot"
FREE = "free"                # a blocked or wide ball comes back
PAUSE = "pause"              # after a goal, a whistle or a half
OVER = "over"
MOVING = (LIVE, SHOT, FREE)

# Seconds between moves of the blockers. The goalkeeper moves twice as often.
BEATS = {"half speed": 0.9, "1, regular": 0.45, "2, fast": 0.225,
         "super fast": 0.15}
REGULAR = "1, regular"
STEP = 0.4                   # how likely a blocker is to move on its beat
GUARD = 0.22                 # and the goalkeeper, on his
POUNCE = 0.25                # the goalkeeper, on a man beside him
BALL = 0.33                  # the ball, for each light, at every speed
MINUTES = 45                 # on the clock, for one half
ATTACK = 10 / MINUTES        # part of a half that one attack may last


@dataclass(frozen=True)
class Rules:
    speed: str = REGULAR
    blockers: int = 5
    keeper: bool = True
    half_seconds: float = 240.0


def toward(start: tuple, goal: tuple) -> tuple:
    """The next light on the way, straight or diagonal."""
    return tuple(a + (b > a) - (b < a) for a, b in zip(start, goal))


def way(start: tuple) -> list[tuple]:
    """The lights from a place to the goal, without the start."""
    out = []
    while start != GOAL:
        start = toward(start, GOAL)
        out.append(start)
    return out


def steps_apart(a: tuple, b: tuple) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def beside(a: tuple, b: tuple) -> bool:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= 1


def inside(place: tuple) -> bool:
    return 0 <= place[0] < COLUMNS and 0 <= place[1] < ROWS


class Original(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__()
        self.rules = rules
        self.dice = random.Random(seed)
        self.scores = [0, 0]
        self.half = 1
        self.clock = rules.half_seconds
        self.team = VISITOR
        self.after = None                # what comes after a pause
        self.line_up()

    def line_up(self) -> None:
        self.attack_clock = self.rules.half_seconds * ATTACK
        self.place = CORNERS[self.team]
        names = list(ZONES)[:self.rules.blockers]
        self.men = {name: STARTS[self.team][name] for name in names}
        self.keeper = (2, 3) if self.rules.keeper else None
        self.ball: tuple | None = None   # when nobody of the team has it
        self.route: list[tuple] = []
        self.good = False                # this kick goes in unless stopped
        self.beat = BEATS[self.rules.speed]
        self.keeper_beat = self.beat / 2
        self.wait = 0.0
        self.state = READY
        self.tell("ready")

    # ---- the player ------------------------------------------------------
    @property
    def everyone(self) -> list[tuple]:
        """The blockers, then the goalkeeper."""
        return [*self.men.values(), *([self.keeper] if self.keeper else [])]

    def move(self, step: tuple) -> None:
        if self.state not in (READY, *MOVING):
            return
        place = self.place[0] + step[0], self.place[1] + step[1]
        if not inside(place):
            self.tell("edge")
            return
        if place in self.men.values():
            self.tell("bump")
            return
        if self.state == READY:
            self.state = LIVE
            self.tell("start")
        if place == self.keeper:         # nobody walks past him
            if self.state == LIVE:
                self.turnover("keeper")
            else:
                self.tell("bump")
            return
        self.place = place
        self.tell("step", place)
        if self.state == FREE and self.ball == place:
            self.recover()

    def shoot(self) -> None:
        if self.state != LIVE:
            return
        self.good = self.place in SPOTS
        self.route = way(self.place)
        self.ball, self.wait, self.state = self.place, BALL, SHOT
        self.tell("shot")

    def recover(self) -> None:
        self.ball, self.route, self.state = None, [], LIVE
        self.attack_clock = self.rules.half_seconds * ATTACK
        self.tell("recovered")

    def is_open(self) -> bool:
        """Would a kick go in, if nobody moved?"""
        return self.place in SPOTS and not set(way(self.place)) & set(
            self.everyone)

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        """The order: blockers, goalkeeper, ball, clocks."""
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
        self.keeper_beat -= TICK
        if ran_out(self.keeper_beat):
            self.keeper_beat = BEATS[self.rules.speed] / 2
            self.guard_goal()
        if self.state in (SHOT, FREE):
            self.wait -= TICK
            if ran_out(self.wait):
                self.wait = BALL
                self.fly() if self.state == SHOT else self.fall()
        if self.state in MOVING:
            self.run_clocks()

    def run_clocks(self) -> None:
        self.clock = max(0.0, self.clock - TICK)
        if ran_out(self.clock) and self.state != SHOT:
            self.end_half()
            return
        self.attack_clock = max(0.0, self.attack_clock - TICK)
        # A ball that is on its way may still go in.
        if ran_out(self.attack_clock) and self.state != SHOT:
            self.turnover("time")

    def pause(self, seconds: float, after) -> None:
        self.state, self.wait, self.after = PAUSE, seconds, after

    def turnover(self, why: str) -> None:
        self.tell("whistle", why)

        def other_team():
            self.team = 1 - self.team
            self.line_up()
        self.pause(1.2, other_team)

    def end_half(self) -> None:
        if self.half == 2:
            self.state = OVER
            self.tell("game over")
            return
        self.half = 2
        self.tell("half")

        def second_half():
            self.clock, self.team = self.rules.half_seconds, HOME
            self.line_up()
        self.pause(2.2, second_half)

    # ---- the ball --------------------------------------------------------
    def fly(self) -> None:
        self.ball = self.route.pop(0)
        if self.ball == self.keeper:
            self.turnover("caught")
        elif self.ball in self.men.values():
            self.state = FREE
            self.tell("blocked", self.ball)
        elif self.route:
            self.tell("ball", self.ball)
        elif self.good:
            self.scores[self.team] += 1
            self.tell("goal", self.team)
            self.pause(1.9, self.line_up)
        else:                            # it bounces off beside the goal
            self.ball, self.state = (2, 3), FREE
            self.tell("wide")

    def fall(self) -> None:
        """A free ball comes back a row at a time, and out at the rear."""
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
    def between(self) -> tuple[float, float]:
        """The point midway between the man with the ball and the goal."""
        return ((self.place[0] + GOAL[0]) / 2, (self.place[1] + GOAL[1]) / 2)

    def nearer(self, spots, place: tuple, goal: tuple) -> tuple | None:
        """The free light beside a place that is nearest to a goal."""
        def far(spot):
            return (spot[0] - goal[0]) ** 2 + (spot[1] - goal[1]) ** 2
        best = min((spot for spot in sorted(spots)
                    if steps_apart(spot, place) == 1 and spot != self.place
                    and spot not in self.everyone), key=far, default=None)
        return best if best and far(best) < far(place) else None

    def defend(self) -> None:
        """A and B wander. C, D and E get between the man and the goal."""
        for name in self.dice.sample(sorted(self.men), len(self.men)):
            if self.dice.random() >= STEP:
                continue
            place = self.men[name]
            if name in WANDERERS:
                free = [spot for spot in sorted(ZONES[name])
                        if spot != self.place and spot not in self.everyone]
                step = self.dice.choice(free) if free else None
            else:
                step = self.nearer(ZONES[name], place, self.between())
            if step:
                self.men[name] = step
                self.tell("defender", name)

    def guard_goal(self) -> None:
        """He stands between the man and the goal, and attacks up close."""
        if not self.keeper:
            return
        place = self.keeper
        near = beside(place, self.place) and self.place in KEEPER
        if self.state == LIVE and near and self.dice.random() < POUNCE:
            self.keeper = self.place
            self.turnover("keeper")
            return
        # On the last light that a kick from here passes.
        lane = [spot for spot in way(self.place) if spot in KEEPER]
        goal = lane[-1] if lane and not near else (2, 3)
        step = self.nearer(KEEPER, place, goal)
        if step and self.dice.random() < GUARD:
            self.keeper = step
            self.tell("keeper", step)
            if self.state == SHOT and step == self.ball:
                self.turnover("caught")

    # ---- what the numbers show -------------------------------------------
    @property
    def minutes(self) -> int:
        """Its minutes are shorter than real ones."""
        return int(self.clock / self.rules.half_seconds * MINUTES + 0.999)

    @property
    def attack_minutes(self) -> int:
        return int(self.attack_clock / self.rules.half_seconds * MINUTES
                   + 0.999)

    def leader(self) -> int | None:
        if self.scores[0] == self.scores[1]:
            return None
        return self.scores.index(max(self.scores))
