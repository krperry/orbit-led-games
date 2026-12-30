"""Blackjack as Entex's Jackpot plays it, 1980. No sound, picture or keys.

RESEARCH.md says what the manual tells. The dealer is the machine.
"""
import random

from cards import ACE, Card, new_deck
from players import Turns

IDLE, DEALT, BET, PLAY, DEALER, DONE = (
    "idle", "dealt", "bet", "play", "dealer", "done")
MOST_BET, MOST_CARDS, RESHUFFLE = 999, 5, 38


def worth(hand: list[Card]) -> tuple[int, bool]:
    """The total, and whether an ace counts 11 in it."""
    total = sum(1 if c.rank == ACE else min(10, c.rank) for c in hand)
    if total <= 11 and any(c.rank == ACE for c in hand):
        return total + 10, True
    return total, False


def total(hand: list[Card]) -> int:
    return worth(hand)[0]


def bonus(hand: list[Card]) -> int:
    """How many times the bet a winning hand brings."""
    ranks = sorted(c.rank for c in hand)
    if total(hand) > 21:
        return 0
    if ranks == [7, 7, 7]:
        return 3
    if ranks == [6, 7, 8] or len(hand) == MOST_CARDS or (
            len(hand) == 2 and total(hand) == 21):
        return 2
    return 1


class Jackpot(Turns):
    def __init__(self, seed: int = 0, pace: float = 0.7) -> None:
        super().__init__(pace)
        self.dice = random.Random(seed)
        self.deck: list[Card] = []
        self.dealt, self.won, self.bet, self.typed = 0, 0, 0, ""
        self.state = IDLE
        self.hands: list[list[Card]] = []
        self.dealer: list[Card] = []
        self.at, self.wins, self.flash = 0, [], ""
        self.shuffle()

    def shuffle(self) -> None:
        self.deck, self.dealt = new_deck(self.dice), 0

    def draw(self) -> Card:
        self.dealt += 1
        return self.deck.pop()

    @property
    def hand(self) -> list[Card]:
        return self.hands[self.at] if self.hands else []

    @property
    def shown(self) -> bool:
        """Is the dealer's first card face up?"""
        return self.state in (DEALER, DONE)

    # ---- the keys --------------------------------------------------------
    def deal(self) -> None:
        if self.state not in (IDLE, DONE):
            self.tell("not now")
            return
        if self.dealt >= RESHUFFLE:
            self.shuffle()
            self.tell("reshuffled")
        self.hands = [[self.draw(), self.draw()]]
        self.dealer = [self.draw(), self.draw()]
        self.at, self.bet, self.typed, self.flash = 0, 0, "", ""
        self.wins = []
        self.state = DEALT
        self.tell("dealt")

    def bet_key(self) -> None:
        if self.state in (DEALT, BET):
            self.state, self.typed = BET, ""
            self.tell("bet")
        else:
            self.tell("not now")

    def digit(self, digit: int) -> None:
        if self.state != BET or len(self.typed) >= 3:
            self.tell("not now")
            return
        self.typed = str(int(self.typed + str(digit)))
        self.tell("typed", int(self.typed))

    def clear(self) -> None:
        if self.state == BET:
            self.typed = ""
            self.tell("cleared")

    def go(self) -> None:
        if self.state != BET or not int(self.typed or 0):
            self.tell("not now")
            return
        self.bet = int(self.typed)
        self.state = PLAY
        self.tell("opened")
        if total(self.hand) == 21 or total(self.dealer) == 21:
            self.settle()

    def hit(self) -> None:
        if self.state != PLAY or len(self.hand) >= MOST_CARDS:
            self.tell("not now")
            return
        self.hand.append(self.draw())
        self.tell("card", self.hand[-1])
        if total(self.hand) >= 21 or len(self.hand) == MOST_CARDS:
            self.next_hand()

    def stand(self) -> None:
        if self.state != PLAY:
            self.tell("not now")
            return
        self.next_hand()

    def may_double(self) -> bool:
        return (self.state == PLAY and len(self.hands) == 1
                and len(self.hand) == 2 and total(self.hand) == 11)

    def double(self) -> None:
        if not self.may_double():
            self.tell("cannot double")
            return
        self.bet *= 2
        self.hand.append(self.draw())
        self.tell("card", self.hand[-1])
        self.next_hand()

    def may_split(self) -> bool:
        return (self.state == PLAY and len(self.hands) == 1
                and len(self.hand) == 2
                and self.hand[0].rank == self.hand[1].rank)

    def split(self) -> None:
        if not self.may_split():
            self.tell("cannot split")
            return
        first, second = self.hand
        self.hands = [[first, self.draw()], [second]]
        self.tell("split")
        if total(self.hand) == 21:
            self.next_hand()

    # ---- after the player ------------------------------------------------
    def next_hand(self) -> None:
        if self.at + 1 < len(self.hands):
            self.at += 1
            self.hand.append(self.draw())
            self.tell("second hand")
            if total(self.hand) == 21:
                self.next_hand()
        elif all(total(hand) > 21 or bonus(hand) > 1
                 for hand in self.hands):
            self.settle()                # the dealer need not draw
        else:
            self.state = DEALER
            self.tell("dealer opens", self.dealer[0])
            self.later()

    def step(self) -> None:
        if self.state != DEALER:
            return
        if total(self.dealer) <= 16 and len(self.dealer) < 5:
            self.dealer.append(self.draw())
            self.tell("dealer draws", self.dealer[-1])
            self.later()
        else:
            self.settle()

    def worth_of(self, hand: list[Card]) -> int:
        """How many bets this hand wins. Below 0 it loses."""
        mine, his = total(hand), total(self.dealer)
        if mine > 21:
            return -1
        special = bonus(hand)
        if special > 1:
            return 0 if len(self.dealer) == 2 == len(hand) and his == 21 \
                else special
        if his > 21 or mine > his:
            return 1
        return 0 if mine == his else -1

    def settle(self) -> None:
        self.state = DONE
        self.wins = [self.worth_of(hand) for hand in self.hands]
        result = sum(self.wins) * self.bet
        self.won = max(-100_000, min(100_000, self.won + result))
        self.flash = ("player" if result > 0 else
                      "dealer" if result < 0 else "")
        self.tell("ended", result)
