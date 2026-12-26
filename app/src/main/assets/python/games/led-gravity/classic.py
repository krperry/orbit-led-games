"""The three original games of Mattel's Gravity, 1980.

No sound, picture or keys here. The field has 3 columns and 9 rows. Row 0 is
at the top. RESEARCH.md says where each number comes from.
"""
import random
from dataclasses import dataclass

from engine import TICK, Engine, ran_out

COLUMNS, ROWS = 3, 9
HIT_LINE, BOTTOM = 6, 8
JUGGLING, COINS, DOCKING = "Juggling", "Coin Drop", "Docking"
MODES = (JUGGLING, COINS, DOCKING)
READY, LIVE, LEVEL, SHOW, OVER = "ready", "live", "level", "show", "over"

# Juggling. A ball slows down on its way up, as in real life: seconds for a
# row, by its distance from the turning point. The first is the hang there.
HANG = 0.5
RISE = (0.10, 0.13, 0.12, 0.07, 0.07, 0.05, 0.05, 0.05)
TOPS = {6: 3, 7: 1, 8: 0}    # caught in this row, a ball goes up to that one
LAST_CHANCE = 0.1            # at the bottom, before it bounces
BOUNCES = (0.15, 0.25, 0.15, 0.2)
SECONDS = 45

# Coin Drop
FALL = 0.067                 # seconds for a row
COIN_WAIT = (0.9, 2.3)       # at the top, before a coin falls
COIN_COUNT = 25

# Docking
LEVELS, LIMIT = 9, 20
TARGET_ROW, FASTER = 0.25, 0.86      # level 1, and each level after it
CRAFT_ROWS = (0.4, 0.3, 0.235, 0.18, 0.14, 0.11, 0.085, 0.065)


@dataclass(frozen=True)
class Rules:
    balls: int = 3
    first_level: int = 1


