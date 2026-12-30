"""The electronic pinball of 1979, after its manual.

This file knows nothing about sound, pictures or the keyboard. The ball is
one light that jumps from place to place. Every way goes from one feature of
the table to the next one. The places are those of the lights of the old
handheld, and the ways between them are new ones.
"""
import random

from engine import TICK, Engine
from players import OVER

READY, SHOOTING, MOVING = "ready", "shooting", "moving"
LEFT, RIGHT = "left", "right"

# The number of each light and its place. x goes to 96 and y to 170.
LIGHTS = {
    1: (92, 137), 2: (92, 119), 3: (92, 101), 4: (92, 83), 5: (92, 65),
    6: (86, 48), 7: (75, 34), 8: (62, 28), 9: (49, 25), 10: (36, 28),
    11: (23, 34), 12: (36, 45), 13: (49, 43), 14: (62, 45), 15: (75, 56),
    16: (67, 61), 17: (54, 67), 18: (36, 59), 19: (23, 56), 20: (8, 59),
    21: (17, 74), 22: (28, 70), 23: (43, 74), 24: (60, 83), 25: (68, 74),
    26: (82, 74), 27: (79, 92), 28: (62, 101), 29: (49, 92), 30: (32, 83),
    31: (19, 92), 32: (34, 92), 33: (23, 110), 34: (34, 110), 35: (49, 114),
    36: (75, 110), 37: (15, 128), 38: (34, 123), 39: (65, 123),
    40: (15, 150), 41: (28, 141), 42: (45, 137), 43: (53, 137),
    44: (71, 141), 45: (40, 154), 46: (49, 154), 47: (58, 154),
    48: (49, 168)}

LANES = {12: 18, 13: 29, 14: 25}         # each lights the bumper below it
BUMPERS = (18, 29, 25)
TOP_GATE, CAVE_GATE, FREE_GATE, KICKER = "top arch", "cave", "free ball", \
    "kicker"
GATES = {21: TOP_GATE, 34: CAVE_GATE, 36: FREE_GATE}
TARGETS = (TOP_GATE, CAVE_GATE, FREE_GATE, KICKER)

# From a feature to the next one. The last light of a way is a feature.
WAYS = {
    12: ((18,), (18,), (19, 22, 30)),
    13: ((17, 29), (17, 25), (17, 23, 18)),
    14: ((16, 25), (16, 25), (15,)),
    18: ((17, 16, 15), (22, 21), (23, 29), (17, 25), (22, 30),
         (19, 22, 31)),
    25: ((15,), (17, 18), (24, 28, 39, 44), (26, 27), (24, 29),
         (17, 23, 22, 21)),
    29: ((24, 25), (23, 18), (23, 30), (28, 39, 44), (35,), (24, 26, 27)),
    15: ((16, 25), (26, 27), (16, 17, 18)),
    21: ((22, 18), (31,), (22, 23, 29)),
    35: ((42, 45), (43, 47)),            # out of the hole
    36: ((28, 29), (39, 44), (39, 43, 47)),
    34: ((38, 42, 45), (38, 41), (42, 43, 47))}


class Point:
    """Where a button does something. good are the ways from an early to a
    late press, and miss those without one.
    """

    def __init__(self, side, good, miss, flipper=False):
        self.side, self.good, self.miss = side, good, miss
        self.flipper = flipper


POINTS = {
    31: Point(LEFT, ((22, 18), (23, 25), (23, 17, 16, 15), (24, 27),
                     (32, 28, 36)), ((33,), (33,), (30, 38, 41)), True),
    27: Point(RIGHT, ((26, 16, 14), (24, 17, 18), (24, 23, 22, 21),
                      (28, 29), (28, 35)), ((36,), (39, 44), (39, 44)),
              True),
    45: Point(LEFT, ((42, 38, 34), (42, 35), (43, 28, 25), (43, 39, 36),
                     (46, 47)), ((46, 48),), True),
    47: Point(RIGHT, ((43, 39, 36), (43, 35), (42, 32, 30), (42, 38, 34),
                      (46, 45)), ((46, 48),), True),
    30: Point(LEFT, ((23, 18), (23, 29)), ((32, 33), (32, 38, 41))),
    33: Point(LEFT, ((38, 42, 45), (32, 23, 29)), ((37,), (38, 41))),
    41: Point(LEFT, ((42, 43, 47), (38, 35)), ((45,), (37,), (45,))),
    44: Point(RIGHT, ((43, 42, 45), (39, 28, 29)), ((47,),))}
ARCH = {8: RIGHT, 10: LEFT}              # nudges in the top arch

