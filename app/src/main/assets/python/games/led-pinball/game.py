"""Pinball with a ball that rolls: tables of nine columns and fifteen rows.

This file knows nothing about sound, pictures or the keyboard. x goes from
left to right and y from the top down. The ball has a place and a speed, and
all steps are equally long, so the same presses always give the same game.
"""
import math
import random
from dataclasses import dataclass, field

from engine import TICK, Engine
from players import OVER

READY, SHOOTING, MOVING = "ready", "shooting", "moving"
LEFT, RIGHT = "left", "right"
SIZE = 0.3                               # half of the ball
FASTEST = 19.0
AGAIN = 0.3                              # seconds before it counts again
WALL = 8.3                               # right of it is the shooter lane
SHOTS = (17.0, 18.5, 20.0, 21.5)
UP = 0.2                                 # how long a tap lifts a flipper


@dataclass
class Bumper:
    name: str
    x: float
    y: float
    r: float = 0.6
    points: int = 100
    push: float = 9.0


@dataclass
class Target:
    """A short wall that goes dark when it is hit."""
    name: str
    line: tuple
    points: int = 250


@dataclass
class Lane:
    """The ball rolls over it."""
    name: str
    x: float
    y: float
    points: int = 50


@dataclass
class Table:
    name: str
    bumpers: list
    targets: list
    lanes: list
    walls: list = field(default_factory=list)
    bonus: int = 2000                    # for all targets


FRAME = [
    (0, 0, 0, 15), (0, 0, 9, 0), (9, 1.3, 9, 15), (7.7, 0, 9, 1.3),
    (0, 1.0, 1.0, 0),                    # both upper corners are round
    (0, 11.0, 1.9, 12.5), (WALL, 11.0, 6.4, 12.5)]
GATE = (WALL, 1.6, WALL, 15)             # between the lane and the table
CLOSED = (WALL, 0, WALL, 1.6)            # shut after the ball came through
FLIPPERS = {LEFT: ((1.9, 12.5), (3.6, 13.3), (3.5, 11.9)),
            RIGHT: ((6.4, 12.5), (4.7, 13.3), (4.8, 11.9))}

TABLES = {
    "Comet": Table(
        "Comet", [Bumper("left moon", 2.3, 4.7), Bumper("right moon", 6.0,
                                                        4.7),
                  Bumper("comet", 4.15, 6.9, 0.7, 200)],
        [Target("upper left star", (0.05, 5.0, 0.05, 6.2)),
         Target("lower left star", (0.05, 7.4, 0.05, 8.6)),
         Target("upper right star", (8.25, 5.0, 8.25, 6.2)),
         Target("lower right star", (8.25, 7.4, 8.25, 8.6))],
        [Lane("left lane", 2.2, 1.9), Lane("middle lane", 4.15, 1.9),
         Lane("right lane", 6.1, 1.9)],
        [(3.2, 1.4, 3.2, 2.4), (5.1, 1.4, 5.1, 2.4)]),
    "Harbor": Table(
        "Harbor", [Bumper("lighthouse", 4.15, 5.2, 1.0, 150, 10),
                   Bumper("left buoy", 1.5, 8.2, 0.45),
                   Bumper("right buoy", 6.8, 8.2, 0.45)],
        [Target("first ship", (1.4, 2.3, 2.3, 2.3), 200),
         Target("second ship", (2.8, 1.8, 3.6, 1.8), 200),
         Target("third ship", (4.7, 1.8, 5.5, 1.8), 200),
         Target("fourth ship", (6.0, 2.3, 6.9, 2.3), 200)],
        [Lane("left channel", 0.6, 6.0, 100),
         Lane("right channel", 7.7, 6.0, 100)],
        [(1.2, 5.0, 1.6, 6.4), (7.1, 5.0, 6.7, 6.4)], 3000),
    "Crystal": Table(
        "Crystal", [Bumper("red crystal", 2.0, 6.5, 0.55, 150),
                    Bumper("blue crystal", 6.3, 3.6, 0.55, 150),
                    Bumper("small crystal", 5.6, 8.0, 0.4, 100, 8)],
        [Target("high rock", (2.9, 3.4, 3.9, 3.0), 300),
         Target("left rock", (0.05, 3.2, 0.05, 4.4), 300),
         Target("right rock", (8.25, 6.4, 8.25, 7.6), 300)],
        [Lane("cavern", 4.0, 5.2, 150), Lane("left tunnel", 0.6, 9.6, 100),
         Lane("right tunnel", 7.7, 9.6, 100)],
        [(4.9, 5.0, 4.9, 6.2), (3.1, 5.0, 3.1, 6.2)], 2500)}