class Original(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0,
                 picked: str | None = None) -> None:
        """picked: the game that any button starts. Without it each button
        starts a game of its own, as on the handheld."""
        super().__init__()
        self.picked = picked
        self.rules, self.dice = rules, random.Random(seed)
        self.state, self.mode, self.score = READY, None, 0
        self.clock = 0.0
        self.balls: list[dict] = []
        self.coin: dict | None = None
        self.columns, self.row_of_catches = 1, 0
        self.coins_left = COIN_COUNT
        self.level = rules.first_level
        self.target, self.craft, self.speed = 1, 4, 0
        self.target_wait = self.craft_wait = self.show = 0.0
        self.docked = self.fines = 0

    # ---- the three buttons -----------------------------------------------
    def press(self, button: int) -> None:
        if self.state == READY:
            self.choose(self.picked or MODES[button])
        elif self.state == LEVEL:
            self.state = LIVE
            self.tell("go")
        elif self.state == LIVE:
            {JUGGLING: self.toss, COINS: self.catch,
             DOCKING: self.steer}[self.mode](button)

    def choose(self, mode: str) -> None:
        self.mode, self.state = mode, LIVE
        self.tell("chosen", mode)
        if mode == JUGGLING:
            self.clock = SECONDS
            first = (COLUMNS - self.rules.balls + 1) // 2
            self.balls = [
                {"column": first + n, "row": BOTTOM, "way": "rest", "top": 0,
                 "wait": 0.0, "bounce": 0} for n in range(self.rules.balls)]
        elif mode == COINS:
            self.next_coin()
        else:
            self.new_level()

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        if self.state == SHOW:
            self.show -= TICK
            if ran_out(self.show):
                self.new_level()
        elif self.state == LIVE:
            {JUGGLING: self.juggle, COINS: self.drop,
             DOCKING: self.fly}[self.mode]()

    def end(self) -> None:
        self.state = OVER
        self.tell("game over")

    # ---- juggling --------------------------------------------------------
    def toss(self, button: int) -> None:
        for ball in self.balls:
            if ball["column"] != button:
                continue
            if ball["way"] == "rest" or (
                    ball["way"] == "down" and ball["row"] >= HIT_LINE):
                ball["top"] = TOPS[ball["row"]]
                ball["way"], self.score = "up", self.score + 1
                ball["wait"] = self.row_time(ball)
                self.tell("tossed", button)
            elif ball["way"] == "down":
                ball["way"] = "lost"
                self.tell("too early", button)
            else:
                self.tell("no use", button)
            return
        self.tell("no use", button)

    @staticmethod
    def row_time(ball: dict) -> float:
        """How long a ball stays in its row."""
        away = ball["row"] - ball["top"]
        return HANG if away == 0 else RISE[away - 1]

    def juggle(self) -> None:
        self.clock -= TICK
        if ran_out(self.clock):
            self.clock = 0.0
            self.end()
            return
        for ball in self.balls:
            if ball["way"] == "rest":
                continue
            ball["wait"] -= TICK
            if ran_out(ball["wait"]):
                self.move(ball)

    def move(self, ball: dict) -> None:
        way, column = ball["way"], ball["column"]
        if way == "up":
            if ball["row"] == ball["top"]:
                ball["way"], ball["row"] = "down", ball["row"] + 1
                self.tell("falls", column, ball["row"])
            else:
                ball["row"] -= 1
                if ball["row"] == ball["top"]:
                    self.tell("top", column)
            ball["wait"] = self.row_time(ball)
        elif way in ("down", "lost") and ball["row"] < BOTTOM:
            ball["row"] += 1
            if way == "down":
                self.tell("falls", column, ball["row"])
            ball["wait"] = (LAST_CHANCE if ball["row"] == BOTTOM
                            else self.row_time(ball))
        elif way in ("down", "lost"):
            ball["way"], ball["bounce"] = "bounce", 0
            ball["row"], ball["wait"] = BOTTOM - 1, BOUNCES[0]
            self.tell("dropped", column)
        else:                                # two bounces, and then rest
            ball["bounce"] += 1
            ball["row"] = BOTTOM - (ball["bounce"] % 2 == 0)
            if ball["bounce"] == len(BOUNCES):
                ball["way"], ball["row"] = "rest", BOTTOM
                self.tell("rests", column)
            else:
                ball["wait"] = BOUNCES[ball["bounce"]]

    # ---- coin drop -------------------------------------------------------
    def next_coin(self) -> None:
        if self.coins_left == 0:
            self.coin = None
            self.end()
            return
        self.coins_left -= 1
        self.coin = {"column": self.dice.randrange(self.columns), "row": 0,
                     "falling": False, "spoiled": False,
                     "wait": self.dice.uniform(*COIN_WAIT)}
        self.tell("coin", self.coin["column"])

    def drop(self) -> None:
        coin = self.coin
        coin["wait"] -= TICK
        if not ran_out(coin["wait"]):
            return
        coin["wait"] += FALL
        if not coin["falling"]:
            coin["falling"] = True
            self.tell("drops", coin["column"])
        elif coin["row"] < ROWS - 1:
            coin["row"] += 1
        else:
            self.missed()

    def missed(self) -> None:
        self.row_of_catches = 0
        self.columns = max(1, self.columns - 1)
        self.tell("missed", self.columns)
        self.next_coin()

    def catch(self, button: int) -> None:
        """Only the first press for each coin counts."""
        coin = self.coin
        if coin["spoiled"]:
            return
        if not coin["falling"] or button != coin["column"]:
            coin["spoiled"] = True
            self.tell("spoiled", coin["falling"])
            return
        points = (ROWS - coin["row"]) * self.columns
        self.score += points
        self.row_of_catches += 1
        more = self.row_of_catches == 3 and self.columns < COLUMNS
        if self.row_of_catches == 3:
            self.row_of_catches = 0
        self.columns += more
        self.tell("caught", button, points, more)
        self.next_coin()

    # ---- docking ---------------------------------------------------------
    def new_level(self) -> None:
        if self.docked and self.level == LEVELS:
            self.end()
            return
        self.level += self.docked > 0
        self.state, self.clock = LEVEL, LIMIT
        self.target, self.craft, self.speed = 1, 5, 0
        self.target_wait = self.target_row
        self.craft_wait = CRAFT_ROWS[0]
        self.tell("level", self.level)

    @property
    def target_row(self) -> float:
        return TARGET_ROW * FASTER ** (self.level - 1)

    def fly(self) -> None:
        self.clock -= TICK
        if ran_out(self.clock):
            self.clock = 0.0
            self.end()
            return
        before = self.lined_up
        self.target_wait -= TICK
        if ran_out(self.target_wait):
            self.target_wait += self.target_row
            self.target = (self.target + 1) % ROWS
            self.tell("target", self.target)
        if self.speed:
            self.craft_wait -= TICK
            if ran_out(self.craft_wait):
                self.craft_wait += CRAFT_ROWS[self.speed - 1]
                self.craft = (self.craft + 1) % ROWS
                self.tell("craft", self.craft)
        if self.lined_up and not before:
            self.tell("lined up")
        elif before and not self.lined_up:
            self.tell("apart")

    def fine(self) -> int:
        """Docking by luck costs points. These are the manual's rules."""
        if self.level < LEVELS:
            return -100 if LIMIT - self.clock < 1 else 0
        return (-90 if LIMIT - self.clock < 3 else 0) + (
            10 if self.seconds >= 2 else 0)

    @property
    def lined_up(self) -> bool:
        return self.speed > 0 and self.craft == self.target

    def steer(self, button: int) -> None:
        if button == 1:
            if self.lined_up:
                self.docked += 1
                self.fines += self.fine()
                self.score = 100 * self.docked + 5 * self.seconds + (
                    self.fines)
                self.state, self.show = SHOW, 3.0
                self.tell("docked", self.level, self.seconds)
            else:                            # it all stops, as it was
                self.speed, self.state = 0, LEVEL
                self.tell("not docked")
            return
        speed = self.speed + (1 if button == 2 else -1)
        if button == 0 and self.speed <= 1 or speed > len(CRAFT_ROWS):
            self.tell("no use", button)
            return
        if self.speed == 0:
            self.craft_wait = CRAFT_ROWS[0]
        self.speed = speed
        self.craft_wait = min(self.craft_wait, CRAFT_ROWS[speed - 1])
        self.tell("speed", speed)

    # ---- the digits ------------------------------------------------------
    @property
    def seconds(self) -> int:
        """Whole seconds left."""
        return int(self.clock + 1e-6)

    @property
    def digits(self) -> int:
        if self.state in (READY, OVER) or self.mode == COINS:
            return self.score
        if self.state == LEVEL and self.clock == LIMIT:
            return self.level
        return self.seconds
