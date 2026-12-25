"""Rules of LED Ski Slalom. No sound, picture or keys here.

The slope has five lanes, 0 to 4 from the left. Distances are in squares. You
see and hear 12 squares ahead. Speeds are in miles an hour, and MPH of them
move you one square in a second.

Nothing on the slope moves, except you. The whole course follows from its
number, so the same number is always the same course.
"""
import random
from dataclasses import dataclass
from operator import attrgetter

from engine import TICK, Engine, ran_out

READY = "ready"
LIVE = "live"
FALLEN = "fallen"            # you lie in the snow; the clock goes on
OVER = "over"

LANES, SIGHT = 5, 12
MPH = 10.0
SLOWEST = 8.0                # a snowplow never stops you completely
PUSH, TUCK, DRAG, PLOW = 14.0, 13.0, 5.0, 34.0       # miles an hour a second
QUICK_TURN, SPEED_TURN = 0.12, 200.0     # see turn_time()
TOUCH = 0.6                  # nearer than this to a tree is a fall
FALL_TIME = 2.0
UP_AGAIN = 12.0              # your speed after a fall
ROUGH_LONG = 3               # squares
ROUGH_SPEED, ROUGH_DRAG, ROUGH_TURN = 14.0, 40.0, 1.6
WARNING = 0.9                # seconds before you would hit a tree
FIRST_GATE, RUN_OUT = 14, 8  # squares before the first gate, after the last
GATE_POINTS = 10
GATE, TREE, ROUGH = "gate", "tree", "rough"


@dataclass(frozen=True)
class Level:
    glide: float             # the speed you get with no keys
    top: float               # the speed you get in a tuck
    course: float            # the course can be skied at this speed
    gap: tuple[int, int]     # squares from one gate to the next
    trees: float             # the chance of one between two gates
    rough: float
    miss: float              # seconds added for a missed gate


LEVELS = {
    "easy": Level(22, 45, 25, (10, 13), 0.25, 0.15, 2),
    "standard": Level(28, 55, 32, (8, 11), 0.45, 0.25, 3),
    "challenging": Level(34, 65, 40, (7, 10), 0.65, 0.35, 4)}


@dataclass(frozen=True)
class Snow:
    turn: float              # how long a turn takes, against packed snow
    plow: float              # how well you brake
    top: float


SNOWS = {"packed": Snow(1.0, 1.0, 1.0), "icy": Snow(1.3, 0.55, 1.05),
         "powder": Snow(1.1, 1.2, 0.85)}


@dataclass(frozen=True)
class Rules:
    level: str = "standard"
    gates: int = 25          # 0: go on until the time is up
    snow: str = "packed"
    drill: str = ""          # practice: slow gates, gates, hazards, slowly


@dataclass(frozen=True)
class Thing:
    """A gate, a tree, or a rough patch that begins here."""
    kind: str
    lane: int
    at: int                  # squares from the start


IN_ORDER = attrgetter("at", "kind", "lane")


@dataclass
class Tally:
    passed: int = 0
    missed: int = 0
    falls: int = 0
    row: int = 0             # gates in a row
    best_row: int = 0
    top: float = 0.0


def turn_time(speed: float) -> float:
    """Seconds before you can turn again. Fast skis turn slowly."""
    return QUICK_TURN + speed / SPEED_TURN


# ---- laying out a course -------------------------------------------------
PLAN = 0.25                  # the planner looks at every quarter of a square
REACT, EACH = 0.6, 0.12      # seconds after a gate, and more for each turn


def covers(thing: Thing, lane: int, at: float, spare: float = 0.0) -> bool:
    """Is this place in the tree or in the rough snow?"""
    if thing.kind == GATE or thing.lane != lane:
        return False
    long = ROUGH_LONG if thing.kind == ROUGH else 0
    return thing.at - TOUCH - spare < at < thing.at + long + TOUCH + spare


def way_down(things: list[Thing], lane: int, start: int, end: int,
             goal: int | None, speed: float,
             slower: float = 1.0) -> list[int] | None:
    """A clean way from one gate to the next at a steady speed.

    Returns the lane at every quarter of a square, or None. It plans for a
    skier who waits REACT seconds after a gate, and EACH seconds more than the
    rules ask before every further turn.
    """
    step = PLAN * MPH / speed                        # seconds
    turn = turn_time(speed) * slower + EACH
    # For each lane that can be reached: seconds to wait, and the way there.
    ready: dict[int, tuple[float, tuple]] = {lane: (REACT, ((), lane))}
    for number in range(1, round((end - start) / PLAN) + 1):
        at = start + number * PLAN
        after: dict[int, tuple[float, tuple]] = {}
        for here, (left, way) in ready.items():
            choices = [(here, max(0.0, left - step))]
            if left <= 1e-9:
                choices += [(here - 1, turn), (here + 1, turn)]
            for there, wait in choices:
                if not 0 <= there < LANES or any(
                        covers(t, there, at, 0.3) for t in things):
                    continue
                if there not in after or wait < after[there][0]:
                    after[there] = (wait, (way, there))
        ready = after
    ends = [value for there, value in ready.items() if goal in (None, there)]
    if not ends:
        return None
    way, lanes = min(ends, key=lambda item: item[0])[1], []
    while way:
        way, here = way
        lanes.append(here)
    return lanes[::-1]


