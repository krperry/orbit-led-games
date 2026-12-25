"""Rules of LED Boxing. No sound, picture or keys here.

What all duels share is in duel.py: moving, windups, guards and points. Here
are the ring, the numbers, the opponents, balance and the count.
"""
from dataclasses import dataclass

from duel import (FULL, IDLE, LIVE, OVER, SET, SET_TIME, Action, Duel, Level,
                  Sport, Style)
from duel import Rules as DuelRules
from engine import TICK, ran_out

COUNT = "count"              # someone is down, and nobody can be touched
OUT = 10                     # the count that ends the match
BEAT = 1.0                   # seconds for each number
RISE = (4, 6, 8)             # the numbers with a bell: get up now
WINDOW = 0.8                 # seconds to press the key after the bell
KNOCKDOWNS = 3               # this many end the match
LAST = 5.0                   # balance after both would have fallen
STEADY = 4.0                 # balance that comes back in a second

QUICK = Action("quick", 0.25, 0.10, 0.35, 1, 1, 1, 7, push=9)
POWER = Action("power", 0.45, 0.15, 0.60, 1, 1, 2, 16, push=18)
FEINT = Action("feint", 0.25, 0.0, 0.15, 1, 2, 0, 4, real=False)


@dataclass(frozen=True)
class Rules(DuelRules):
    knockdowns: bool = True


class Game(Duel):
    SPORT = Sport(
        columns=7, rows=7, starts=((1, 3), (5, 3)),
        actions=(QUICK, POWER, FEINT), step=0.26, dash_wait=1.0,
        guard_time=0.8, guard_rest=0.35, guard_drain=18.0, counter=1)
    LEVELS = {
        "easy": Level(2.4, 0.95, 0.50, 0.30, 0.45),
        "standard": Level(2.0, 0.65, 0.33, 0.50, 0.60),
        "challenging": Level(1.7, 0.45, 0.26, 0.70, 0.75)}
    STYLES = (
        Style("Steady Quill", "waits behind a guard, then answers",
              attack=0.7, guard=1.5, roam=0.1, heavy=0.5, feint=0.1),
        Style("Rapid Finch", "is quick and busy, and seldom guards",
              attack=1.4, guard=0.5, roam=0.1, heavy=0.1, feint=0.2),
        Style("Drifter Moss", "circles around you and steps away",
              attack=0.9, guard=0.9, roam=0.5, heavy=0.3, feint=0.2),
        Style("Captain Volt", "does a bit of everything",
              attack=1.15, guard=1.15, roam=0.25, heavy=0.45, feint=0.3))

    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        self.balance = [FULL, FULL]
        self.downs = [0, 0]                  # in the whole match
        self.down: int | None = None         # who is down now
        self.count = 0
        self.bell = 0.0                      # time left to get up
        super().__init__(rules, seed)
        if rules.drill == "count":
            self.fighters[1].place = self.in_reach()

    def tick(self) -> None:
        if self.state == COUNT:
            self.run_count()
            return
        if self.state == LIVE:
            for who in (0, 1):
                if self.fighters[who].phase == IDLE:
                    self.balance[who] = min(
                        FULL, self.balance[who] + STEADY * TICK)
        super().tick()

    def begin(self) -> None:
        if self.rules.drill == "count" and self.state != COUNT:
            self.knock_down(0)
            return
        super().begin()

    def touch(self, who: int, counter: bool) -> int:
        if self.rules.knockdowns and not self.practice:
            self.balance[1 - who] = max(0.0, self.balance[1 - who]
                                        - self.fighters[who].action.push)
        return super().touch(who, counter)

    def add(self, gains: list[int]) -> None:
        """After the points: is someone down? If both are, nobody is."""
        super().add(gains)
        fallen = [who for who in (0, 1) if self.balance[who] <= 0]
        if len(fallen) == 2:
            self.balance = [LAST, LAST]
        elif fallen and self.state == LIVE:
            self.knock_down(fallen[0])

    def knock_down(self, who: int) -> None:
        self.stand_still()
        self.down, self.count, self.bell = who, 0, 0.0
        self.downs[who] += 1
        self.state, self.timer = COUNT, 1.6
        self.tell("down", who)
        if self.downs[who] >= KNOCKDOWNS and not self.practice:
            self.end_match(1 - who, "stopped")

    @property
    def rises_at(self) -> int:
        """The number at which the computer gets up. Later each time."""
        return RISE[min(self.downs[1], len(RISE)) - 1]

    def run_count(self) -> None:
        self.bell = max(0.0, self.bell - TICK)
        self.timer -= TICK
        if not ran_out(self.timer):
            return
        self.timer = BEAT
        self.count += 1
        if self.count >= OUT:
            if self.practice:
                self.get_up(False)
            else:
                self.tell("count", self.count, False)
                self.end_match(1 - self.down, "counted out")
            return
        mine = self.down == 0 and self.count in RISE
        self.bell = WINDOW if mine else 0.0
        self.tell("count", self.count, mine)
        if self.down == 1 and self.count >= self.rises_at:
            self.get_up()

    def press_up(self) -> None:
        """The player tries to get up. A wrong moment costs nothing."""
        if self.state != COUNT or self.down != 0:
            return
        if self.bell > 0:
            self.get_up()
        else:
            self.tell("too soon")

    def get_up(self, well: bool = True) -> None:
        self.balance[self.down] = FULL
        self.tell("up", self.down, well)
        self.down, self.bell = None, 0.0
        for fighter, place in zip(self.fighters, self.sport.starts):
            fighter.place = place
        if self.rules.drill == "count":
            self.next_round()
            return
        self.state, self.timer = SET, SET_TIME
        self.tell("set")

    def next_round(self, new: bool = True) -> None:
        self.balance = [FULL, FULL]
        super().next_round(new)

    def end_match(self, winner: int | None, how: str = "") -> None:
        if self.state != OVER:
            super().end_match(winner, how)
