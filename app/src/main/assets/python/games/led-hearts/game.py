"""The rules of Hearts, and the computer's play.

This file knows nothing about sound, pictures or the keyboard.
"""
from dataclasses import dataclass

from cardplay import BETWEEN
from cards import JACK, QUEEN, Card, in_order
from players import OVER
from tricks import Sim, Trick, TrickGame, follow

PASS, SEATS = "pass", ("South", "West", "North", "East")
QUEEN_OF_SPADES, JACK_OF_DIAMONDS = Card(QUEEN, "S"), Card(JACK, "D")
OPENING = Card(2, "C")
WAYS = ("left", "right", "across", "hold")
STEPS = {"left": 1, "right": 3, "across": 2}


@dataclass(frozen=True)
class Rules:
    target: int = 100
    jack: bool = False                   # the jack of diamonds takes 10 off
    passing: bool = True


def penalty(one: Card) -> bool:
    return one.suit == "H" or one == QUEEN_OF_SPADES


def worth(one: Card, jack: bool = False) -> int:
    if one == QUEEN_OF_SPADES:
        return 13
    if jack and one == JACK_OF_DIAMONDS:
        return -10
    return int(one.suit == "H")


def allowed(hand: list[Card], trick: Trick, broken: bool, first: bool
            ) -> list[Card]:
    """Which cards may be played now. first: is it the first trick?"""
    if first and not trick:
        return [OPENING] if OPENING in hand else list(hand)
    options = follow(hand, trick)
    if trick:
        if first:                        # no points in the first trick
            options = [c for c in options if not penalty(c)] or options
        return options
    if not broken:
        options = [c for c in options if c.suit != "H"] or options
    return options


def with_moon(points: list[int], hearts: list[int]) -> list[int]:
    """Who takes all 26 points shoots the moon: the others get 26 each.

    hearts are the points without the jack of diamonds.
    """
    if 26 not in hearts:
        return points
    moon = hearts.index(26)
    return [p + (-26 if seat == moon else 26) for seat, p in
            enumerate(points)]


class HeartsSim(Sim):
    points: list[int]
    broken = jack = False

    def copy(self, hands):
        other = super().copy(hands)
        other.points, other.hearts = self.points[:], self.hearts[:]
        return other

    def legal(self):
        return allowed(self.hands[self.due], self.trick, self.broken,
                       len(self.gone) - len(self.trick) == 0)

    def put(self, one):
        self.broken = self.broken or one.suit == "H"
        super().put(one)

    def taken(self, seat, cards):
        self.points[seat] += sum(worth(c, self.jack) for c in cards)
        self.hearts[seat] += sum(worth(c) for c in cards)

    def value(self, seat):
        points = with_moon(self.points, self.hearts)
        return (sum(points) - points[seat]) / 6 - points[seat]

    def policy(self, options):
        hand = self.hands[self.due]
        queen_out = QUEEN_OF_SPADES not in self.gone \
            and QUEEN_OF_SPADES not in hand
        if not self.trick:
            return min(options, key=lambda c: self.danger(c, hand,
                                                          queen_out))
        if options[0].suit != self.trick[0][1].suit:     # throw one away
            return max(options, key=lambda c: (
                c == QUEEN_OF_SPADES, c.suit == "S" and c.rank > QUEEN
                and queen_out, c.suit == "H", c.rank))
        table = [c for _, c in self.trick]
        if QUEEN_OF_SPADES in options and any(
                c.suit == "S" and c.rank > QUEEN for c in table):
            return QUEEN_OF_SPADES
        best = self.duck(options)
        last = len(self.trick) == 3
        if self.beats(best) and last:    # must win: with the highest one
            safe = [c for c in options if c != QUEEN_OF_SPADES] or options
            return max(safe, key=lambda c: c.rank)
        if last and not any(penalty(c) for c in table) \
                and options[0].suit in "CD":
            return max(options, key=lambda c: c.rank)
        if best == QUEEN_OF_SPADES and len(options) > 1 and self.beats(best):
            return min(c for c in options if c != best)
        return best

    def danger(self, one, hand, queen_out) -> float:
        """How likely is it that this card takes points if it is led?"""
        left = [r for r in range(2, 15) if Card(r, one.suit) not in self.gone
                and Card(r, one.suit) not in hand]
        lower = sum(r < one.rank for r in left)
        risk = lower / (len(left) + 1) * 10 + (4 if not left else 0)
        if one.suit == "S":
            if queen_out:
                risk += 12 if one.rank > QUEEN else -3
            elif one == QUEEN_OF_SPADES:
                risk += 20
        return risk + (3 if one.suit == "H" else 0)


