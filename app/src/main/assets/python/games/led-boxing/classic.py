"""Coleco's Head to Head Electronic Boxing, 1981. No sound or keys here.

The ring has 2 lanes and 9 rows. Row 0 is in your corner and row 8 in the
other one. Lane 0 is on your left. Boxers punch with the right arm and block
with the left. Arms are shown beside the lanes: column 0 is left of lane 0,
column 1 between the lanes, and column 2 right of lane 1. RESEARCH.md says
where each number comes from.
"""
import random
from dataclasses import dataclass

from engine import TICK, Engine, ran_out

ROWS, LANES = 9, 2
READY, SIGNAL, LIVE, COUNT, OVER = "ready", "signal", "live", "count", "over"
FORWARD, BACK, LEFT, RIGHT = "forward", "back", "left", "right"
REACH = 3                    # as near as they can come, and a punch's reach
ARM = 0.07                   # seconds for each light of a punch
PUNCH = (1, 2, 3, 3, 2, 1)   # how far the arm is out
STAGGER = 1.1
SECONDS = 40.0               # in a round
WAIT = 1.4                   # from the signal until they may move
NUMBER = 0.87                # seconds for each number of the count
WALK = 0.2                   # the referee and the boxer, for each row
AMATEUR, PRO = "amateur", "pro"
LEVELS = {AMATEUR: (1, 4), PRO: (5, 8)}
LEAD = 4                     # points ahead in a round that raise the level


@dataclass(frozen=True)
class Rules:
    skill: str = AMATEUR
    boxers: int = 1
    rounds: int = 10


class Boxer:
    """One of the two. The second one stands at the other end, and faces
    the first."""

    def __init__(self, who: int) -> None:
        self.who, self.ahead = who, -1 if who else 1
        self.score = 0.0
        self.go_home()

    def go_home(self) -> None:
        self.row = ROWS - 1 if self.who else 0
        self.lane = self.who             # each in the lane on their left
        self.clear()
        self.combos = self.hits = 0      # taken without landing one

    def clear(self) -> None:
        """No punch, no block and no staggering."""
        self.punch: float | None = None  # how long it has been going on
        self.landed = False              # this punch has done its work
        self.wants_block = self.blocking = False
        self.stagger = 0.0

    @property
    def arm(self) -> int:
        """How many lights the punching arm is long."""
        if self.punch is None:
            return 0
        return PUNCH[min(int(self.punch / ARM + 1e-6), len(PUNCH) - 1)]

    @property
    def going_out(self) -> bool:
        return self.punch is not None and self.punch < 4 * ARM - 1e-6

    @property
    def punch_column(self) -> int:
        return self.lane + (0 if self.who else 1)

    @property
    def block_column(self) -> int:
        return self.lane + (1 if self.who else 0)


