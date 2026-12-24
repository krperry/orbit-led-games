"""Rules of LED Bowling. No sound, picture or keys here.

A turn has four parts: choose where to stand, stop the moving aim, hold and
let go for the power, and, if hooks are on, bend the ball as it starts to
roll. Then pins.py works out what falls.

Places across the lane go from -3.5, the left edge, to 3.5. Aims are numbers
from -6 to 6, each AIM_WIDTH apart. Aim 0 points at pin 1.
"""
import random
from dataclasses import dataclass, field

import pins
from engine import TICK, Engine, ran_out
from pins import HALF_LANE, PINS, RACK

STAND = "stand"              # choose where to stand; no hurry
AIM = "aim"                  # the aim moves, or you move it
READY = "ready"              # aimed; no hurry
POWER = "power"              # holding the ball
ROLL = "roll"
FALL = "fall"                # the pins fall
SHOW = "show"                # a pause, then the next ball
OVER = "over"

STANDS, AIMS, AIM_WIDTH = 3, 6, 0.6
LEVELS, RIGHT_POWER = 10, 7
METER_STEP = 0.16            # each light of the power meter
ROLL_SECONDS = 1.9           # at the right power
ROLL_BEATS = 12              # lights along the lane
HOOK_UNTIL = 0.5             # the part of the way in which A and D work
HOOKS, HOOK = 3, 0.35        # most presses, and how far each one bends
SLOWER = 2.2                 # pins fall this much slower than they would
PAUSE = 1.1
WAVER = 0.09                 # a tiny uncertainty in every ball ...
WAVER_MORE = 0.07            # ... and for each light away from right power

FRAMES = 10


@dataclass(frozen=True)
class Rules:
    players: int = 1
    sweep: float = 0.25      # seconds at each aim; 0: the arrows aim
    hook: bool = False
    bumpers: bool = False    # no gutter balls
    frames: int = FRAMES
    leaves: tuple = ()       # practice: sets of pins to knock down


SWEEPS = {"slow": 0.4, "regular": 0.25, "fast": 0.16}


class Sheet:
    """One player's score sheet, by the usual ten-pin rules."""

    def __init__(self, frames: int = FRAMES) -> None:
        self.count = frames
        self.frames: list[list[int]] = [[]]

    def add(self, fallen: int) -> None:
        if self.frame_over() and not self.over:
            self.frames.append([])
        self.frames[-1].append(fallen)

    def frame_over(self) -> bool:
        """Has the latest frame had all its balls?"""
        frame = self.frames[-1]
        if len(self.frames) < self.count:
            return len(frame) == 2 or frame[:1] == [10]
        bonus = frame[:1] == [10] or sum(frame[:2]) == 10
        return len(frame) == (3 if bonus else 2)

    @property
    def over(self) -> bool:
        return len(self.frames) == self.count and self.frame_over()

    def fresh_rack(self) -> bool:
        """In the last frame, is a new rack due after this ball?"""
        frame = self.frames[-1]
        if len(self.frames) < self.count:
            return False
        if frame[-1:] == [10] and (len(frame) != 2 or frame[0] == 10):
            return True
        return len(frame) == 2 and frame[0] != 10 and sum(frame) == 10

    def totals(self) -> list[int | None]:
        """The running score after each frame; None if balls are missing."""
        balls = [ball for frame in self.frames for ball in frame]
        out: list[int | None] = []
        start = total = 0
        for number, frame in enumerate(self.frames):
            last = number == self.count - 1
            need = 3 if frame[:1] == [10] or sum(frame[:2]) == 10 else 2
            part = balls[start:start + need]
            if len(part) < need or (len(frame) < 2 and frame[:1] != [10]):
                out.append(None)
            else:
                total += sum(part)
                out.append(total)
            start += len(frame)
            if last:
                break
        return out

    @property
    def score(self) -> int:
        """What is certain so far, plus the pins of unfinished frames."""
        done = [t for t in self.totals() if t is not None]
        rest = self.frames[len(done):]
        return (done[-1] if done else 0) + sum(map(sum, rest))

    def marks(self, number: int) -> str:
        """A frame as it is written: X, /, - and digits."""
        text, left = "", None            # left: pins up for a second ball
        for ball in self.frames[number]:
            if left is None and ball == 10:
                text += "X"
            elif ball == left:
                text, left = text + "/", None
            else:
                text += str(ball) if ball else "-"
                left = 10 - ball if left is None else None
        return text