STEP = {1: 0.30, 2: 0.21, 3: 0.14}       # seconds from light to light
PRESSES = 2                              # in a second; one more is a tilt
BALLS = 5
POWERS = (0.12, 0.45, 0.8)               # seconds the shooter is held


class Player:
    def __init__(self) -> None:
        self.score, self.ball = 0, 0     # thousands of points
        self.bumpers: set[int] = set()   # they stay lit all game


class Wildfire(Engine):
    def __init__(self, players=1, speed=2, seed=0) -> None:
        super().__init__()
        self.dice = random.Random(seed)
        self.players = [Player() for _ in range(players)]
        self.who, self.speed = 0, speed
        self.held = 0.0
        self.new_turn()

    @property
    def me(self) -> Player:
        return self.players[self.who]

    @property
    def moving(self) -> bool:
        return self.state in (MOVING, SHOOTING)

    @property
    def step(self) -> float:
        return STEP[self.speed]

    # ---- turns -----------------------------------------------------------
    def new_turn(self) -> None:
        self.me.ball += 1
        self.lit = set(TARGETS)          # those that are still to hit
        self.cave_bonus = self.tilted = False
        self.power, self.shown = 0, {}
        self.presses: dict[str, list[int]] = {LEFT: [], RIGHT: []}
        self.earned = 0                  # with this ball
        self.to_chute()
        self.tell("turn", self.who, self.me.ball)

    def to_chute(self) -> None:
        self.at, self.route, self.left = 1, [], 0.0
        self.point: Point | None = None
        self.passed = self.window = 0.0
        self.energy, self.arch, self.holding = 0, 0, 0
        self.state = READY

    def set_speed(self, speed: int) -> None:
        if self.state == READY:
            self.speed = speed
            self.tell("speed", speed)

    def add(self, thousands: int) -> None:
        if not self.tilted:
            self.me.score += thousands
            self.earned += thousands

    # ---- the buttons -----------------------------------------------------
    def shoot_down(self) -> None:
        if self.state == READY:
            self.state, self.held, self.power = SHOOTING, 0.0, 0
            self.tell("power", 0)

    def shoot_up(self) -> None:
        if self.state == SHOOTING:
            self.state = MOVING
            self.energy = (0, 1, 2, 4)[self.power] + self.dice.randrange(2)
            self.tell("shot", self.power)
            self.go((2, 3, 4, 5, 6, 7, 8), 0.45 - 0.07 * self.power)
            self.arch = -1

    def flip(self, side: str) -> None:
        """Both flippers of this side move, or the table gets a nudge."""
        if self.tilted or self.state != MOVING:
            return
        self.shown[side] = self.ticks + 14
        self.tell("flipper", side)
        recent = [t for t in self.presses[side] if self.ticks - t < 100]
        self.presses[side] = [*recent, self.ticks]
        if len(recent) >= PRESSES:
            self.tilt()
            return
        point = self.point
        if point is None or point.side != side:
            return
        share = min(0.999, self.passed / self.window)
        self.point = None
        if point.good == "arch":
            self.arch = -1 if self.near == 8 else 1
            self.energy = self.dice.choice((1, 2))
            self.tell("nudge", self.near)
            self.run_arch(self.near)
            return
        way = (point.good[int(share * len(point.good))] if point.flipper
               else self.dice.choice(point.good))
        self.tell("hit" if point.flipper else "nudge", self.near, share)
        self.go(way, 0.75)

    def tilt(self) -> None:
        self.tilted, self.point = True, None
        self.tell("tilt")
        self.go((46, 48) if self.at not in (46, 48) else (48,), 1)

    # ---- the ball --------------------------------------------------------
    def go(self, way, pace: float) -> None:
        self.route, self.pace = list(way), pace
        self.left = self.step * pace
        self.open_point()

    def open_point(self) -> None:
        """The button works from one light before the point on."""
        self.point = None
        if len(self.route) != 1 or self.tilted:
            return
        near = self.route[0]
        if near in ARCH and self.arch:
            self.point = Point(ARCH[near], "arch", ())
        else:
            self.point = POINTS.get(near)
        if self.point:
            self.near, self.passed = near, 0.0
            hold = 1.6 if self.point.flipper else 1.0
            self.window = self.left + self.step * hold
            self.tell("near", near, self.point.side, self.point.flipper)

    def tick(self) -> None:
        if self.state == SHOOTING:
            self.held += TICK
            power = sum(self.held >= limit for limit in POWERS)
            if power != self.power:
                self.power = power
                self.tell("power", power)
        if self.state != MOVING:
            return
        self.passed += TICK
        self.left -= TICK
        if self.left > 1e-6:
            return
        if self.route:
            self.at = self.route.pop(0)
            self.left = self.step * self.pace
            self.tell("ball", self.at)
            if self.route:
                self.open_point()
                return
            if self.point:               # it stays there for a moment
                self.left = max(TICK, self.window - self.passed)
                return
        self.arrive(self.at)

    def arrive(self, at: int) -> None:
        """The ball has come to a feature."""
        missed, self.point = self.point, None
        if self.tilted:
            if at == 48:
                self.lost("tilt")
            else:
                self.go((46, 48), 1)
        elif at in ARCH and self.arch or at in (7, 9, 11) and self.arch:
            self.run_arch(at)
        elif at in POINTS:
            way = self.dice.choice(POINTS[at].miss)
            self.go(way, 1.0 if missed else 0.9)
        elif at in LANES:
            self.arch = 0
            self.add(1)
            new = LANES[at] not in self.me.bumpers
            self.me.bumpers.add(LANES[at])
            self.tell("lane", at, new)
            self.next(1.0)
        elif at in BUMPERS:
            lit = at in self.me.bumpers
            self.add(3 if lit else 1)
            self.tell("bumper", at, lit)
            self.next(0.75)
        elif at == 15:
            self.target(KICKER)
            self.next(0.85)
        elif at in GATES:
            self.gate(at, GATES[at])
        elif at == 35:
            self.hole()
        elif at == 37:
            self.exit_lane()
        elif at == 48:
            self.add(1)
            self.lost("out")
        elif at == 1:                    # through the free ball gate
            self.to_chute()
            self.tell("free ball")
        else:
            self.next(1.0)

    def next(self, pace: float) -> None:
        self.go(self.dice.choice(WAYS[self.at]), pace)

    def run_arch(self, at: int) -> None:
        """Along the top arch until the ball is slow, then down a lane."""
        if self.energy <= 0 and at in (8, 9, 10):
            self.arch = 0
            self.go(({8: 14, 9: 13, 10: 12}[at],), 1.0)
            return
        self.energy -= 1
        if at == 11 or (at == 7 and self.arch > 0):
            self.arch = 1 if at == 11 else -1
            self.tell("twang")
        self.go((at - self.arch,), 0.9)

    def target(self, name: str) -> bool:
        """Is it hit now? A target counts only while it is lit."""
        if name not in self.lit:
            return False
        self.lit.discard(name)
        self.add(5)
        self.tell("target", name)
        if not self.lit and self.cave_lit:
            self.tell("cave lit")
        return True

    @property
    def cave_lit(self) -> bool:
        return not self.lit and len(self.me.bumpers) == 3

    def gate(self, at: int, name: str) -> None:
        if self.target(name):
            self.next(0.85)              # it bounces off
        elif name == TOP_GATE:
            self.tell("twang")
            self.arch, self.energy = 1, self.dice.randrange(1, 4)
            self.go((20, 11), 0.7)
        elif name == FREE_GATE:
            self.tell("gate")
            self.go((3, 2, 1), 1.0)
        else:
            self.add(10 if self.cave_lit else 1)
            self.cave_bonus = self.cave_bonus or self.cave_lit
            self.tell("cave", self.cave_lit)
            self.next(1.0)

    def hole(self) -> None:
        """It holds the ball for a time that nobody knows."""
        if not self.holding:
            self.holding = self.dice.randrange(1, 6) + 1
        self.holding -= 1
        if self.holding:
            self.add(1)
            self.tell("hole", self.holding)
            self.left = 1.0
        else:
            self.tell("thrown out")
            self.next(0.8)

    def exit_lane(self) -> None:
        if KICKER not in self.lit:
            self.tell("kicked")
            self.go((38, 42, 43, 47), 0.8)
        else:
            self.add(1)
            self.tell("exit lane")
            self.at = 40
            self.lost("exit")

    # ---- the end of a ball -----------------------------------------------
    def lost(self, why: str) -> None:
        bonus = []
        if not self.tilted:
            if len(self.me.bumpers) == 3:
                bonus.append(("three bumpers", 15))
            if not self.lit:
                bonus.append(("four targets", 20))
            if self.cave_bonus:
                bonus.append(("the cave", 40))
        for _, worth in bonus:
            self.add(worth)
        self.state = OVER
        self.tell("lost", why, self.who, self.me.ball, tuple(bonus),
                  self.me.score)
        if self.who == len(self.players) - 1 and self.me.ball == BALLS:
            best = max(p.score for p in self.players)
            self.tell("game over", [i for i, p in enumerate(self.players)
                                    if p.score == best])
            return
        self.who = (self.who + 1) % len(self.players)
        self.new_turn()
