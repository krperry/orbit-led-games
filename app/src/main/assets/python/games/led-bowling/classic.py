"""The original Mattel Bowling, 1980. No sound, picture or keys here.

The lane has 7 columns, -3 to 3, and 0 is its middle. RESEARCH.md says where
each number comes from.
"""
import random
from dataclasses import dataclass

from engine import TICK, Engine, ran_out
from game import Sheet

EDGE = 3                     # the last column on each side
LAST = 7                     # rows from your hand to pin 1
READY, ROLL, FALL, SHOW, OVER = "ready", "roll", "fall", "show", "over"
SPEEDS = (0.24, 0.19, 0.15, 0.12, 0.09, 0.07, 0.055)     # seconds for a row
PIN_TIME = 0.14              # they are counted one by one
LOOK = 1.2                   # the count stays so long

# Pin: its column, and its row from the front.
PINS = {1: (0, 0), 2: (-1, 1), 3: (1, 1), 4: (-2, 2), 5: (0, 2), 6: (2, 2),
        7: (-3, 3), 8: (-1, 3), 9: (1, 3), 10: (3, 3)}
RACK = frozenset(PINS)
# How likely a falling pin knocks down the one behind it: when the ball
# curves into the pocket, when it goes there straight, and otherwise.
POCKET, STRAIGHT, ELSEWHERE = 0.9, 0.7, 0.55


@dataclass(frozen=True)
class Rules:
    players: int = 1
    speed: int = 1


class Original(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__()
        self.rules, self.dice = rules, random.Random(seed)
        self.sheets = [Sheet() for _ in range(rules.players)]
        self.turn, self.state = 0, READY
        self.standing = RACK
        self.start = self.column = self.row = self.tilt = self.push = 0
        self.last_way = 0            # the way of the last curve
        self.wait = 0.0
        self.falling: list[int] = []
        self.count = 0               # pins of this ball
        self.foul = self.in_gutter = False

    @property
    def sheet(self) -> Sheet:
        return self.sheets[self.turn]

    # ---- what the player does --------------------------------------------
    def move(self, way: int) -> None:
        """The side buttons. Do not touch them while the ball rolls!"""
        if self.state == ROLL and not self.foul:
            self.foul = True
            self.tell("foul")
        elif self.state == READY:
            column = max(-EDGE, min(EDGE, self.start + way))
            self.tell("edge" if column == self.start else "placed", column)
            self.start = self.column = column

    def roll(self) -> None:
        """Let go of the side buttons."""
        if self.state != READY:
            return
        self.state, self.row, self.column = ROLL, 0, self.start
        self.last_way = self.push = 0
        self.foul = self.in_gutter = False
        self.count, self.wait = 0, self.row_time
        self.tell("rolls", self.row_time * LAST)

    def lean(self, way: int) -> None:
        """Tilt the game to a side, or hold it level again with 0."""
        self.tilt = way
        if way and self.state == ROLL:
            self.push = way          # a short tilt also counts

    @property
    def row_time(self) -> float:
        return SPEEDS[self.rules.speed - 1]

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        if self.state in (READY, OVER):
            return
        self.wait -= TICK
        if not ran_out(self.wait):
            return
        if self.state == ROLL:
            self.wait += self.row_time
            self.go_down()
        elif self.state == FALL:
            self.wait += PIN_TIME
            if self.falling:
                pin = self.falling.pop(0)
                self.standing -= {pin}
                self.count += 1
                self.tell("pin", pin)
            else:
                self.add_up()
        else:
            self.next_ball()

    def go_down(self) -> None:
        self.row += 1
        way, self.push = self.push or self.tilt, 0
        if way and not self.in_gutter and self.row < LAST:
            self.last_way = way
            self.column += way
            if abs(self.column) > EDGE:
                self.in_gutter = True
                self.tell("gutter", way)
        if self.row < LAST:
            if not self.in_gutter:
                self.tell("ball", self.column, self.row)
            return
        self.state, self.wait = FALL, 0.0
        self.falling = [] if self.foul or self.in_gutter else self.knock()

    def knock(self) -> list[int]:
        """The pins that this ball knocks down, from front to back."""
        here = self.column
        in_pocket = abs(here) == 1 and 1 in self.standing
        luck = ELSEWHERE if not in_pocket else (
            POCKET if self.last_way == -here else STRAIGHT)
        down: dict[int, set] = {}            # a pin, and the ways it flies
        for pin, (x, back) in PINS.items():
            if pin not in self.standing:
                continue
            ways = set()
            if abs(x - here) <= 1:           # the ball itself
                ways |= {x - here} if x != here else {
                    (here > 0) - (here < 0)}
            for other, flies in down.items():
                ox, oback = PINS[other]
                if oback == back - 1 and x - ox in flies and (
                        self.dice.random() < luck):
                    ways.add(x - ox)
            if ways:
                down[pin] = ways
        return list(down)

    # ---- the score -------------------------------------------------------
    def add_up(self) -> None:
        sheet = self.sheet
        sheet.add(self.count)
        frame = sheet.frames[-1]
        strike = self.count == 10 and len(self.standing) == 0 and (
            len(frame) == 1 or self.fresh)
        self.state, self.wait = SHOW, LOOK
        self.tell("counted", self.count, strike,
                  not strike and not self.standing)

    @property
    def fresh(self) -> bool:
        """Did this ball have all ten pins in front of it?"""
        return self.count == 10

    def next_ball(self) -> None:
        sheet = self.sheet
        if sheet.frame_over():
            self.standing = RACK
            if self.turn == len(self.sheets) - 1 and sheet.over:
                self.state = OVER
                self.tell("game over")
                return
            self.turn = (self.turn + 1) % len(self.sheets)
        elif sheet.fresh_rack() or not self.standing:
            self.standing = RACK
        self.state, self.column, self.row = READY, self.start, 0
        self.tell("next")

    # ---- the display -----------------------------------------------------
    @property
    def frame(self) -> int:
        """The frame to bowl now. The bonus balls are frames 11 and 12."""
        frames = self.sheet.frames
        if len(frames) == self.sheet.count and frames[-1] and (
                not self.sheet.frame_over()):
            balls = frames[-1]
            if len(balls) == 1:
                return 11 if balls == [10] else 10
            return 12 if balls == [10, 10] else 11
        if self.state in (READY, ROLL, FALL) and self.sheet.frame_over():
            return len(frames) + 1
        return len(frames)

    @property
    def first_ball(self) -> bool:
        return self.sheet.frame_over() or not self.sheet.frames[-1]

    @property
    def mark(self) -> str:
        """What the frame before this one was."""
        frames = self.sheet.frames
        done = frames if self.sheet.frame_over() else frames[:-1]
        if not done or sum(done[-1][:2]) < 10:
            return "no mark"
        if done[-1][0] != 10:
            return "spare"
        return "double" if len(done) > 1 and done[-2][0] == 10 else "strike"

    def total(self, player: int) -> int:
        """Marks wait for the next balls, so they are not in it yet."""
        found = [t for t in self.sheets[player].totals() if t is not None]
        return found[-1] if found else 0