@dataclass
class Roll:
    start: float             # where it leaves the hand
    target: float            # where it would cross the row of pin 1
    speed: float
    seconds: float
    power: int
    done: float = 0.0
    hook: int = 0
    beats: int = 0
    gutter: int = 0          # -1 left, 1 right

    def place(self, part: float, bumpers: bool = False) -> float:
        """Where across the lane the ball is, for a part of the way."""
        bend = max(0.0, (part - HOOK_UNTIL) / (1 - HOOK_UNTIL)) ** 2
        x = (self.start + (self.target - self.start) * part
             + self.hook * HOOK * bend)
        edge = HALF_LANE - 0.3
        if bumpers and abs(x) > edge:    # it bounces back from the side
            x = (2 * edge - abs(x)) * (1 if x > 0 else -1)
        return x


@dataclass
class Count:
    balls: int = 0
    strikes: int = 0
    spares: int = 0
    gutters: int = 0


@dataclass
class Player:
    sheet: Sheet
    stand: int = 0
    count: Count = field(default_factory=Count)


class Game(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__()
        self.rules, self.dice = rules, random.Random(seed)
        self.players = [Player(Sheet(rules.frames))
                        for _ in range(rules.players)]
        self.turn = 0
        self.state = STAND
        self.aim = self.aim_way = 0
        self.past = [0]                      # the last aims, newest last
        self.aim_wait = self.meter = self.timer = 0.0
        self.roll: Roll | None = None
        self.falls: list[tuple[float, int]] = []
        self.fallen: list[int] = []          # by the ball just rolled
        self.first_ball = True
        self.standing = RACK
        self.leave = 0                       # practice: which set
        self.tried = self.cleared = 0
        if rules.leaves:
            self.standing = frozenset(rules.leaves[0])

    @property
    def player(self) -> Player:
        return self.players[self.turn]

    @property
    def practice(self) -> bool:
        return bool(self.rules.leaves)

    @property
    def frame(self) -> int:
        """The frame being played, from 1."""
        sheet = self.player.sheet
        return min(sheet.count, len(sheet.frames) + (
            sheet.frame_over() and not sheet.over))

    # ---- the player's part -----------------------------------------------
    def move(self, way: int) -> None:
        """Left or right: the place to stand, or the aim."""
        if self.state == STAND:
            stand = self.player.stand + way
            if abs(stand) > STANDS:
                self.tell("edge")
                return
            self.player.stand = stand
            self.tell("stand", stand)
        elif self.state == AIM and not self.rules.sweep:
            if abs(self.aim + way) > AIMS:
                self.tell("edge")
                return
            self.aim += way
            self.tell("aim", self.aim)

    def confirm(self, delay: float = 0.0) -> None:
        """Go on: from the place to the aim, and from the aim to the power.

        delay makes up for slow headphones while the aim moves.
        """
        if self.state == STAND:
            self.state = AIM
            self.aim, self.aim_way = (-AIMS, 1) if self.rules.sweep else (
                0, 1)
            self.aim_wait = self.rules.sweep
            self.past = [self.aim]
            self.tell("aim", self.aim)
        elif self.state == AIM:
            if self.rules.sweep:
                late = delay - (self.rules.sweep - self.aim_wait)
                while late > 1e-9 and len(self.past) > 1:
                    self.past.pop()      # what was heard, not what is now
                    late -= self.rules.sweep
                self.aim = self.past[-1]
            self.state = READY
            self.tell("aimed", self.aim)

    def back(self) -> None:
        """Change your mind, as long as the ball is in your hand."""
        if self.state in (AIM, READY):
            self.state = STAND
            self.tell("stand", self.player.stand)

    def press(self) -> None:
        if self.state == READY:
            self.state, self.meter = POWER, METER_STEP
            self.tell("meter", 1)

    @property
    def power(self) -> int:
        return min(LEVELS, int(self.meter / METER_STEP + 1e-6))

    def release(self, delay: float = 0.0) -> None:
        if self.state == POWER:
            heard = max(METER_STEP, self.meter - delay)
            self.throw(min(LEVELS, int(heard / METER_STEP + 1e-6)))

    def throw(self, power: int) -> None:
        """The ball leaves the hand. All chance is used up here."""
        off = abs(power - RIGHT_POWER)
        waver = self.dice.gauss(0, 1) * (WAVER + WAVER_MORE * off)
        speed = 6 + 1.4 * power
        self.roll = Roll(self.player.stand, self.aim * AIM_WIDTH + waver,
                         speed, ROLL_SECONDS * (6 + 1.4 * RIGHT_POWER)
                         / speed, power)
        self.player.count.balls += 1
        self.state = ROLL
        self.tell("throw", power)

    def bend(self, way: int) -> None:
        """Hook the ball, early in its roll."""
        roll = self.roll
        if self.state != ROLL or not self.rules.hook or roll is None:
            return
        if roll.done / roll.seconds > HOOK_UNTIL \
                or abs(roll.hook + way) > HOOKS:
            self.tell("no hook")
            return
        roll.hook += way
        self.tell("hook", roll.hook, way)

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        if self.state == AIM and self.rules.sweep:
            self.aim_wait -= TICK
            if ran_out(self.aim_wait):
                self.aim_wait = self.rules.sweep
                if abs(self.aim + self.aim_way) > AIMS:
                    self.aim_way = -self.aim_way
                self.aim += self.aim_way
                self.past = [*self.past[-9:], self.aim]
                self.tell("aim", self.aim)
        elif self.state == POWER:
            before = self.power
            self.meter += TICK
            if self.power > before:
                self.tell("meter", self.power)
            if self.meter >= METER_STEP * (LEVELS + 1) - 1e-6:
                self.throw(LEVELS)
        elif self.state == ROLL:
            self.move_ball()
        elif self.state == FALL:
            self.timer += TICK
            while self.falls and self.falls[0][0] * SLOWER <= self.timer:
                pin = self.falls.pop(0)[1]
                self.fallen.append(pin)
                self.standing -= {pin}
                self.tell("pin", pin)
            if not self.falls and self.timer >= 0.5:
                self.count_pins()
        elif self.state == SHOW:
            self.timer -= TICK
            if ran_out(self.timer):
                self.next_ball()

    def move_ball(self) -> None:
        roll = self.roll
        roll.done += TICK
        part = min(1.0, roll.done / roll.seconds)
        x = roll.place(part, self.rules.bumpers)
        if not roll.gutter and abs(x) > HALF_LANE:
            roll.gutter = 1 if x > 0 else -1
            self.tell("gutter", roll.gutter)
        beats = int(part * ROLL_BEATS + 1e-6)
        if beats > roll.beats and beats < ROLL_BEATS:
            roll.beats = beats
            if not roll.gutter:
                self.tell("roll", beats, round(x, 2))
        if part < 1:
            return
        self.fallen, self.timer = [], 0.0
        self.falls = []
        if not roll.gutter:
            slant = (x - roll.place(0.95, self.rules.bumpers)) / 1.5
            self.falls = pins.knock(self.standing, x, slant, roll.speed)
        self.state = FALL

    # ---- after the ball --------------------------------------------------
    def count_pins(self) -> None:
        down, count = len(self.fallen), self.player.count
        self.state, self.timer = SHOW, PAUSE
        gutter = bool(self.roll and self.roll.gutter)
        count.gutters += gutter
        if self.practice:
            self.tried += 1
            self.cleared += not self.standing
            self.tell("tried", down, not self.standing, gutter)
            return
        strike = self.first_ball and not self.standing
        spare = not self.first_ball and not self.standing
        count.strikes += strike
        count.spares += spare
        self.player.sheet.add(down)
        self.tell("ball", down, strike, spare, gutter)

    def next_ball(self) -> None:
        """Set the pins, and see whose turn it is."""
        self.roll = None
        self.state = STAND
        if self.practice:
            leaves = self.rules.leaves
            if not self.standing or len(leaves) == 1:
                self.leave = (self.leave + 1) % len(leaves)
            self.standing = frozenset(leaves[self.leave])
            self.tell("next")
            return
        sheet = self.player.sheet
        if not sheet.frame_over():
            self.first_ball = False
            if sheet.fresh_rack():
                self.standing, self.first_ball = RACK, True
            self.tell("next")
            return
        self.standing, self.first_ball = RACK, True
        self.turn = (self.turn + 1) % len(self.players)
        if self.player.sheet.over:           # the last player just finished
            self.turn = 0
            self.state = OVER
            self.tell("game over")
            return
        self.tell("next")


def pin_aim(pin: int) -> int:
    """The aim that points nearest to a pin."""
    return round(PINS[pin][0] / AIM_WIDTH)
