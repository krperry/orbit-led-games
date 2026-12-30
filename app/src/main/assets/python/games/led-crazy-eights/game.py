"""The rules of Crazy Eights, and the computer's play.

This file knows nothing about sound, pictures or the keyboard.
"""
from dataclasses import dataclass

from cardplay import BETWEEN, CardGame
from cards import ACE, JACK, QUEEN, SUITS, Card, in_order, new_deck
from players import OVER

PLAY, NAME, DRAWN = "play", "name", "drawn"
EIGHT, TWO = 8, 2


@dataclass(frozen=True)
class Rules:
    target: int = 100
    draw_until: bool = False             # draw until a card fits
    actions: bool = False                # twos, jacks and queens do more


def worth(one: Card) -> int:
    """What a card left in the hand costs."""
    if one.rank == EIGHT:
        return 50
    return 1 if one.rank == ACE else min(10, one.rank)


def points(hand: list[Card]) -> int:
    return sum(map(worth, hand))


class Eights(CardGame):
    """States: play, name (a suit after an eight), drawn (play it or pass),
    between and over.
    """

    def __init__(self, names=("You", "Ada"), humans=(0,), seed=0, level=1,
                 pace=0.8, rules=Rules()) -> None:
        super().__init__(names, humans, seed, level, pace)
        self.rules = rules
        self.scores = [0] * len(names)
        self.round = 0
        self.dealer = self.dice.randrange(len(names))
        self.new_round()

    def new_round(self) -> None:
        self.round += 1
        count = len(self.names)
        self.dealer = (self.dealer + 1) % count
        self.deck = new_deck(self.dice)
        self.hands = [in_order(self.deck.pop() for _ in range(
            7 if count == 2 else 5)) for _ in range(count)]
        self.pile = [self.deck.pop()]
        while self.pile[-1].rank == EIGHT:       # an eight cannot start
            self.deck.insert(self.dice.randrange(len(self.deck)),
                             self.pile.pop())
            self.pile.append(self.deck.pop())
        self.suit = self.pile[-1].suit
        self.way, self.passes, self.fresh = 1, 0, None
        self.state = PLAY
        self.tell("dealt", self.round, self.dealer, self.pile[-1])
        self.turn((self.dealer + 1) % count)

    @property
    def top(self) -> Card:
        return self.pile[-1]

    def next_seat(self, steps: int = 1) -> int:
        return (self.actor + self.way * steps) % len(self.names)

    # ---- which cards fit -------------------------------------------------
    def fits(self, one: Card) -> bool:
        return (one.rank == EIGHT or one.suit == self.suit
                or one.rank == self.top.rank != EIGHT)

    def playable(self, seat: int) -> list[Card]:
        if self.state == DRAWN:          # only the card just drawn
            return [self.fresh] if self.fits(self.fresh) else []
        return [c for c in self.hands[seat] if self.fits(c)]

    # ---- moves -----------------------------------------------------------
    def play(self, one: Card | None) -> bool:
        seat = self.actor
        if self.state not in (PLAY, DRAWN) or one not in self.playable(seat):
            self.tell("no fit", one)
            return False
        self.hands[seat].remove(one)
        self.pile.append(one)
        self.suit, self.passes, self.fresh = one.suit, 0, None
        self.tell("played", seat, one, len(self.hands[seat]))
        if not self.hands[seat]:
            self.round_over(seat)
        elif one.rank == EIGHT:
            self.state = NAME
            self.turn(seat)
        else:
            self.go_ahead(one)
        return True

    def name(self, suit: str) -> bool:
        if self.state != NAME or suit not in SUITS:
            return False
        self.suit = suit
        self.tell("named", self.actor, suit)
        self.go_ahead(self.top)
        return True

    def go_ahead(self, one: Card) -> None:
        """The next player's turn. Action cards change it."""
        self.state, self.fresh, steps = PLAY, None, 1
        if self.rules.actions:
            if one.rank == QUEEN:
                self.way = -self.way
                self.tell("turned")
                steps = 2 if len(self.names) == 2 else 1
            elif one.rank == JACK:
                self.tell("skipped", self.next_seat())
                steps = 2
            elif one.rank == TWO:
                seat = self.next_seat()
                got = [c for _ in range(2) if (c := self.take(seat))]
                self.tell("must draw", seat, got)
                steps = 2
        self.turn(self.next_seat(steps))

    def take(self, seat: int) -> Card | None:
        """The top card of the stock. An empty stock is made new."""
        if not self.deck and len(self.pile) > 1:
            top = self.pile.pop()
            self.deck, self.pile = self.pile, [top]
            self.dice.shuffle(self.deck)
            self.tell("reshuffled")
        if not self.deck:
            return None
        one = self.deck.pop()
        self.hands[seat] = in_order([*self.hands[seat], one])
        return one

    def draw(self) -> bool:
        """One card. If it fits it may be played, or else the turn ends."""
        if self.state != PLAY:
            self.tell("no draw")
            return False
        seat = self.actor
        one = self.take(seat)
        if one is None:
            self.do_pass(seat)
            return True
        self.passes = 0
        self.tell("drew", seat, one, self.fits(one))
        if self.fits(one):
            self.state, self.fresh = DRAWN, one
            self.turn(seat)
        elif self.rules.draw_until:
            self.turn(seat)
        else:
            self.turn(self.next_seat())
        return True

    def skip(self) -> bool:
        """Do not play the card that was just drawn."""
        if self.state != DRAWN:
            self.tell("no pass")
            return False
        self.tell("kept", self.actor)
        self.state, self.fresh = PLAY, None
        self.turn(self.next_seat())
        return True

    def do_pass(self, seat: int) -> None:
        """Nothing to draw. If nobody can do anything, the hand is over."""
        self.passes += 1
        self.tell("passed", seat)
        if self.passes >= len(self.names):
            self.round_over(None)
        else:
            self.turn(self.next_seat())

    # ---- the end ---------------------------------------------------------
    def round_over(self, seat: int | None) -> None:
        """The winner gets what the others still hold. If the game is
        blocked, the lowest hand gets the difference to each other one."""
        self.actor = None
        held = [points(hand) for hand in self.hands]
        blocked = seat is None
        if blocked and held.count(min(held)) == 1:
            seat = held.index(min(held))
        won = 0 if seat is None else sum(held) - held[seat] * len(held)
        if seat is not None:
            self.scores[seat] += won
        self.state = BETWEEN
        self.tell("round over", seat, won, held, blocked)
        if seat is not None and self.scores[seat] >= self.rules.target:
            self.state = OVER
            self.tell("game over", seat)

    def go_on(self) -> None:
        if self.state == BETWEEN:
            self.new_round()

    # ---- the computer ----------------------------------------------------
    def choose(self, seat: int) -> None:
        if self.state == NAME:
            self.name(self.best_suit(seat))
            return
        options = self.playable(seat)
        if self.state == DRAWN:
            if options and (options[0].rank != EIGHT
                            or len(self.hands[seat]) < 4 or self.level == 0):
                self.play(options[0])
            else:
                self.skip()
        elif not options:
            self.draw()
        elif self.level == 0:
            self.play(self.dice.choice(options))
        else:
            self.play(max(options, key=lambda c: self.value(seat, c)))

    def best_suit(self, seat: int) -> str:
        hand = [c for c in self.hands[seat] if c.rank != EIGHT]
        if self.level == 0 and self.dice.random() < 0.5:
            return self.dice.choice(SUITS)
        return max(SUITS, key=lambda s: (sum(c.suit == s for c in hand),
                                         -SUITS.index(s)))

    def value(self, seat: int, one: Card) -> float:
        """Keep eights, stay in a long suit, get rid of high cards."""
        rest = [c for c in self.hands[seat] if c != one]
        fewest = min(len(h) for s, h in enumerate(self.hands) if s != seat)
        if one.rank == EIGHT:
            return -5 if fewest > 2 else 1
        found = sum(c.suit == one.suit for c in rest)
        if self.level > 1:
            found += worth(one) * (0.35 if fewest > 2 else 0.7)
            seen = sum(c.suit == one.suit for c in self.pile)
            found += seen * 0.15         # few are left for the others
            if self.rules.actions and one.rank in (TWO, JACK) \
                    and fewest < 3:
                found += 6
        return found
