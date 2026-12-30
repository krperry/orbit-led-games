"""Finding pairs: the rules, and the computer's memory.

This file knows nothing about sound, pictures or the keyboard. A panel is a
place (row, column), both from 0. What it hides is in self.hides, and nobody
may read that before the panel is open.
"""
import random

from players import OVER, Turns

PICK, SHOW = "pick", "show"
KEEPS = (0.3, 0.65, 0.97)                # how much the computer remembers


class Pairs(Turns):
    """names has one name for each player. With no names it is a game alone.

    computer is the seat that the computer plays, or None. close is how many
    seconds two wrong panels stay open, or None: until go_on(). misses and
    seconds are limits, or 0.
    """

    def __init__(self, places, hides, names=("You",), computer=None, seed=0,
                 level=1, pace=0.8, close=None, misses=0, seconds=0,
                 together=False) -> None:
        super().__init__(pace)
        self.dice, self.level = random.Random(seed), level
        self.names, self.computer = tuple(names), computer
        self.places = list(places)
        self.hides = dict(zip(self.places, hides))
        self.close, self.limit = close, misses
        self.left, self.together = float(seconds), together
        self.timed = bool(seconds)
        self.owner: dict[tuple, int] = {}
        self.open: list[tuple] = []
        self.actor, self.turns, self.misses = 0, 0, 0
        self.memory: dict[tuple, object] = {}
        self.state = PICK

    # ---- turns -----------------------------------------------------------
    def begin(self, seat: int) -> None:
        self.tell("begin", seat)
        self.turn(seat)

    def turn(self, seat: int) -> None:
        self.actor, self.state = seat, PICK
        if seat == self.computer:
            self.later()

    @property
    def human_turn(self) -> bool:
        return self.state == PICK and self.actor != self.computer

    def points(self, seat: int) -> int:
        return sum(owner == seat for owner in self.owner.values())

    def pick(self, place: tuple) -> bool:
        """Open a panel."""
        if self.state != PICK or place in self.owner \
                or place not in self.hides:
            self.tell("taken", place)
            return False
        if place in self.open:
            self.tell("same", place)
            return False
        self.open.append(place)
        self.remember(place)
        self.tell("open", self.actor, place, self.hides[place])
        if len(self.open) == 2:
            self.turns += 1
            first, second = self.open
            if self.hides[first] == self.hides[second]:
                self.match()
            else:
                self.miss()
        elif self.actor == self.computer:
            self.later()
        return True

    def match(self) -> None:
        for place in self.open:
            self.owner[place] = self.actor
        pair, self.open = self.open, []
        self.tell("match", self.actor, pair)
        self.after_match(pair)
        if self.state == OVER:
            return
        if len(self.owner) == len(self.places):
            self.finish("all")
        else:
            self.turn(self.actor)        # the same player goes on

    def after_match(self, pair) -> None:
        """More rules for other games."""

    def miss(self) -> None:
        self.misses += 1
        self.state = SHOW
        self.tell("miss", self.actor)
        if self.limit and self.misses >= self.limit:
            self.finish("misses")
        elif self.close is not None:
            self.wait = self.close
        elif self.actor == self.computer:
            self.later(1.5)

    def go_on(self) -> None:
        """Close the two wrong panels. The next player has the turn."""
        if self.state != SHOW:
            return
        self.wait, self.open = 0.0, []
        self.tell("closed")
        self.turn((self.actor + 1) % len(self.names))

    def finish(self, why: str, winner: int | None = None) -> None:
        self.state, self.wait = OVER, 0.0
        if why == "all" and len(self.names) == 2 and not self.together:
            mine, its = self.points(0), self.points(1)
            winner = None if mine == its else int(its > mine)
        self.tell("game over", why, winner)

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        super().tick()
        if self.timed and self.state != OVER and self.turns + len(self.open):
            before = int(self.left)      # it runs from the first panel on
            self.left -= 0.01
            if self.left <= 0:
                self.left = 0.0
                self.finish("time")
            elif int(self.left) != before and int(self.left) in (
                    60, 30, 10, 5, 4, 3, 2, 1):
                self.tell("time left", int(self.left) or 1)

    def step(self) -> None:
        if self.state == SHOW:
            self.go_on()
        elif self.state == PICK and self.actor == self.computer:
            self.pick(self.choose())

    # ---- the computer ----------------------------------------------------
    def remember(self, place: tuple) -> None:
        """Everybody sees an open panel. The computer may forget it."""
        if self.computer is not None \
                and self.dice.random() < KEEPS[self.level]:
            self.memory[place] = self.hides[place]

    def choose(self) -> tuple:
        free = [p for p in self.places if p not in self.owner
                and p not in self.open]
        known = {p: what for p, what in self.memory.items() if p in free}
        new = [p for p in free if p not in known] or free
        if self.open:
            what = self.hides[self.open[0]]      # it is open: all see it
            twins = [p for p in free if known.get(p) == what]
            return max(twins, key=lambda p: (self.worth(p), p)) if twins \
                else self.dice.choice(new)
        pairs = [p for p, what in known.items()
                 if sum(w == what for w in known.values()) > 1]
        if pairs:
            return max(pairs, key=lambda p: (self.worth(p), p))
        return self.dice.choice(new)

    def worth(self, place: tuple) -> float:
        """How good is this panel for the computer?"""
        return 0


def grid(rows: int, columns: int) -> list[tuple]:
    return [(r, c) for r in range(rows) for c in range(columns)]


def deal(dice: random.Random, count: int, kinds: list) -> list:
    """Pairs for this many panels. With too few kinds some come again."""
    pairs = [kinds[i % len(kinds)] for i in range(count // 2)]
    found = pairs * 2
    dice.shuffle(found)
    return found