class Course:
    """Gates, trees and rough snow, made from a number, gate by gate."""

    def __init__(self, rules: Rules, seed: int) -> None:
        self.rules, self.level = rules, LEVELS[rules.level]
        self.dice = random.Random(seed)
        self.gates: list[Thing] = []
        self.hazards: list[Thing] = []
        self.lane, self.end = LANES // 2, 0          # the last gate so far
        while len(self.gates) < rules.gates:
            self.add_gate()
        self.finish = self.end + RUN_OUT if rules.gates else None

    def grow(self, far: float) -> None:
        """An endless course is made well before you can see it."""
        while not self.rules.gates and self.end < far:
            self.add_gate()

    def add_gate(self) -> None:
        dice, level, drill = self.dice, self.level, self.rules.drill
        slower = SNOWS[self.rules.snow].turn
        gap = dice.randint(*level.gap) if self.end else FIRST_GATE
        at = self.end + gap
        lanes = [lane for lane in range(LANES) if way_down(
            [], self.lane, self.end, at, lane, level.course, slower)]
        # A gate straight ahead is allowed, but not often.
        others = [lane for lane in lanes if lane != self.lane]
        lane = (dice.choice(others) if others and dice.random() < 0.88
                else self.lane)
        between: list[Thing] = []
        for kind, chance in ((TREE, level.trees), (ROUGH, level.rough)):
            if drill in ("slow gates", "gates"):
                chance = 0.0
            elif drill == "hazards":
                chance = 0.75
            if dice.random() >= chance:
                continue
            for _ in range(6):               # look for a place that is fair
                long = ROUGH_LONG if kind == ROUGH else 0
                low, high = sorted((self.lane, lane))
                new = Thing(kind, dice.randint(max(0, low - 1),
                                               min(LANES - 1, high + 1)),
                            dice.randint(self.end + (2 if long else 3),
                                         at - 2 - long))
                near = any(t.lane == new.lane for t in between)
                goal = None if drill == "hazards" else lane
                if not near and way_down(
                        between + [new], self.lane, self.end, at, goal,
                        level.course, slower):
                    between.append(new)
                    break
        if drill == "hazards":               # you may be in any lane
            lane = dice.randrange(LANES)
        else:
            self.gates.append(Thing(GATE, lane, at))
        self.hazards += sorted(between, key=lambda t: t.at)
        self.lane, self.end = lane, at

    def everything(self) -> list[Thing]:
        """In the order in which you come to it."""
        return sorted(self.gates + self.hazards, key=IN_ORDER)


