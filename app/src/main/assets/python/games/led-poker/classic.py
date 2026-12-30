"""Entex's Electronic Poker of 1979. No sound, picture or keys here.

The machine is the dealer. RESEARCH.md says what the manual tells, and what
had to be guessed.
"""
import random

from cards import Card, new_deck
from hands import FULL, PAIR, STRAIGHT, THREE, TWO_PAIR, value, with_suits
from players import Turns

IDLE, DRAW, DRAWING, WAIT, BET, THINK, DONE = (
    "idle", "draw", "dealer draws", "wait", "bet", "dealer thinks", "done")
MOST_BET, LIMIT = 9999, 100_000


def keep_which(hand: list[Card]) -> set[Card]:
    """The cards that a sensible player keeps."""
    kind = value(hand)[0]
    if kind >= STRAIGHT and kind != 7:
        return set(hand)
    ranks = [c.rank for c in hand]
    pairs = {c for c in hand if ranks.count(c.rank) > 1}
    if pairs:
        return pairs
    for suit in "CDHS":                  # four of a suit
        same = {c for c in hand if c.suit == suit}
        if len(same) == 4:
            return same
    order = sorted(hand, key=lambda c: -c.rank)
    for four in (order[:4], order[1:]):  # four in a row, open at both ends
        if four[0].rank - four[3].rank == 3 and four[0].rank < 14:
            return set(four)
    return {c for c in order[:2] if c.rank >= 11}


class Dealer(Turns):
    def __init__(self, seed: int = 0, pace: float = 0.8) -> None:
        super().__init__(pace)
        self.dice = random.Random(seed)
        self.state, self.won = IDLE, 0
        self.you: list[Card] = []
        self.his: list[Card] = []
        self.chosen: set[int] = set()    # places 1 to 5, as on the keys
        self.clean()

    def clean(self) -> None:
        self.round, self.typed, self.last = 0, "", 0
        self.mine = self.theirs = 0      # what each has put in
        self.owed = 0                    # after the dealer has doubled
        self.bluffed = False             # you did not match a doubled bet
        self.winner, self.drawn, self.folded = "", 0, False

    @property
    def open_cards(self) -> int:
        """How many of the dealer's cards show."""
        if self.state == DONE:
            return 0 if self.folded else 5
        return (0, 2, 3, 5)[self.round]

    # ---- the keys --------------------------------------------------------
    def deal(self) -> None:
        if self.state not in (IDLE, DONE):
            self.tell("not now")
            return
        self.clean()
        self.deck = new_deck(self.dice)
        self.you = [self.deck.pop() for _ in range(5)]
        self.his = [self.deck.pop() for _ in range(5)]
        self.chosen, self.state = set(), DRAW
        self.tell("dealt")

    def digit(self, digit: int) -> None:
        if self.state == DRAW and 1 <= digit <= 5:
            self.chosen ^= {digit}
            self.tell("chosen", digit, digit in self.chosen)
        elif self.state == BET and len(self.typed) < (5 if self.owed else 4):
            self.typed = str(int(self.typed + str(digit)))
            self.tell("typed", int(self.typed))
        else:
            self.tell("not now")

    def clear(self) -> None:
        if self.state in (DRAW, BET):
            self.typed, self.chosen = "", set()
            self.tell("cleared")

    def bet_key(self) -> None:
        if self.state not in (WAIT, BET):
            self.tell("not now")
            return
        if not self.mine:
            self.mine = self.theirs = 1  # the ante
        self.state, self.typed = BET, ""
        self.tell("bet", self.owed)

    def go(self) -> None:
        if self.state == DRAW:
            self.draw()
        elif self.state == BET:
            self.bet(int(self.typed or 0) or self.owed or self.last or 1)
        else:
            self.tell("not now")

    def draw(self) -> None:
        """Place 5 is the first card from the left, place 1 the last."""
        places = sorted(self.chosen, reverse=True)
        for place in places:
            self.you[5 - place] = self.deck.pop()
        self.tell("drew", [self.you[5 - place] for place in places])
        self.chosen, self.state = set(), DRAWING
        self.later(1.5)

    def bet(self, amount: int) -> None:
        self.last = amount
        self.mine += amount
        self.bluffed = self.bluffed or amount < self.owed
        self.extra = max(0, amount - self.owed)
        self.owed, self.typed, self.state = 0, "", THINK
        self.tell("you bet", amount)
        self.later()

    def call(self) -> None:
        """End the hand: a call, or a fold if the dealer has doubled."""
        if self.state not in (WAIT, BET):
            self.tell("not now")
        elif not self.round:             # nothing has been bet
            self.mine = self.theirs = 0
            self.finish("")
        elif self.owed or self.bluffed:
            self.finish("dealer")
        else:
            self.compare()

    # ---- the dealer ------------------------------------------------------
    def strength(self) -> float:
        """From 0 to 1. The dealer knows only his own cards."""
        kind, top = value(self.his)[:2]
        return {0: 0.08 + top / 200, PAIR: 0.3 + top / 60,
                TWO_PAIR: 0.68 + top / 200, THREE: 0.82, STRAIGHT: 0.9,
                5: 0.93, FULL: 0.97}.get(kind, 1.0)

    def step(self) -> None:
        if self.state == DRAWING:
            keep = keep_which(self.his)
            self.drawn = 5 - len(keep)
            self.his = [c if c in keep else self.deck.pop() for c in self.his]
            self.state = WAIT
            self.tell("dealer drew", self.drawn)
        elif self.state == THINK:
            self.answer()

    def answer(self) -> None:
        strong, luck = self.strength(), self.dice.random()
        size = min(1.0, self.extra / (self.mine + self.theirs))
        self.theirs += self.extra
        if strong < 0.35 and luck < 0.2 + 0.4 * size:
            self.theirs -= self.extra
            self.folded = True
            self.finish("player")
            return
        doubles = self.round < 2 and self.extra and (
            strong > 0.7 and luck < 0.6 or luck > 0.93)
        if doubles:                      # with little, it is a bluff
            self.theirs += self.extra
            self.owed = self.extra
        self.round += 1
        if self.round == 3:
            self.compare()
            return
        self.state = WAIT
        self.tell("dealer doubles" if doubles else "dealer matches",
                  self.extra)

    def compare(self) -> None:
        better = with_suits(self.you) > with_suits(self.his)
        self.finish("player" if better and not self.bluffed else "dealer")

    def finish(self, winner: str) -> None:
        self.state, self.winner = DONE, winner
        self.owed = 0
        gain = {"player": self.theirs, "dealer": -self.mine}.get(winner, 0)
        self.won += gain
        if abs(self.won) > LIMIT:        # the machine cannot count further
            self.won = 0
        self.tell("ended", winner, gain)
