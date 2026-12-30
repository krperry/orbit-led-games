"""The rules of War.

This file knows nothing about sound, pictures or the keyboard. Nobody
chooses anything in War: the cards decide. So the same deal always ends the
same way, at any speed.
"""
import random
from collections import deque
from dataclasses import dataclass, field

from cards import Card, new_deck
from players import OVER, Turns

READY, WARRING = "ready", "war"


@dataclass
class Pile:
    """What a player has put on the table in this battle."""
    up: list[Card] = field(default_factory=list)
    down: list[Card] = field(default_factory=list)


class War(Turns):
    """In a war each player lays cards face down and one face up. A player
    with too few cards lays all of them, and the last one counts. A player
    with none left at all is out of the battle.

    Captured cards go under the winner's cards in a fixed order: by player,
    winner first, and then as they were laid.
    """

    def __init__(self, names=("You", "Ada"), seed=0, pace=0.8, down=1,
                 lowest=2, limit=0) -> None:
        super().__init__(pace)
        self.names, self.down, self.limit = names, down, limit
        deck = new_deck(random.Random(seed), 1, lowest)
        self.size = len(deck)
        self.hands = [deque(deck[i::len(names)]) for i in range(len(names))]
        self.table = [Pile() for _ in names]
        self.fighting: list[int] = []    # who is still in this battle
        self.battles = self.wars = self.longest = 0
        self.depth = 0                   # wars in this battle
        self.seen = {self.key()}
        self.state = READY
        self.auto = False
        self.tell("dealt", len(self.hands[0]))

    def key(self) -> tuple:
        return tuple(tuple(hand) for hand in self.hands)

    # ---- steps -----------------------------------------------------------
    def next(self) -> bool:
        """One step: a battle, or one round of a war."""
        if self.state == READY:
            self.battles += 1
            self.depth = 0
            self.table = [Pile() for _ in self.names]
            self.fighting = [s for s, h in enumerate(self.hands) if h]
            for seat in self.fighting:
                self.table[seat].up.append(self.hands[seat].popleft())
            self.tell("battle", self.battles)
        elif self.state == WARRING:
            self.war()
        else:
            return False
        self.compare()
        return True

    def war(self) -> None:
        """Cards face down, then one face up."""
        for seat in list(self.fighting):
            hand, pile = self.hands[seat], self.table[seat]
            if not hand:                 # nothing to fight with
                self.fighting.remove(seat)
                self.tell("no cards", seat)
                continue
            for _ in range(min(self.down, len(hand) - 1)):
                pile.down.append(hand.popleft())
            pile.up.append(hand.popleft())
        self.tell("laid", self.depth)

    def compare(self) -> None:
        if len(self.fighting) > 1:
            cards = {s: self.table[s].up[-1] for s in self.fighting}
            best = max(c.rank for c in cards.values())
            self.tell("shown", cards)
            self.fighting = [s for s, c in cards.items() if c.rank == best]
        if len(self.fighting) > 1 and any(self.hands[s]
                                          for s in self.fighting):
            self.depth += 1
            self.wars += 1
            self.longest = max(self.longest, self.depth)
            self.state = WARRING
            self.tell("war", list(self.fighting), self.depth)
            return
        self.capture(self.fighting[0] if len(self.fighting) == 1 else None)

    def capture(self, winner: int | None) -> None:
        """All cards on the table change their owner."""
        self.state = READY
        count = sum(len(p.up) + len(p.down) for p in self.table)
        if winner is None:               # nobody can lay another card
            for seat, pile in enumerate(self.table):
                self.hands[seat].extend(pile.up + pile.down)
            self.tell("taken back")
            if not any(set(h) - {*p.up, *p.down}
                       for h, p in zip(self.hands, self.table)) \
                    or self.key() in self.seen:
                self.finish(None, "nobody can go on")
            return
        for step in range(len(self.names)):
            pile = self.table[(winner + step) % len(self.names)]
            self.hands[winner].extend(pile.up + pile.down)
        self.tell("captured", winner, count, self.depth)
        for seat, pile in enumerate(self.table):
            if (pile.up or pile.down) and not self.hands[seat]:
                self.tell("out", seat)
        left = [s for s, h in enumerate(self.hands) if h]
        if len(left) == 1:
            self.finish(winner, "")
        elif self.limit and self.battles >= self.limit:
            most = max(map(len, self.hands))
            best = [s for s, h in enumerate(self.hands) if len(h) == most]
            self.finish(best[0] if len(best) == 1 else None, "limit")
        elif self.key() in self.seen:
            self.finish(None, "the same cards came back")
        else:
            self.seen.add(self.key())

    def finish(self, winner: int | None, why: str) -> None:
        self.state, self.auto = OVER, False
        self.tell("game over", winner, why)

    # ---- by itself -------------------------------------------------------
    def set_auto(self, on: bool) -> None:
        self.auto = on and self.state != OVER
        self.wait = 0.0
        if self.auto:
            self.later(0.5)

    def step(self) -> None:
        if self.auto and self.next() and self.auto:
            self.later(2 if self.state == WARRING else 1)

    def all_cards(self) -> list[Card]:
        """Every card, for the tests."""
        found = [c for hand in self.hands for c in hand]
        if self.state == WARRING:
            found += [c for p in self.table for c in p.up + p.down]
        return found


