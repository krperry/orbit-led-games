"""The game Go Draw of an old card game handheld, after its manual.

This file knows nothing about sound, pictures or the keyboard. You play
against the machine with a deck of 52 cards and six buttons. One ask is one
turn, whether it brings cards or not.
"""
import random

from cards import ACE, Card, new_deck
from players import OVER, Turns

READY, ASK, FISHED, ASKED, WAIT = ("ready", "ask", "fished", "asked",
                                   "wait")
YOU, MACHINE = 0, 1


def shown(hand) -> list[Card]:
    """The order on the screen: by rank, ace first, then from the top row."""
    return sorted(hand, key=lambda c: (c.rank % ACE, "SHDC".index(c.suit)))


class GoDraw(Turns):
    def __init__(self, seed=0, pace=0.8) -> None:
        super().__init__(pace)
        self.dice = random.Random(seed)
        self.state = READY
        self.hands: list[list[Card]] = [[], []]
        self.sets: list[list[int]] = [[], []]
        self.deck: list[Card] = []
        self.at: Card | None = None      # the card that flashes
        self.asking = 0                  # the rank the machine wants
        self.message = "GO DRAW"
        self.shows = ""                  # comp or score, after the game
        self.heard: list[int] = []       # ranks you asked for, for its play
        self.never: dict[int, int] = {}  # rank: cards left when it failed

    # ---- the buttons -----------------------------------------------------
    def deal(self) -> None:
        if self.state not in (READY, OVER):
            return self.tell("dead")
        self.deck = new_deck(self.dice)
        self.hands = [[self.deck.pop() for _ in range(10)] for _ in "12"]
        self.sets, self.heard, self.never = [[], []], [], {}
        self.message, self.shows, self.state = "", "", ASK
        self.at = shown(self.hands[YOU])[0]
        self.tell("dealt")
        self.lay_down(YOU)
        if self.state == ASK:
            self.tell("your turn")

    def select(self, step: int = 1) -> None:
        """The next card flashes. After the last comes the first."""
        if self.state != ASK:
            return self.tell("dead")
        hand = shown(self.hands[YOU])
        self.at = hand[(hand.index(self.at) + step) % len(hand)]
        self.tell("selected", self.at)

    def draw(self) -> None:
        if self.state == ASK:
            self.ask()
        elif self.state == ASKED:        # you say: go draw
            if self.has(YOU, self.asking):
                return self.tell("you have it", self.asking)
            self.never[self.asking] = len(self.deck)
            self.tell("machine draws", self.asking)
            self.message = ""
            self.fish(MACHINE)
            self.lay_down(MACHINE)
            if self.state != OVER:
                self.your_turn()
        else:
            self.tell("dead")

    def discard(self) -> None:
        """It gives cards away, and it ends your turn."""
        if self.state == FISHED:
            self.state, self.message = WAIT, ""
            self.tell("turn ends")
            self.later()
        elif self.state == ASKED:
            got = self.has(YOU, self.asking)
            if not got:
                return self.tell("you have none", self.asking)
            self.move(got, YOU, MACHINE)
            self.message = "THANKS"
            self.tell("given", got)
            self.lay_down(MACHINE)
            if self.state != OVER:
                self.your_turn()
        else:
            self.tell("dead")

    def look(self, what: str) -> None:
        """COMP and SCORE work only after a game."""
        if self.state != OVER:
            return self.tell("dead")
        self.shows = what
        self.message = "MY CARDS" if what == "comp" else "SCORE"
        self.tell("shown", what)

    # ---- the rules -------------------------------------------------------
    def has(self, who: int, rank: int) -> list[Card]:
        return [c for c in self.hands[who] if c.rank == rank]

    def move(self, cards: list[Card], old: int, new: int) -> None:
        self.hands[old] = [c for c in self.hands[old] if c not in cards]
        self.hands[new] += cards

    def ask(self) -> None:
        rank = self.at.rank
        self.heard = [r for r in self.heard if r != rank] + [rank]
        got = self.has(MACHINE, rank)
        if got:
            self.move(got, MACHINE, YOU)
            self.tell("got", got)
        else:
            self.message = "GO DRAW"
            self.tell("go draw", rank)
            self.at = self.fish(YOU) or self.at
        self.state = FISHED
        self.lay_down(YOU)

    def fish(self, who: int) -> Card | None:
        if not self.deck:
            return None
        one = self.deck.pop()
        self.hands[who].append(one)
        self.tell("drew", who, one if who == YOU else None)
        return one

    def lay_down(self, who: int) -> None:
        """All four of a kind go away. This may end the game."""
        for rank in sorted({c.rank for c in self.hands[who]}):
            if len(self.has(who, rank)) == 4:
                self.hands[who] = [c for c in self.hands[who]
                                   if c.rank != rank]
                self.sets[who].append(rank)
                self.tell("set", who, rank)
        if self.at not in self.hands[YOU] and self.hands[YOU]:
            hand = shown(self.hands[YOU])
            self.at = next((c for c in hand if c.rank % ACE >
                            self.at.rank % ACE), hand[0])
        if not all(self.hands) or not self.deck:
            empty = all(self.hands)      # the deck ran out first
            self.state, self.wait = OVER, 0.0
            self.message = "NO GIN" if empty else "SCORE"
            self.shows = "" if empty else "score"
            self.tell("game over", empty)

    def your_turn(self) -> None:
        self.state = ASK
        self.tell("your turn")

    # ---- the machine's turn ----------------------------------------------
    def step(self) -> None:
        self.asking = self.choose()
        self.state, self.message = ASKED, "?"
        self.tell("asks", self.asking)

    def choose(self) -> int:
        """It remembers what you asked for, and its own bad asks."""
        mine = {c.rank for c in self.hands[MACHINE]}
        for rank in reversed(self.heard):
            if rank in mine and rank not in self.never:
                self.heard.remove(rank)
                return rank
        fresh = [r for r in mine if r not in self.never
                 or self.never[r] - len(self.deck) > 6] or list(mine)
        most = max(len(self.has(MACHINE, r)) for r in fresh)
        return self.dice.choice(sorted(
            r for r in fresh if len(self.has(MACHINE, r)) == most))