class Original(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__()
        self.rules, self.dice = rules, random.Random(seed)
        self.boxers = Boxer(0), Boxer(1)
        self.state, self.round, self.wait = READY, 1, 0.0
        self.clock, self.won = SECONDS, [0, 0]
        self.before = (0.0, 0.0)         # both scores when the round began
        self.level = LEVELS[rules.skill][0]
        self.raised = 0                  # levels gained in this round
        self.think = 0.0                 # until the computer decides again
        self.down: int | None = None
        self.number = self.last_number = 0
        self.winner: int | None = None
        self.knockout = False

    # ---- what is true now ------------------------------------------------
    @property
    def gap(self) -> int:
        return self.boxers[1].row - self.boxers[0].row

    def can_hit(self, who: int) -> bool:
        """Would a punch reach the other's body, if nothing stops it?"""
        me, other = self.boxers[who], self.boxers[1 - who]
        return self.gap == REACH and me.punch_column in (
            other.lane, other.lane + 1)

    def covered(self, who: int) -> bool:
        """Would the block of this one stop a punch of the other?"""
        me, other = self.boxers[who], self.boxers[1 - who]
        return me.blocking and me.block_column == other.punch_column

    def round_score(self, who: int) -> float:
        return self.boxers[who].score - self.before[who]

    # ---- what a player does ----------------------------------------------
    def begin(self) -> None:
        if self.state == READY:
            self.state, self.wait = SIGNAL, WAIT
            self.tell("signal", self.round)

    def move(self, who: int, way: str) -> bool:
        me = self.boxers[who]
        if self.state != LIVE:
            return False
        if me.blocking:                  # nobody can move behind a block
            self.tell("held", who)
            return False
        if way in (FORWARD, BACK):
            row = me.row + me.ahead * (1 if way == FORWARD else -1)
            if way == FORWARD and self.gap <= REACH:
                self.tell("close", who)
                return False
            if not 0 <= row < ROWS:
                self.tell("ropes", who)
                return False
            me.row = row
        else:
            lane = me.lane + me.ahead * (1 if way == RIGHT else -1)
            if not 0 <= lane < LANES:
                self.tell("ropes", who)
                return False
            me.lane = lane
        self.tell("step", who, way)
        return True

    def start_punch(self, who: int) -> bool:
        me = self.boxers[who]
        if self.state != LIVE or me.punch is not None:
            return False
        if me.blocking:                  # never both arms at once
            self.tell("held", who)
            return False
        me.punch, me.landed = 0.0, False
        self.tell("punch", who)
        return True

    def block(self, who: int, up: bool) -> None:
        me = self.boxers[who]
        me.wants_block = up
        if not up:
            if me.blocking:
                me.blocking = False
                self.tell("block down", who)
        elif self.state == LIVE and me.punch is None and not me.blocking:
            me.blocking = True
            self.tell("block", who)

    # ---- what happens ----------------------------------------------------
    def tick(self) -> None:
        if self.state == SIGNAL:
            self.wait -= TICK
            if ran_out(self.wait):
                self.state = LIVE
                self.think = self.pause / 2
                self.tell("go")
        elif self.state == COUNT:
            self.wait -= TICK
            if ran_out(self.wait):
                self.next_number()
        elif self.state == LIVE:
            self.fight()

    def fight(self) -> None:
        self.clock -= TICK
        for me in self.boxers:
            if me.stagger > 0:
                me.stagger -= TICK
                if ran_out(me.stagger):
                    me.stagger, me.hits = 0.0, 0
                    self.tell("steady", me.who)
        if self.rules.boxers == 1:
            self.computer()
        for me in self.boxers:
            if me.punch is not None:
                me.punch += TICK
                if me.punch >= len(PUNCH) * ARM - 1e-6:
                    me.punch = None
                    if me.wants_block:   # the key is still down
                        self.block(me.who, True)
        self.settle()
        if self.state == LIVE and ran_out(self.clock):
            self.end_round()

    def settle(self) -> None:
        a, b = self.boxers
        if (a.going_out and b.going_out and not (a.landed or b.landed)
                and a.punch_column == b.punch_column
                and a.arm + b.arm > self.gap):
            for me in self.boxers:       # the arms meet, and nobody scores
                me.punch = None
                self.push_back(me)
            self.tell("clash")
            return
        for me in self.boxers:
            if (me.going_out and me.arm == REACH and not me.landed
                    and self.can_hit(me.who)):
                self.arrive(me)
                if self.state != LIVE:
                    return

    def push_back(self, boxer: Boxer) -> None:
        boxer.row = min(max(boxer.row - boxer.ahead, 0), ROWS - 1)

    def arrive(self, me: Boxer) -> None:
        other = self.boxers[1 - me.who]
        me.landed = True
        if self.covered(other.who):
            me.score += 0.5
            other.blocking = other.wants_block = False   # press it again
            self.push_back(other)
            self.tell("blocked", me.who)
            if self.rules.boxers == 1 and other.who:
                self.counter()
        else:
            if not other.stagger:
                me.score += 1
            me.combos = me.hits = 0
            other.hits += 1
            other.stagger = STAGGER
            if other.hits == 2:
                other.combos += 1
            self.push_back(other)
            self.tell("hit", me.who)
            enough = (other.hits >= 2 if self.round > 3 else
                      other.hits >= 3 or other.combos >= 2)
            if enough:
                self.knock_down(other)
        self.raise_level()

    # ---- down ------------------------------------------------------------
    def knock_down(self, boxer: Boxer) -> None:
        standing = self.boxers[1 - boxer.who]
        standing.score += 3
        ahead = standing.score - boxer.score
        self.last_number = min(max(3, int(ahead / 2 + 3)), 10)
        corner = 0 if standing.who == 0 else ROWS - 1
        self.wait = NUMBER + WALK * abs(standing.row - corner)
        for each in self.boxers:
            each.clear()
            each.hits = each.combos = 0
        standing.row = corner
        self.state, self.down, self.number = COUNT, boxer.who, 0
        self.tell("down", boxer.who)

    def next_number(self) -> None:
        if self.number == self.last_number:      # up again
            who, self.down = self.down, None
            self.state, self.wait = SIGNAL, WAIT
            self.tell("up", who)
            return
        self.number += 1
        self.wait += NUMBER
        self.tell("number", self.number)
        if self.number == 10:
            self.knockout = True
            self.end(1 - self.down)

    # ---- rounds ----------------------------------------------------------
    def end_round(self) -> None:
        a, b = self.round_score(0), self.round_score(1)
        won = None if a == b else 0 if a > b else 1
        if won is not None:
            self.won[won] += 1
        low, high = LEVELS[self.rules.skill]
        self.level = min(max(self.level + (
            int((a - b) / 2) if a > b else -1 if b > a else 0), low), high)
        self.before = tuple(boxer.score for boxer in self.boxers)
        for boxer in self.boxers:
            boxer.go_home()
        number, self.raised = self.round, 0
        if number < self.rules.rounds:
            self.state, self.clock = READY, SECONDS
            self.round += 1
            self.tell("round over", number, won, a, b)
        else:
            self.clock = 0.0
            self.tell("round over", number, won, a, b)
            x, y = self.won
            self.end(None if x == y else 0 if x > y else 1)

    def end(self, winner: int | None) -> None:
        self.state, self.winner = OVER, winner
        self.tell("over", winner)

    # ---- the computer ----------------------------------------------------
    @property
    def pause(self) -> float:
        """How long the computer keeps to what it has decided."""
        return 1.06 - 0.06 * self.level

    def raise_level(self) -> None:
        """It gets better during a round in which you are far ahead."""
        ahead = self.round_score(0) - self.round_score(1)
        if ahead >= LEAD * (self.raised + 1):
            self.raised += 1
            self.level = min(self.level + 1, LEVELS[self.rules.skill][1])

    def chance(self, part: int, of: int) -> bool:
        return self.dice.randrange(of) < part

    def computer(self) -> None:
        self.think -= TICK
        if not ran_out(self.think):
            return
        self.think = self.pause
        if self.gap > REACH + 1:
            self.close_in()
        elif self.boxers[0].punch is None:
            self.attack()
        else:
            self.defend()

    def close_in(self) -> None:
        if self.chance(1, 8):
            return
        self.block(1, False)
        if self.chance(9, 16):
            self.move(1, FORWARD)
        elif self.chance(1, 4):
            self.move(1, BACK)
        else:
            self.move(1, RIGHT if self.boxers[1].lane else LEFT)

    def attack(self) -> None:
        me, you = self.boxers[1], self.boxers[0]
        if self.chance(3, 8):
            self.block(1, True)
            return
        if self.chance(1, 2):
            if me.lane != you.lane and not me.blocking:
                self.move(1, RIGHT if me.lane else LEFT)
            self.block(1, False)
        else:
            self.block(1, False)
            if not me.lane:
                self.move(1, LEFT)
        self.start_punch(1)
        if self.chance(1, 2) and self.gap > REACH:
            self.move(1, FORWARD)

    def defend(self) -> None:
        if self.chance(5, 8):
            if self.boxers[1].lane:
                self.move(1, RIGHT)
        elif self.chance(3, 4):
            for _ in range(2):
                if self.boxers[1].row < ROWS - 1:
                    self.move(1, BACK)
        self.block(1, True)

    def counter(self) -> None:
        """You have just hit its block."""
        self.think = self.pause
        if self.chance(5, 8):
            self.start_punch(1)
            if self.gap > REACH:
                self.move(1, FORWARD)