# ---- a game with choices ---------------------------------------------------
CHOOSE = "choose"


class Wits(Turns):
    """An old idea: each player has the same thirteen cards. A prize is
    turned up, and both bid one card for it in secret. The higher card wins
    the prize. After equal cards the prize stays for the next battle.
    """

    def __init__(self, seed=0, level=1, pace=0.8) -> None:
        super().__init__(pace)
        self.dice, self.level = random.Random(seed), level
        self.hands = [list(range(1, 14)), list(range(1, 14))]
        self.prizes = list(range(1, 14))
        self.dice.shuffle(self.prizes)
        self.points, self.round = [0, 0], 0
        self.stake: list[int] = []       # the prizes to win now
        self.last: tuple | None = None
        self.state = CHOOSE
        self.turn_up()

    def turn_up(self) -> None:
        self.round += 1
        self.stake.append(self.prizes.pop())
        self.tell("prize", list(self.stake))

    def bid(self, mine: int) -> bool:
        if self.state != CHOOSE or mine not in self.hands[0]:
            return False
        its = self.choose()              # it does not know mine
        self.hands[0].remove(mine)
        self.hands[1].remove(its)
        self.last = mine, its, list(self.stake)
        winner = None if mine == its else int(its > mine)
        self.tell("bids", mine, its, winner, sum(self.stake))
        if winner is not None:
            self.points[winner] += sum(self.stake)
            self.stake = []
        if self.prizes:
            self.turn_up()
        else:
            self.state = OVER
            self.tell("game over", *self.points)
        return True

    def choose(self) -> int:
        hand, stake = self.hands[1], sum(self.stake)
        if self.level == 0:
            return self.dice.choice(hand)
        if self.level == 1:
            return near(hand, stake + self.dice.choice((-1, 0, 1, 2)))
        return max(hand, key=lambda one: sum(
            self.guess(one, seed) for seed in range(40)))

    def guess(self, one: int, seed: int) -> float:
        """Play to the end with simple bids, after this one."""
        dice = random.Random(seed * 99 + self.round)
        mine = [c for c in self.hands[1] if c != one]
        its = list(self.hands[0])
        prizes = list(self.prizes)
        dice.shuffle(prizes)             # their order is not known
        stake, total = sum(self.stake), 0
        while True:
            other = near(its, stake + dice.choice((-1, 0, 1, 2)))
            its.remove(other)
            if one != other:
                total += stake if one > other else -stake
                stake = 0
            if not prizes:
                return total
            stake += prizes.pop()
            one = near(mine, stake + dice.choice((0, 1)))
            mine.remove(one)


def near(hand: list[int], value: int) -> int:
    return min(hand, key=lambda one: (abs(one - value), one))
