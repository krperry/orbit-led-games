"""Blackjack at a table with fair tokens. No sound, picture or keys here.

Every table has a set of Rules. Money is counted in half tokens, so that 3 to
2 and half a bet are always exact.
"""
import random
from dataclasses import dataclass, field

from cards import ACE, Card, new_deck
from classic import total, worth
from players import OVER, Turns

BET, PLAY, DEALER, BETWEEN = "bet", "play", "dealer", "between"
STAKES = (2, 5, 10, 20, 50, 100)
START = 200                              # tokens


@dataclass(frozen=True)
class Rules:
    decks: int = 1
    hit_soft_17: bool = False
    double: str = "off"                  # off, 9 to 11, or any two cards
    split: bool = False
    aces_once: bool = True               # split aces get one card each
    surrender: bool = False
    open_dealer: bool = False            # practice: both dealer cards show


@dataclass
class Hand:
    cards: list[Card]
    bet: int                             # in half tokens
    split: bool = False
    done: bool = False
    given_up: bool = False
    result: int = 0                      # won or lost, in half tokens
    words: str = ""


@dataclass
class Tally:
    rounds: int = 0
    won: int = 0
    lost: int = 0
    pushed: int = 0
    naturals: int = 0
    history: list[str] = field(default_factory=list)


class Table(Turns):
    MOST_HANDS = 4

    def __init__(self, rules: Rules = Rules(), seed: int = 0,
                 pace: float = 0.7, start: int = START) -> None:
        super().__init__(pace)
        self.rules, self.dice = rules, random.Random(seed)
        self.tokens = start * 2          # in half tokens
        self.stake, self.most = 10, start * 2
        self.tally = Tally()
        self.hands: list[Hand] = []
        self.dealer: list[Card] = []
        self.at = 0
        self.state = BET
        self.shuffle()

    # ---- the shoe --------------------------------------------------------
    def shuffle(self) -> None:
        self.shoe = new_deck(self.dice, self.rules.decks)
        self.tell("shuffled")

    @property
    def low(self) -> bool:
        """Shuffle before a round when a quarter, or 15 cards, is left."""
        return len(self.shoe) < max(15, self.rules.decks * 13)

    @property
    def hand(self) -> Hand | None:
        return self.hands[self.at] if self.at < len(self.hands) else None

    @property
    def shown(self) -> bool:
        return (self.state in (DEALER, BETWEEN, OVER)
                or self.rules.open_dealer)

    # ---- betting ---------------------------------------------------------
    def change_stake(self, way: int) -> None:
        if self.state != BET:
            return
        can = [s for s in STAKES if s * 2 <= self.tokens] or [STAKES[0]]
        at = can.index(self.stake) if self.stake in can else len(can) - 1
        new = max(0, min(len(can) - 1, at + way))
        self.tell("stake" if new != at else "edge")
        self.stake = can[new]

    def deal(self) -> None:
        if self.state != BET or self.stake * 2 > self.tokens:
            return
        if self.low:
            self.shuffle()
        bet = self.stake * 2
        self.tokens -= bet
        cards = [self.shoe.pop() for _ in range(4)]
        self.hands = [Hand([cards[0], cards[2]], bet)]
        self.dealer = [cards[1], cards[3]]   # the first one is face up
        self.at, self.state = 0, PLAY
        self.tell("dealt")
        if self.natural(self.hands[0]) or total(self.dealer) == 21:
            self.settle()                # the dealer looks at once

    @staticmethod
    def natural(hand: Hand) -> bool:
        return (len(hand.cards) == 2 and not hand.split
                and total(hand.cards) == 21)

    # ---- the player ------------------------------------------------------
    def actions(self) -> list[str]:
        """What may be done now."""
        hand = self.hand
        if self.state != PLAY or not hand:
            return []
        found, rules, two = ["hit", "stand"], self.rules, len(
            hand.cards) == 2
        if (two and self.tokens >= hand.bet and (
                rules.double == "any two cards" or rules.double == "9 to 11"
                and total(hand.cards) in (9, 10, 11))):
            found.append("double")
        if (two and rules.split and self.tokens >= hand.bet
                and len(self.hands) < self.MOST_HANDS
                and hand.cards[0].rank == hand.cards[1].rank):
            found.append("split")
        if rules.surrender and two and len(self.hands) == 1:
            found.append("surrender")
        return found

    def act(self, action: str) -> bool:
        if action not in self.actions():
            self.tell("refused", action)
            return False
        hand = self.hand
        if action == "hit":
            self.give(hand)
        elif action == "stand":
            hand.done = True
            self.tell("stood")
        elif action == "double":
            self.tokens -= hand.bet
            hand.bet *= 2
            self.tell("doubled")
            self.give(hand)
            hand.done = True
        elif action == "surrender":
            hand.given_up = hand.done = True
            self.tell("surrendered")
        else:
            self.tokens -= hand.bet
            aces = hand.cards[0].rank == ACE and self.rules.aces_once
            moved = hand.cards.pop()
            hand.cards.append(self.shoe.pop())
            second = Hand([moved, self.shoe.pop()], hand.bet, True, aces)
            hand.split, hand.done = True, aces
            self.hands.insert(self.at + 1, second)
            self.tell("split")
        self.go_along()
        return True

    def give(self, hand: Hand) -> None:
        hand.cards.append(self.shoe.pop())
        self.tell("card", hand.cards[-1])
        if total(hand.cards) >= 21:
            hand.done = True

    def go_along(self) -> None:
        """To the next hand that still wants cards, or to the dealer."""
        before = self.at
        while self.at < len(self.hands) and (
                self.hand.done or total(self.hand.cards) >= 21):
            self.at += 1
        if self.at < len(self.hands):
            if self.at != before:
                self.tell("next hand")
            return
        if all(total(h.cards) > 21 or h.given_up for h in self.hands):
            self.settle()
            return
        self.state = DEALER
        self.tell("dealer opens", self.dealer[1])
        self.later()

    # ---- the dealer ------------------------------------------------------
    def dealer_hits(self) -> bool:
        points, soft = worth(self.dealer)
        return points < 17 or (points == 17 and soft
                               and self.rules.hit_soft_17)

    def step(self) -> None:
        if self.state != DEALER:
            return
        if self.dealer_hits():
            self.dealer.append(self.shoe.pop())
            self.tell("dealer draws", self.dealer[-1])
            self.later()
        else:
            self.settle()

    def judge(self, hand: Hand) -> tuple[int, str]:
        """Half tokens won or lost, and why."""
        mine, his = total(hand.cards), total(self.dealer)
        natural = self.natural(hand)
        house = len(self.dealer) == 2 and his == 21
        if hand.given_up:
            return -hand.bet // 2, "surrendered"
        if mine > 21:
            return -hand.bet, "bust"
        if natural and house:
            return 0, "both have blackjack"
        if natural:
            return hand.bet * 3 // 2, "blackjack"
        if house:
            return -hand.bet, "the dealer has blackjack"
        if his > 21:
            return hand.bet, "the dealer is bust"
        way = (mine > his) - (mine < his)
        return way * hand.bet, f"{mine} against {his}"

    def settle(self) -> None:
        change, tally = 0, self.tally
        for hand in self.hands:
            hand.result, hand.words = self.judge(hand)
            hand.done = True
            self.tokens += hand.bet + hand.result
            change += hand.result
            tally.won += hand.result > 0
            tally.lost += hand.result < 0
            tally.pushed += hand.result == 0
            tally.naturals += self.natural(hand)
        tally.rounds += 1
        self.most = max(self.most, self.tokens)
        broke = self.tokens < STAKES[0] * 2
        self.state = OVER if broke else BETWEEN
        self.tell("ended", change)

    def go_on(self) -> None:
        if self.state == BETWEEN:
            self.hands, self.dealer, self.at = [], [], 0
            self.state = BET
            if self.stake * 2 > self.tokens:
                self.stake = max(s for s in STAKES if s * 2 <= self.tokens)
            self.tell("bet")


class Counting(Turns):
    """Practice: what is this hand worth?"""
    ROUNDS = 10

    def __init__(self, seed: int = 0) -> None:
        super().__init__()
        self.dice, self.right, self.round = random.Random(seed), 0, 0
        self.typed = ""
        self.new()

    def new(self) -> None:
        deck = new_deck(self.dice)
        self.hand = [deck.pop(), deck.pop()]
        while total(self.hand) < 12 or (total(self.hand) < 17
                                        and self.dice.random() < 0.5):
            self.hand.append(deck.pop())
        self.typed, self.round = "", self.round + 1

    def digit(self, digit: int) -> None:
        self.typed = (self.typed + str(digit))[-2:]
        self.tell("typed")

    def enter(self) -> None:
        if not self.typed or self.state == OVER:
            return
        good = int(self.typed) == total(self.hand)
        self.right += good
        old = self.hand
        if self.round == self.ROUNDS:
            self.state = OVER
        else:
            self.new()
        self.tell("answer", good, total(old), worth(old)[1])
