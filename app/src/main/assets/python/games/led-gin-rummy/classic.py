"""Gin rummy as Entex's Jackpot plays it, 1980. No sound, picture or keys.

Your cards are in places 10 to 1, from the left. Place 0 is the upcard, or
the card you drew. RESEARCH.md says what the manual tells.
"""
import random

from cards import Card, new_deck
from melds import best, defend, is_meld, lay_off, points
from players import Turns

IDLE, CLOSED, TURN, KNOCK, DEALER, ANSWER, DONE = (
    "idle", "closed", "turn", "knock", "dealer", "answer", "done")
MOST_TURNS, GOAL, BONUS, GAME_BONUS = 15, 100, 25, 100


class Side:
    """One of the two scores."""

    def __init__(self) -> None:
        self.hands = self.points = 0


def pick_discard(hand: set[Card], keep: Card | None = None) -> Card:
    """What leaves the least deadwood. Of equal ones, the highest card."""
    return min((c for c in hand if c != keep), key=lambda c: (
        best(hand - {c})[0], -points([c]), c))


class JackpotGin(Turns):
    def __init__(self, seed: int = 0, pace: float = 0.8) -> None:
        super().__init__(pace)
        self.dice = random.Random(seed)
        self.state = IDLE
        self.places: dict[int, Card] = {}
        self.his: set[Card] = set()
        self.you, self.dealer = Side(), Side()
        self.game_over = False
        self.clean()

    def clean(self) -> None:
        self.turn = 0
        self.picked: list[int] = []
        self.melds: list[frozenset[Card]] = []
        self.gone: dict[int, Card] = {}  # your cards that lie on the table
        self.drawn = False
        self.his_melds: tuple = ()
        self.laid: set[Card] = set()
        self.his_left = 0

    # ---- the keys --------------------------------------------------------
    def deal(self) -> None:
        if self.state not in (IDLE, DONE):
            self.tell("not now")
            return
        if self.game_over:
            self.you, self.dealer = Side(), Side()
            self.game_over = False
        self.clean()
        self.deck = new_deck(self.dice)
        self.places = {n: self.deck.pop() for n in range(10, -1, -1)}
        self.his = {self.deck.pop() for _ in range(10)}
        self.state = CLOSED
        self.tell("dealt")

    def display(self) -> None:
        if self.state == CLOSED:
            self.state = TURN
            self.turn += 1
            self.drawn, self.picked = False, []
            self.tell("opened")
        else:
            self.tell("not now")

    def digit(self, digit: int) -> None:
        """0 is place 10 if there is a card that is not picked yet."""
        if self.state not in (TURN, KNOCK, ANSWER):
            self.tell("not now")
            return
        place = 10 if (digit == 0 and 10 in self.places
                       and 10 not in self.picked) else digit
        if place not in self.places or place in self.picked:
            self.tell("empty", place)
            return
        self.picked.append(place)
        self.tell("picked", place)

    def clear(self) -> None:
        self.picked = []
        self.tell("cleared")

    def draw(self) -> None:
        if self.state != TURN or self.drawn:
            self.tell("not now")
            return
        self.places[0], self.drawn = self.deck.pop(), True
        self.tell("drew", self.places[0])

    def change(self) -> None:
        """Two places change cards. One, or none, is discarded."""
        picked, self.picked = self.picked, []
        if self.state == ANSWER:
            self.settle_dealer()
        elif self.state not in (TURN, KNOCK):
            self.tell("not now")
        elif self.state == TURN and len(picked) == 2 and 0 not in picked:
            a, b = picked
            self.places[a], self.places[b] = self.places[b], self.places[a]
            self.tell("changed", a, b)
        elif len(picked) > 1:
            self.tell("too many")
        else:
            self.discard(picked[0] if picked else 0)

    def discard(self, place: int) -> None:
        if place not in self.places:
            self.tell("empty", place)
            return
        card = self.places.pop(place)
        if self.state == KNOCK:
            rest = list(self.places.values())
            if points(rest) <= 10:
                self.tell("discarded", card)
                self.settle_you(rest)
                return
            self.places = {**self.gone, **self.places}
            self.gone, self.melds = {}, []
            self.tell("too much", points(rest))
        if place and 0 in self.places:   # the new card takes the free place
            self.places[place] = self.places.pop(0)
        self.tell("discarded", card)
        self.upcard, self.state = card, DEALER
        self.later(1.6)

    def knock(self) -> None:
        if self.state != TURN:
            self.tell("not now")
            return
        self.state, self.picked = KNOCK, []
        self.tell("knocking")

    def meld(self) -> None:
        if self.state not in (KNOCK, ANSWER) or not self.picked:
            self.tell("not now")
            return
        cards = frozenset(self.places[n] for n in self.picked)
        if not is_meld(cards):
            self.picked = []
            self.tell("no meld")
            return
        for place in self.picked:
            self.gone[place] = self.places.pop(place)
        self.picked = []
        self.melds.append(cards)
        self.tell("melded", cards)
        if self.state == KNOCK and not self.places:
            self.settle_you([])          # all eleven fit: gin

    # ---- the dealer ------------------------------------------------------
    def step(self) -> None:
        if self.state != DEALER:
            return
        up = self.upcard
        now = best(self.his)[0]
        with_up = self.his | {up}
        throw = pick_discard(with_up, up)
        takes = up in set().union(*best(with_up - {throw})[1]) and (
            best(with_up - {throw})[0] < now)
        if not takes:
            card = self.deck.pop()
            with_up = self.his | {card}
            throw = pick_discard(with_up)
        self.his = with_up - {throw}
        left, melds, _ = best(self.his)
        if left <= (10 if self.turn < 6 else 6 if self.turn < 11 else 4):
            self.his_melds, self.his_left = melds, left
            self.upcard, self.state, self.picked = throw, ANSWER, []
            self.tell("dealer knocks", takes, throw)
            return
        self.places[0] = self.upcard = throw
        if self.turn == MOST_TURNS:
            self.state = DONE
            self.tell("dealer played", takes, throw)
            self.tell("ended", "", 0, "turns")
            return
        self.state = CLOSED
        self.tell("dealer played", takes, throw)

    # ---- the end of a hand -----------------------------------------------
    def settle_you(self, rest: list[Card]) -> None:
        mine = points(rest)
        if rest:
            his, own, gone, _ = defend(self.his, self.melds)
        else:                            # against gin nothing is laid off
            his, own, _ = best(self.his)
            gone = set()
        self.his_melds, self.laid, self.his_left = own, gone, his
        if not rest:
            self.score(self.you, his + BONUS, "gin")
        elif his > mine:
            self.score(self.you, his - mine, "knock")
        else:
            self.score(self.dealer, mine - his + BONUS, "undercut")

    def settle_dealer(self) -> None:
        rest = set(self.places.values())
        gin = not self.his_left
        self.laid = set() if gin else lay_off(rest, self.his_melds)
        mine = points(rest - self.laid)
        if gin:
            self.score(self.dealer, mine + BONUS, "gin")
        elif mine > self.his_left:
            self.score(self.dealer, mine - self.his_left, "knock")
        else:
            self.score(self.you, self.his_left - mine + BONUS, "undercut")

    def score(self, side: Side, won: int, why: str) -> None:
        self.state = DONE
        side.hands += 1
        side.points += won
        who = "player" if side is self.you else "dealer"
        self.tell("ended", who, won, why)
        if side.points >= GOAL:
            other = self.dealer if side is self.you else self.you
            shutout = not other.points
            side.points += (GAME_BONUS + shutout * GAME_BONUS
                            + BONUS * side.hands)
            other.points += BONUS * other.hands
            self.game_over = True
            self.tell("game over", who, side.points - other.points, shutout)