class Game(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__()
        self.rules, self.level = rules, LEVELS[rules.level]
        self.snow, self.seed = SNOWS[rules.snow], seed
        self.course = Course(rules, seed)
        self.course.grow(SIGHT * 3)
        self.state = READY
        self.lane, self.speed, self.far = LANES // 2, 0.0, 0.0
        self.time = 0.0                      # seconds skied
        self.penalty = 0.0
        self.clock = 30.0                    # an endless run only
        self.up = self.down = False
        self.way = 0                         # the arrow that is held
        self.tapped = 0
        self.turn_wait = self.fall_left = 0.0
        self.was_rough = False
        self.gone: set[Thing] = set()        # trees you have hit
        self.tally = Tally()
        self.why = ""

    # ---- what is known ---------------------------------------------------
    @property
    def practice(self) -> bool:
        return bool(self.rules.drill)

    @property
    def endless(self) -> bool:
        return not self.rules.gates and not self.practice

    @property
    def points(self) -> int:
        return self.tally.passed * GATE_POINTS

    @property
    def total(self) -> float:
        """The time that counts."""
        return self.time + self.penalty

    @property
    def gates_done(self) -> int:
        return self.tally.passed + self.tally.missed

    def next_gate(self) -> Thing | None:
        """The next gate, if it is in the picture."""
        gates, number = self.course.gates, self.gates_done
        if number < len(gates) and gates[number].at - self.far <= SIGHT:
            return gates[number]
        return None

    def in_sight(self) -> list[Thing]:
        """What the picture shows ahead of you, the nearest first."""
        there = [t for t in self.course.hazards + self.course.gates
                 if t.at - self.far <= SIGHT and self.near_end(t) >= 0
                 and t not in self.gone]
        return sorted(there, key=IN_ORDER)

    def near_end(self, thing: Thing) -> float:
        """How far ahead the thing ends. Below 0 it is behind you."""
        long = ROUGH_LONG if thing.kind == ROUGH else 0
        return thing.at + long - self.far

    def hazard(self, lane: int) -> Thing | None:
        """The next tree or rough snow in a lane, if it is in the picture."""
        for thing in self.in_sight():
            if thing.lane == lane and thing.kind != GATE:
                return thing
        return None

    @property
    def danger(self) -> bool:
        """Will you hit a tree in your lane very soon?"""
        thing = self.hazard(self.lane)
        return (self.state == LIVE and thing is not None
                and thing.kind == TREE and self.speed > 0
                and (thing.at - self.far - TOUCH) * MPH / self.speed
                < WARNING)

    @property
    def in_rough(self) -> bool:
        return any(t.kind == ROUGH and t.lane == self.lane
                   and t.at <= self.far <= t.at + ROUGH_LONG
                   for t in self.course.hazards)

    # ---- the skier -------------------------------------------------------
    def begin(self) -> None:
        if self.state == READY:
            self.state = LIVE
            self.tell("start")

    def steer(self, way: int) -> None:
        """An arrow goes down (-1 or 1) or up (0)."""
        self.way = way
        if way and self.state == LIVE:
            self.tapped = way
            self.turn()

    def lean(self, up: bool, down: bool) -> None:
        self.up, self.down = up, down

    def turn(self) -> None:
        way = self.tapped or self.way
        if not way or not ran_out(self.turn_wait) or self.state != LIVE:
            return
        self.tapped = 0
        if not 0 <= self.lane + way < LANES:
            self.turn_wait = 0.3
            self.tell("edge", way)
            return
        self.turn_wait = (turn_time(self.speed) * self.snow.turn
                          * (ROUGH_TURN if self.in_rough else 1.0))
        self.lane += way
        self.tell("lane", self.lane, way)
        self.touch()

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        if self.state not in (LIVE, FALLEN):
            return
        self.turn_wait -= TICK
        self.time += TICK
        if self.state == FALLEN:
            self.fall_left -= TICK
            if ran_out(self.fall_left):
                self.state, self.speed = LIVE, UP_AGAIN
                self.tell("up again", self.lane)
        else:
            self.turn()                      # before you reach the gate
        if self.state == LIVE:
            self.change_speed()
            self.far += self.speed / MPH * TICK
            self.touch()
        self.pass_gates()
        self.course.grow(self.far + SIGHT * 3)
        self.run_clock()

    def change_speed(self) -> None:
        glide, top = self.level.glide, self.level.top * self.snow.top
        if self.rules.drill in ("slow gates", "slowly"):
            glide = top = 16.0
        rough = self.in_rough
        if rough != self.was_rough:
            self.was_rough = rough
            self.tell("rough" if rough else "smooth")
        speed = self.speed
        if rough and speed > ROUGH_SPEED:
            speed = max(ROUGH_SPEED, speed - ROUGH_DRAG * TICK)
        elif self.down:
            speed = (max(SLOWEST, speed - PLOW * self.snow.plow * TICK)
                     if speed > SLOWEST
                     else min(SLOWEST, speed + PUSH * TICK))
        elif rough:
            speed = min(ROUGH_SPEED, speed + PUSH * TICK)
        elif speed < glide:
            speed = min(glide, speed + PUSH * TICK)
        elif self.up:
            speed = min(top, speed + TUCK * (1.3 - speed / top) * TICK)
        else:
            speed = max(glide, speed - DRAG * TICK)
        self.speed = min(speed, top)
        self.tally.top = max(self.tally.top, self.speed)

    def touch(self) -> None:
        for tree in self.course.hazards:
            if (tree.kind == TREE and tree.lane == self.lane
                    and tree not in self.gone
                    and abs(tree.at - self.far) < TOUCH):
                self.gone.add(tree)          # you get up beside it
                self.state, self.speed = FALLEN, 0.0
                self.fall_left, self.tapped = FALL_TIME, 0
                self.tally.falls += 1
                self.tally.row = 0
                self.tell("fall")
                return

    def pass_gates(self) -> None:
        tally, gates = self.tally, self.course.gates
        while (self.gates_done < len(gates)
               and gates[self.gates_done].at <= self.far):
            gate = gates[self.gates_done]
            if gate.lane == self.lane:
                tally.passed += 1
                tally.row += 1
                tally.best_row = max(tally.best_row, tally.row)
                self.tell("passed", gate.lane)
                if self.endless:             # less and less time
                    self.clock += max(1.5, 3.0 - 0.02 * tally.passed)
            else:
                tally.missed += 1
                tally.row = 0
                self.tell("missed", 1 if gate.lane > self.lane else -1)
                if not self.practice and not self.endless:
                    self.penalty += self.level.miss

    def run_clock(self) -> None:
        if self.course.finish and self.far >= self.course.finish:
            self.end("finish")
        elif self.endless:
            before, self.clock = self.clock, max(0.0, self.clock - TICK)
            for mark in (10, 5, 4, 3, 2, 1):
                if self.clock <= mark < before:
                    self.tell("time", mark)
            if ran_out(self.clock):
                self.end("time")

    def end(self, why: str) -> None:
        self.state, self.why = OVER, why
        self.tell("game over")
