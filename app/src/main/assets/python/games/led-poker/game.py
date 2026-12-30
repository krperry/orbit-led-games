"""Poker with betting between two to four players. No sound or keys here.

Five-card draw, seven-card stud and Texas hold'em with fixed limits. The same
betting serves all three. Suits never decide who wins.
"""
import random
from collections import Counter

from cardplay import BETWEEN, CardGame
from cards import Card, new_deck
from classic import keep_which
from hands import SUIT_RANK, value
from players import OVER

DRAW, STUD, HOLDEM = "draw", "stud", "holdem"
BETTING, DRAWING = "betting", "drawing"
START, ANTE, SMALL, BIG, RAISES = 100, 1, 2, 4, 3
STREETS = {
    DRAW: ("the first betting round", "the second betting round"),
    STUD: ("third street", "fourth street", "fifth street", "sixth street",
           "seventh street"),
    HOLDEM: ("before the flop", "the flop", "the turn", "the river")}


class Poker(CardGame):
    def __init__(self, kind=DRAW, names=("You", "Ada"), seed=0, level=1,
                 pace=0.8, start=START) -> None:
        super().__init__(list(names), (0,), seed, level, pace)
        self.kind, count = kind, len(names)
        self.stacks = [start] * count
        self.button = self.dice.randrange(count)
        self.hand_number = 0
        self.dealt()

    # ---- a new hand ------------------------------------------------------
    def dealt(self) -> None:
        count = len(self.names)
        self.hand_number += 1
        self.out = {s for s in range(count) if not self.stacks[s]}
        self.button = self.after(self.button)
        self.deck = new_deck(self.dice)
        self.hands = [[] for _ in range(count)]
        self.up: list[list[Card]] = [[] for _ in range(count)]
        self.board: list[Card] = []
        self.folded, self.shown = set(self.out), set()
        self.paid = [0] * count          # in this hand
        self.street_paid = [0] * count   # in this betting round
        self.street, self.drew = 0, {}
        self.price = self.raised = 0
        self.need: list[int] = []
        self.results: list[tuple] = []
        self.state = BETTING
        order = self.order(self.after(self.button))
        if self.kind == HOLDEM:
            self.give(order, 2)
            two = len(order) == 2
            small = self.button if two else order[0]
            big = self.after(small)
            self.pay(small, 1)
            self.pay(big, 2)
            self.price = SMALL
            self.tell("new hand", self.hand_number, small, big)
            self.start_round(self.after(big))
        else:
            for seat in order:
                self.pay(seat, ANTE)
            self.street_paid = [0] * count
            self.tell("new hand", self.hand_number, None, None)
            if self.kind == DRAW:
                self.give(order, 5)
                self.start_round(order[0])
            else:
                self.give(order, 2)
                for seat in order:
                    self.up[seat].append(self.deck.pop())
                    self.tell("up card", seat, self.up[seat][-1])
                low = min(order, key=lambda s: (
                    self.up[s][0].rank,
                    SUIT_RANK.index(self.up[s][0].suit)))
                self.pay(low, 1)         # the bring-in
                self.price = 1
                self.tell("bring in", low)
                self.start_round(self.after(low))

    def give(self, seats, many: int) -> None:
        for _ in range(many):
            for seat in seats:
                self.hands[seat].append(self.deck.pop())

    def after(self, seat: int) -> int:
        """The next seat that is still in the game."""
        for step in range(1, len(self.names) + 1):
            other = (seat + step) % len(self.names)
            if self.stacks[other] or other not in self.out:
                return other
        return seat

    def order(self, first: int) -> list[int]:
        """Everyone who has not folded, starting with first."""
        count = len(self.names)
        return [s for n in range(count)
                if (s := (first + n) % count) not in self.folded]

    def cards(self, seat: int) -> list[Card]:
        """All cards that a player can use."""
        return self.hands[seat] + self.up[seat] + self.board

    # ---- betting ---------------------------------------------------------
    def pay(self, seat: int, amount: int) -> int:
        amount = min(amount, self.stacks[seat])
        self.stacks[seat] -= amount
        self.paid[seat] += amount
        self.street_paid[seat] += amount
        return amount

    @property
    def pot(self) -> int:
        return sum(self.paid)

    @property
    def size(self) -> int:
        """What one bet or raise is in this round."""
        big = {DRAW: 1, STUD: 2, HOLDEM: 2}[self.kind]
        return BIG if self.street >= big else SMALL

    def owed(self, seat: int) -> int:
        return min(self.price - self.street_paid[seat], self.stacks[seat])

    def raise_to(self) -> int:
        """The new price after a bet or a raise."""
        if self.kind == STUD and not self.street and self.price < SMALL:
            return SMALL                 # completing the bring-in
        return self.price + self.size

    def options(self, seat: int) -> list[str]:
        owed = self.price - self.street_paid[seat]
        found = ["fold", "call"] if owed else ["check"]
        more = self.raise_to() - self.street_paid[seat]
        rivals = [s for s in self.order(0) if s != seat and self.stacks[s]]
        if self.raised <= RAISES and self.stacks[seat] >= more and (
                rivals or not owed):
            found.append("raise" if self.price else "bet")
        return found

    def start_round(self, first: int) -> None:
        self.need = [s for s in self.order(first) if self.stacks[s]]
        self.raised = 1 if self.price >= SMALL else 0
        if len(self.need) == 1 and not (
                self.price - self.street_paid[self.need[0]]):
            self.need = []               # nobody is left to bet against
        self.next()

    def next(self) -> None:
        if len(self.order(0)) == 1:
            self.finish()
        elif self.need:
            self.turn(self.need[0])
        else:
            self.end_round()

    def act(self, action: str) -> bool:
        seat = self.actor
        if self.state != BETTING or action not in self.options(seat):
            self.tell("refused", action)
            return False
        self.need.pop(0)
        if action == "fold":
            self.folded.add(seat)
            self.tell("acted", seat, action, 0)
        elif action == "check":
            self.tell("acted", seat, action, 0)
        elif action == "call":
            paid = self.pay(seat, self.price - self.street_paid[seat])
            self.tell("acted", seat, action, paid)
        else:
            self.price = self.raise_to()
            self.raised += 1
            self.pay(seat, self.price - self.street_paid[seat])
            self.tell("acted", seat, action, self.price)
            self.need = [s for s in self.order(self.after(seat))
                         if s != seat and self.stacks[s]]
        if not self.stacks[seat] and action != "fold":
            self.tell("all in", seat)
        self.next()
        return True

    # ---- between the betting rounds --------------------------------------
    def end_round(self) -> None:
        self.street_paid = [0] * len(self.names)
        self.price = self.raised = 0
        if self.street + 1 == len(STREETS[self.kind]):
            self.finish()
            return
        self.street += 1
        first = self.after(self.button)
        order = self.order(first)
        if self.kind == DRAW:
            self.state, self.need = DRAWING, order
            self.tell("draw now")
            self.turn(order[0])
            return
        if self.kind == HOLDEM:
            new = [self.deck.pop() for _ in range(
                3 if self.street == 1 else 1)]
            self.board += new
            self.tell("board", self.street, new)
            self.start_round(order[0])
            return
        self.tell("street", self.street)
        for seat in order:
            if self.street == 4:
                self.hands[seat].append(self.deck.pop())
            else:
                self.up[seat].append(self.deck.pop())
                self.tell("up card", seat, self.up[seat][-1])
        if self.street == 4:
            self.tell("last card")
        self.start_round(max(order, key=lambda s: (
            value(self.up[s]), -order.index(s))))

    def draw(self, throw: set[Card]) -> None:
        """The actor changes these cards for new ones."""
        seat = self.actor
        if self.state != DRAWING or not throw <= set(self.hands[seat]):
            self.tell("refused", "draw")
            return
        new = [self.deck.pop() for _ in throw]
        self.hands[seat] = [c for c in self.hands[seat]
                            if c not in throw] + new
        self.drew[seat] = len(new)
        self.tell("drew", seat, new)
        self.need.pop(0)
        if self.need:
            self.turn(self.need[0])
        else:
            self.state = BETTING
            self.start_round(self.order(self.after(self.button))[0])

    # ---- the end of a hand -----------------------------------------------
    def pots(self) -> list[tuple[int, list[int]]]:
        """The main pot and the side pots: how much, and who can win it."""
        found: list[tuple[int, list[int]]] = []
        levels = sorted({self.paid[s] for s in self.order(0)})
        below = 0
        for level in levels:
            amount = sum(max(0, min(p, level) - below) for p in self.paid)
            seats = [s for s in self.order(0) if self.paid[s] >= level]
            if found and found[-1][1] == seats:
                found[-1] = (found[-1][0] + amount, seats)
            elif amount:
                found.append((amount, seats))
            below = level
        spare = sum(max(0, p - below) for p in self.paid)
        if spare:                        # paid by players who folded
            found[-1] = (found[-1][0] + spare, found[-1][1])
        return found

    def finish(self) -> None:
        self.actor = None
        left = self.order(self.after(self.button))
        if len(left) > 1:
            self.shown = set(left)
            self.tell("showdown", left)
        for amount, seats in self.pots():
            best = max(value(self.cards(s)) for s in seats) if len(
                seats) > 1 else None
            winners = [s for s in left if s in seats and (
                best is None or value(self.cards(s)) == best)]
            share, odd = divmod(amount, len(winners))
            for n, seat in enumerate(winners):
                self.stacks[seat] += share + (n < odd)
            back = len(seats) == 1 and len(left) > 1
            self.results.append((amount, winners, best, back))
            self.tell("pot", amount, winners, best, back)
        alive = [s for s, stack in enumerate(self.stacks) if stack]
        self.state = OVER if len(alive) == 1 or 0 not in alive else BETWEEN
        self.tell("hand over")

    def go_on(self) -> None:
        if self.state == BETWEEN:
            self.dealt()

    # ---- the computer's players ------------------------------------------
    def chance(self, seat: int) -> float:
        """How often this hand would win, tried out with cards that this
        player has not seen. It never looks at another hand or the deck."""
        mine, up = self.hands[seat], self.up
        rivals = [s for s in self.order(0) if s != seat]
        known = {*mine, *self.board, *(c for cards in up for c in cards)}
        unseen = [c for c in new_deck(self.dice) if c not in known]
        size = {DRAW: 5, STUD: 7, HOLDEM: 2}[self.kind]
        wins = 0.0
        tries = (20, 60, 120)[self.level]
        for _ in range(tries):
            deck = self.dice.sample(unseen, min(len(unseen), 36))
            board = self.board + [deck.pop() for _ in range(
                5 - len(self.board) if self.kind == HOLDEM else 0)]
            total = mine + up[seat]
            total = total + [deck.pop() for _ in range(
                size - len(total))] + board
            best = value(total)
            share = 1.0
            for other in rivals:
                cards = up[other] + [deck.pop() for _ in range(
                    size - len(up[other]))]
                if self.kind == DRAW and self.drew.get(other, 3) < 3:
                    # Who changes few cards has something already.
                    more = cards + [deck.pop() for _ in range(3)]
                    cards = more if len(deck) > 5 else cards
                theirs = value(cards + board)
                if theirs > best:
                    share = 0.0
                    break
                if theirs == best:
                    share /= 2
            wins += share
        return wins / tries

    def choose(self, seat: int) -> None:
        if self.state == DRAWING:
            hand = self.hands[seat]
            self.draw(set(hand) - keep_which(hand))
            return
        options, owed = self.options(seat), self.owed(seat)
        chance = self.chance(seat)
        rivals = len(self.order(0)) - 1
        chance += self.dice.uniform(-1, 1) * (0.18, 0.08, 0.04)[self.level]
        bluff = self.dice.random() < (0.02, 0.05, 0.08)[self.level]
        price = owed / (self.pot + owed) if owed else 0.0
        strong = 0.5 if rivals == 1 else 0.38
        up = next((o for o in ("bet", "raise") if o in options), "")
        if up and (chance > strong + 0.1 + 0.08 * self.raised or bluff):
            self.act(up)
        elif not owed:
            self.act("check")
        elif chance > price * (0.8, 1.0, 1.05)[self.level]:
            self.act("call")
        else:
            self.act("fold")


class Drill:
    """Practice with the ranking of hands."""
    ROUNDS = 10

    @staticmethod
    def hands(dice: random.Random, close: bool) -> tuple[list, list]:
        """Two hands from one deck. close: of the same kind, if possible."""
        for _ in range(400):
            deck = new_deck(dice)
            one, two = deck[:5], deck[5:10]
            if dice.random() < 0.6:      # deal more pairs and better
                one = sorted(deck[10:17], key=lambda c: (
                    -Counter(x.rank for x in deck[10:17])[c.rank], -c.rank)
                    )[:5]
            if not close or value(one)[0] == value(two)[0]:
                break
        return one, two