def cards_to_pass(hand: list[Card]) -> list[Card]:
    """The three most dangerous cards."""
    count = {s: sum(c.suit == s for c in hand) for s in "SHDC"}

    def risk(one):
        if one.suit == "S":
            if one.rank < QUEEN:
                return -5 + one.rank / 10
            guards = sum(c.suit == "S" and c.rank < QUEEN for c in hand)
            return 40 - 9 * guards + (one == QUEEN_OF_SPADES) * 5
        short = max(0, 4 - count[one.suit]) * 3
        return one.rank + short + 2 * (one.suit == "H")
    return sorted(hand, key=risk, reverse=True)[:3]


class Hearts(TrickGame):
    SIM = HeartsSim
    SAMPLES = (0, 5, 16)

    def __init__(self, rules=Rules(), humans=(0,), seed=0, level=1,
                 pace=0.8, names=SEATS) -> None:
        super().__init__(names, humans, seed, level, pace)
        self.rules = rules
        self.scores = [0] * 4
        self.round = 0
        self.new_round()

    def new_round(self) -> None:
        self.round += 1
        self.points, self.hearts = [0] * 4, [0] * 4
        self.broken = False
        self.trick, self.last, self.history, self.gone = [], [], [], set()
        self.won = [0] * 4
        self.passed: dict[int, list[Card]] = {}
        self.got: dict[int, list[Card]] = {}
        self.deal_all()
        self.way = WAYS[(self.round - 1) % 4] if self.rules.passing \
            else "hold"
        self.tell("dealt", self.round, self.way)
        if self.way == "hold":
            self.open_play()
        else:
            self.state = PASS
            self.turn(0)

    # ---- passing ---------------------------------------------------------
    def target_of(self, seat: int) -> int:
        return (seat + STEPS[self.way]) % 4

    def give(self, three) -> bool:
        """Three cards of the seat that must act. Nobody sees them yet."""
        three, seat = list(three), self.actor
        if self.state != PASS or len(set(three)) != 3 or not set(
                three) <= set(self.hands[seat]):
            self.tell("three cards")
            return False
        self.passed[seat] = three
        self.tell("gave", seat)
        if len(self.passed) < 4:
            self.turn(next(s for s in range(4) if s not in self.passed))
            return True
        for seat, cards in self.passed.items():
            self.hands[seat] = [c for c in self.hands[seat]
                                if c not in cards]
        for seat, cards in self.passed.items():
            to = self.target_of(seat)
            self.got[to] = cards
            self.hands[to] = in_order(self.hands[to] + cards)
        self.tell("passed", dict(self.got))
        self.open_play()
        return True

    # ---- play ------------------------------------------------------------
    def open_play(self) -> None:
        self.start_tricks(next(s for s in range(4)
                               if OPENING in self.hands[s]))

    def legal_cards(self):
        return allowed(self.hands[self.due], self.trick, self.broken,
                       not self.history)

    def card_played(self, seat, one):
        if one.suit == "H" and not self.broken:
            self.broken = True
            self.tell("broken")

    def taken(self, seat, cards):
        got = sum(worth(c, self.rules.jack) for c in cards)
        self.points[seat] += got
        self.hearts[seat] += sum(worth(c) for c in cards)
        if got or any(penalty(c) for c in cards):
            self.tell("points", seat, got, QUEEN_OF_SPADES in cards)

    def play_over(self):
        self.actor = None
        moon = self.hearts.index(26) if 26 in self.hearts else None
        points = with_moon(self.points, self.hearts)
        self.scores = [a + b for a, b in zip(self.scores, points)]
        self.state = BETWEEN
        self.tell("round over", points, moon)
        low = min(self.scores)
        if max(self.scores) >= self.rules.target:
            if self.scores.count(low) == 1:
                self.state = OVER
                self.tell("game over", self.scores.index(low))
            else:
                self.tell("tie")         # one more hand decides

    def go_on(self) -> None:
        if self.state == BETWEEN:
            self.new_round()

    # ---- the computer ----------------------------------------------------
    def view(self, seat):
        sim = super().view(seat)
        sim.points, sim.hearts = self.points[:], self.hearts[:]
        sim.broken, sim.jack = self.broken, self.rules.jack
        return sim

    def choose(self, seat):
        if self.state != PASS:
            super().choose(seat)
        elif self.level == 0:
            self.give(self.dice.sample(self.hands[seat], 3))
        else:
            self.give(cards_to_pass(self.hands[seat]))