def nearest(line, x: float, y: float) -> tuple[float, float, float]:
    """The point of a wall that is nearest, and how far along it is."""
    x1, y1, x2, y2 = line
    dx, dy = x2 - x1, y2 - y1
    along = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy)
                         / (dx * dx + dy * dy)))
    return x1 + along * dx, y1 + along * dy, along


class Pinball(Engine):
    """seconds is the time of a game, or 0. Then balls counts."""

    def __init__(self, table: Table, seed=0, speed=1.0, bounce=0.55,
                 balls=3, seconds=0, practice=False) -> None:
        super().__init__()
        self.table, self.dice = table, random.Random(seed)
        self.speed, self.bounce = speed, bounce
        self.balls, self.practice = balls, practice
        self.left = float(seconds)
        self.timed = bool(seconds)
        self.score, self.ball, self.good = 0, 0, 0
        self.dark: set[str] = set()      # targets that were hit
        self.lanes: set[str] = set()
        self.new_ball()

    @property
    def moving(self) -> bool:
        return self.state in (MOVING, SHOOTING)

    # ---- balls -----------------------------------------------------------
    def new_ball(self) -> None:
        self.ball += 1
        self.x, self.y, self.vx, self.vy = 8.65, 14.0, 0.0, 0.0
        self.up = {LEFT: 0.0, RIGHT: 0.0}    # seconds that it stays up
        self.down = {LEFT: False, RIGHT: False}
        self.stroke = {LEFT: 0.0, RIGHT: 0.0}
        self.counted: dict[str, float] = {}
        self.inside, self.enough = False, 0.0
        self.zone, self.stuck, self.power, self.held = "", 0.0, 0, 0.0
        self.state = READY
        if self.practice:                # it falls on a flipper
            self.x = 2.7 if self.ball % 2 else 5.6
            self.y, self.inside, self.state = 8.0, True, MOVING
        self.tell("turn", self.ball)

    def shoot_down(self) -> None:
        if self.state == READY:
            self.state, self.held, self.power = SHOOTING, 0.0, 0
            self.tell("power", 0)

    def shoot_up(self) -> None:
        if self.state == SHOOTING:
            self.state = MOVING
            self.vy = -SHOTS[self.power] - self.dice.random()
            self.tell("shot", self.power)

    def flip(self, side: str, hold: bool = False) -> None:
        """One tap lifts the flipper for a moment, or as long as it is held.
        """
        if self.state != MOVING or self.up[side] > 0:
            return
        self.up[side], self.down[side] = UP, hold
        self.stroke[side] = 0.09         # only a moving flipper hits
        self.tell("flipper", side)
        self.strike(side)

    def let_go(self, side: str) -> None:
        self.down[side] = False

    def strike(self, side: str) -> bool:
        """Does the flipper hit the ball? Near its tip the ball goes across
        the table, and near its other end it goes up on the same side.
        """
        along = self.on_flipper(side)
        if along is None:
            return False
        angle = math.radians(-14 + 52 * along)
        way = 1 if side == LEFT else -1
        speed = 14.5 + 2.5 * along
        self.vx = way * math.sin(angle) * speed
        self.vy = -math.cos(angle) * speed
        self.y -= 0.25
        self.stroke[side] = 0.0
        self.zone = ""
        self.good += 1
        self.enough = 1.2 if self.practice else 0.0
        self.tell("hit", side, along)
        return True

    def on_flipper(self, side: str) -> float | None:
        """How far along the flipper the ball is, if it can be hit now."""
        pivot, low, high = FLIPPERS[side]
        for tip, reach in ((low, 0.75), (high, 0.25)):
            if tip == high and self.stroke[side] <= 0:
                break                    # only a rising flipper is there
            px, py, along = nearest((*pivot, *tip), self.x, self.y)
            if math.hypot(self.x - px, self.y - py) < SIZE + reach \
                    and self.y < py + 0.1:
                return along
        return None

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        if self.state == SHOOTING:
            self.held += TICK
            power = min(3, int(self.held / 0.35))
            if power != self.power:
                self.power = power
                self.tell("power", power)
        if self.state != MOVING:
            return
        if self.timed:
            before, self.left = self.left, self.left - TICK
            if int(before) != int(self.left) and int(before) in (
                    60, 30, 10, 5, 4, 3, 2, 1):
                self.tell("time left", int(before))
            if self.left <= 0:
                self.left = 0.0
                self.finish()
                return
        if self.enough > 0:              # practice: on to the next ball
            self.enough -= TICK
            if self.enough <= 0:
                self.next_ball()
                return
        step = TICK * self.speed
        for side in (LEFT, RIGHT):
            if not self.down[side]:
                self.up[side] = max(0.0, self.up[side] - TICK)
            if self.stroke[side] > 0:    # the ball can still come into it
                self.stroke[side] -= TICK
                self.strike(side)
        self.counted = {name: left - step for name, left
                        in self.counted.items() if left > step}
        for _ in range(2):
            self.roll(step / 2)
            if self.state != MOVING:
                return
        self.look()

    def roll(self, step: float) -> None:
        self.vy += 9.5 * step
        speed = math.hypot(self.vx, self.vy)
        if speed > FASTEST:
            self.vx *= FASTEST / speed
            self.vy *= FASTEST / speed
        self.x += self.vx * step
        self.y += self.vy * step
        for line in (*FRAME, GATE, *self.table.walls):
            self.wall(line)
        if self.inside:
            self.wall(CLOSED)
        elif self.x < WALL - SIZE:
            self.inside = True
        for side, (pivot, low, high) in FLIPPERS.items():
            self.wall((*pivot, *(high if self.up[side] > 0 else low)), 0.25)
        for target in self.table.targets:
            if self.wall(target.line) and self.counts(target.name):
                self.target(target)
        for bumper in self.table.bumpers:
            self.bumper(bumper)
        for lane in self.table.lanes:
            if math.hypot(self.x - lane.x, self.y - lane.y) < 0.55 \
                    and self.counts(lane.name):
                self.add(lane.points)
                self.lanes.add(lane.name)
                self.tell("lane", lane.name)
        if self.y > 14.6:
            if self.inside:
                self.drain()
            else:                        # it fell back into the lane
                self.x, self.y, self.vx, self.vy = 8.65, 14.0, 0.0, 0.0
                self.state = READY
                self.tell("came back")

    def counts(self, name: str) -> bool:
        """The same thing does not count twice for one touch."""
        fresh = name not in self.counted
        self.counted[name] = AGAIN
        return fresh

    def wall(self, line, bounce: float | None = None) -> bool:
        """Push the ball out of a wall and turn it around."""
        px, py, _ = nearest(line, self.x, self.y)
        dx, dy = self.x - px, self.y - py
        far = math.hypot(dx, dy)
        if far >= SIZE:
            return False
        if far < 1e-9:                   # right on the line
            dx, dy, far = line[3] - line[1], line[0] - line[2], 1.0
            length = math.hypot(dx, dy)
            dx, dy = dx / length, dy / length
        else:
            dx, dy = dx / far, dy / far
        self.x, self.y = px + dx * SIZE, py + dy * SIZE
        into = self.vx * dx + self.vy * dy
        if into < 0:
            back = self.bounce if bounce is None else bounce
            self.vx -= (1 + back) * into * dx
            self.vy -= (1 + back) * into * dy
        return True

    def bumper(self, bumper: Bumper) -> None:
        dx, dy = self.x - bumper.x, self.y - bumper.y
        far = math.hypot(dx, dy) or 1e-9
        if far >= bumper.r + SIZE:
            return
        dx, dy = dx / far, dy / far
        self.x = bumper.x + dx * (bumper.r + SIZE)
        self.y = bumper.y + dy * (bumper.r + SIZE)
        into = self.vx * dx + self.vy * dy
        if into < 0:
            self.vx -= 2 * into * dx
            self.vy -= 2 * into * dy
        out = self.vx * dx + self.vy * dy
        if out < bumper.push:            # it always throws the ball away
            self.vx += (bumper.push - out) * dx
            self.vy += (bumper.push - out) * dy
        if self.counts(bumper.name):
            self.add(bumper.points)
            self.tell("bumper", self.table.bumpers.index(bumper),
                      bumper.name)

    def target(self, target: Target) -> None:
        if target.name in self.dark:
            self.tell("dark target", target.name)
            return
        self.dark.add(target.name)
        self.add(target.points)
        self.tell("target", target.name)
        if len(self.dark) == len(self.table.targets):
            self.add(self.table.bonus)
            self.dark.clear()
            self.tell("all targets", self.table.bonus)

    def add(self, points: int) -> None:
        if not self.practice:
            self.score += points

    def look(self) -> None:
        """Tell where the ball comes near a flipper, and free it if it does
        not move any more."""
        zone = ""
        if self.inside and self.vy > -1:
            zone = next((side for side in (LEFT, RIGHT)
                         if self.on_flipper(side) is not None), "")
        if zone and zone != self.zone:
            self.tell("near", zone)
        self.zone = zone
        held = any(self.down.values())
        slow = math.hypot(self.vx, self.vy) < 0.6 and not held
        self.stuck = self.stuck + TICK if slow else 0.0
        if self.stuck > 1.5:
            self.vx = self.dice.choice((-4.0, 4.0))
            self.vy, self.stuck = -5.0, 0.0
            self.tell("freed")

    def drain(self) -> None:
        self.tell("lost", self.ball)
        self.next_ball()

    def next_ball(self) -> None:
        if self.timed or self.ball < self.balls:
            self.new_ball()
        else:
            self.finish()

    def finish(self) -> None:
        self.state = OVER
        self.tell("game over")
