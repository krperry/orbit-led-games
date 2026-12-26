"""The original Mattel game of missiles, 1977 to 1978.

It was sold as Missile Attack and as Space Alert. No sound, picture or keys
here. Three lanes of seven lights: row 0 is far away, and row 6 is at your
ship. RESEARCH.md says where each number comes from.
"""
import random
from dataclasses import dataclass

from engine import TICK, Engine, ran_out

LANES, ROWS = 3, 7
MIDDLE = 1
READY, LIVE, OVER = "ready", "live", "over"
THEY = 0.2                   # seconds for a row
STAND = 0.25                 # they stay a little longer at the far end
YOU = 0.08                   # seconds for a row of your missile
BURST = 0.33                 # a hit is seen and heard this long
REARM, LATE = 0.4, 0.6       # until the next missile, after a hit and a miss
PAUSE = (0.5, 2.0)           # between two attacks
SECOND = (0.2, 0.8)          # and between the two of a double one
DOUBLE = 0.15                # how likely that is

STRAIGHT = 0.6               # how likely one stays in its lane

# The ways they come: the lane in each row. Learn them!
WAYS = ((0, 0, 0, 0, 0, 0, 0), (1, 1, 1, 1, 1, 1, 1), (2, 2, 2, 2, 2, 2, 2),
        (0, 0, 0, 1, 1, 1, 1), (2, 2, 2, 1, 1, 1, 1),
        (1, 1, 0, 0, 0, 1, 1), (1, 1, 2, 2, 2, 1, 1),
        (0, 0, 0, 0, 0, 1, 1), (2, 2, 2, 2, 2, 1, 1),
        (1, 1, 1, 1, 0, 0, 0), (1, 1, 1, 1, 2, 2, 2),
        (0, 0, 1, 1, 2, 2, 2), (2, 2, 1, 1, 0, 0, 0))


@dataclass(frozen=True)
class Rules:
    attackers: int = 20
    doubles: bool = True
    shifting: bool = True


class Original(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__()
        self.rules, self.dice = rules, random.Random(seed)
        self.state, self.score, self.lane = READY, 0, MIDDLE
        self.sent = self.stopped = 0
        self.others: list[dict] = []
        self.coming = [0.5]              # when the next ones start
        self.missile: tuple[int, int] | None = None   # lane and row
        self.missile_wait = self.arming = 0.0
        self.bursts: list[list] = []     # [seconds left, lane, row]
        self.saved = False

    # ---- what the player does --------------------------------------------
    def begin(self) -> None:
        if self.state == READY:
            self.state = LIVE
            self.tell("start")

    def guide(self, way: int) -> None:
        """Move the guidance control. A missile in flight follows it."""
        lane = self.lane + way
        if not 0 <= lane < LANES:
            self.tell("edge")
            return
        self.lane = lane
        self.tell("guided", lane)
        if self.missile:
            self.missile = (lane, self.missile[1])
            self.look()

    def fire(self) -> None:
        if self.state != LIVE:
            return
        if not self.armed:
            self.tell("not armed")
            return
        self.missile, self.missile_wait = (self.lane, ROWS - 1), YOU
        self.tell("fired")
        self.look()

    @property
    def armed(self) -> bool:
        return self.missile is None and self.arming <= 0

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        if self.state != LIVE:
            return
        for burst in self.bursts:
            burst[0] -= TICK
        self.bursts = [burst for burst in self.bursts if burst[0] > 0]
        if self.arming > 0:
            self.arming -= TICK
            if ran_out(self.arming):
                self.arming = 0.0
                self.tell("armed")
        if self.missile:
            self.missile_wait -= TICK
            if ran_out(self.missile_wait):
                self.missile_wait += YOU
                self.climb()
        for one in self.others[:]:
            one["wait"] -= TICK
            if one in self.others and ran_out(one["wait"]):
                one["wait"] += THEY
                self.come(one)
                if self.state == OVER:
                    return
        self.coming = [wait - TICK for wait in self.coming]
        for wait in self.coming[:]:
            if ran_out(wait):
                self.coming.remove(wait)
                self.send()
        if not self.others and not self.coming and not self.bursts:
            if self.sent < self.rules.attackers:
                self.next_attack()
            elif not self.missile:
                self.saved, self.state = True, OVER
                self.tell("game over", True)

    def next_attack(self) -> None:
        first = self.dice.uniform(*PAUSE)
        self.coming = [first]
        if (self.rules.doubles and self.rules.attackers - self.sent > 1
                and self.dice.random() < DOUBLE):
            self.coming.append(first + self.dice.uniform(*SECOND))

    def send(self) -> None:
        straight = (self.dice.random() < STRAIGHT
                    or not self.rules.shifting)
        way = self.dice.choice(WAYS[:3] if straight else WAYS[3:])
        self.sent += 1
        slot = 1 if any(one["slot"] == 0 for one in self.others) else 0
        self.others.append({"way": way, "row": 0, "slot": slot,
                            "wait": STAND})
        self.tell("comes", slot, way[0], 0)
        self.look()

    def come(self, one: dict) -> None:
        one["row"] += 1
        row = one["row"]
        if row < ROWS:
            self.tell("comes", one["slot"], one["way"][row], row)
            self.look()
            return
        self.others.remove(one)
        if one["way"][-1] == MIDDLE:
            self.state = OVER
            self.tell("game over", False)
        else:
            self.tell("went by", one["way"][-1])

    def climb(self) -> None:
        lane, row = self.missile
        if row == 0:
            self.missile, self.arming = None, LATE
            self.tell("missed")
            return
        self.missile = (lane, row - 1)
        self.tell("climbs", lane, row - 1)
        self.look()

    def look(self) -> None:
        """Does the missile meet somebody? One of them moves at a time, so
        they cannot jump over each other.
        """
        if not self.missile:
            return
        lane, row = self.missile
        for one in self.others:
            if one["way"][one["row"]] == lane and one["row"] == row:
                self.others.remove(one)
                self.missile, self.arming = None, REARM
                self.score += ROWS - 1 - row
                self.stopped += 1
                self.bursts.append([BURST, lane, row])
                self.tell("hit", lane, row)
                return
