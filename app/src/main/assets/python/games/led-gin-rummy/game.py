"""Full gin rummy and basic rummy. No sound, picture or keys here."""
from dataclasses import dataclass

from cardplay import BETWEEN, CardGame
from cards import Card, new_deck
from melds import (all_melds, best, deadwood, defend, is_meld, low, melds_text,
                   points)
from players import OVER

OFFER, DRAW, DISCARD = "offer", "draw", "discard"
GIN_BONUS, UNDERCUT, GAME_BONUS, BOX = 25, 25, 100, 25


@dataclass(frozen=True)
class Rules:
    limit: int = 10                      # the most deadwood for a knock
    oklahoma: bool = False               # the first upcard is the limit
    target: int = 100


class Gin(CardGame):
    def __init__(self, rules=Rules(), names=("You", "Ada"), humans=(0,),
                 seed=0, level=1, pace=0.8) -> None:
        super().__init__(list(names), humans, seed, level, pace)
        self.rules = rules
        self.scores, self.boxes = [0, 0], [0, 0]
        self.dealer = self.dice.randrange(2)
        self.round = 0
        self.deal()

    def deal(self) -> None:
        self.round += 1
        self.dealer = 1 - self.dealer
        self.deck = new_deck(self.dice)
        self.hands = [[self.deck.pop() for _ in range(10)] for _ in range(2)]
        self.pile = [self.deck.pop()]
        self.limit = self.rules.limit
        if self.rules.oklahoma:
            card = points([self.pile[0]])
            self.limit = 0 if card == 1 else card
        self.taken: list[set[Card]] = [set(), set()]     # everyone saw them
        self.offered, self.took, self.must_stock = 0, None, False
        self.open: dict[int, tuple] = {}                 # after the hand
        self.state = OFFER
        self.tell("dealt", self.round, self.dealer)
        self.turn(1 - self.dealer)

    @property
    def up(self) -> Card | None:
        return self.pile[-1] if self.pile else None

    # ---- moves of whoever has the turn -----------------------------------
    def take(self) -> bool:
        if self.state not in (OFFER, DRAW) or not self.pile or (
                self.must_stock):
            self.tell("refused", "take")
            return False
        seat = self.actor
        self.took = self.pile.pop()
        self.hands[seat].append(self.took)
        self.taken[seat].add(self.took)
        self.state = DISCARD
        self.tell("took", seat, self.took)
        self.turn(seat)
        return True

    def skip(self) -> bool:
        """Say no to the first upcard."""
        if self.state != OFFER:
            self.tell("refused", "pass")
            return False
        seat = self.actor
        self.offered += 1
        self.tell("passed", seat)
        if self.offered == 2:
            self.state = DRAW
            self.must_stock = True
        self.turn(1 - seat)
        return True

    def draw(self) -> bool:
        if self.state != DRAW:
            self.tell("refused", "draw")
            return False
        seat = self.actor
        card = self.deck.pop()
        self.hands[seat].append(card)
        self.took, self.state, self.must_stock = None, DISCARD, False
        self.tell("drew", seat, card)
        self.turn(seat)
        return True

    def may_knock(self, seat: int, card: Card) -> bool:
        return (self.state == DISCARD and card != self.took and deadwood(
            c for c in self.hands[seat] if c != card) <= self.limit)

    def discard(self, card: Card, knock: bool = False) -> bool:
        seat = self.actor
        if self.state != DISCARD or card not in self.hands[seat]:
            self.tell("refused", "discard")
            return False
        if card == self.took:
            self.tell("same card")
            return False
        if knock and not self.may_knock(seat, card):
            self.tell("too much", deadwood(
                c for c in self.hands[seat] if c != card))
            return False
        self.hands[seat].remove(card)
        self.taken[seat].discard(card)
        self.pile.append(card)
        self.took = None
        if knock:
            self.knock(seat, card)
            return True
        self.tell("discarded", seat, card)
        if len(self.deck) <= 2:
            self.finish(None, 0, "stock")
            return True
        self.state = DRAW
        self.turn(1 - seat)
        return True

    # ---- the end of a hand -----------------------------------------------
    def knock(self, seat: int, card: Card) -> None:
        other = 1 - seat
        mine, melds, rest = best(self.hands[seat])
        if mine:
            his, own, gone, left = defend(self.hands[other], melds)
        else:                            # nothing may be laid off on gin
            his, own, left = best(self.hands[other])
            gone = set()
        self.open = {seat: (mine, melds, set(), rest),
                     other: (his, own, gone, left)}
        self.tell("knocked", seat, card, mine)
        if not mine:
            self.finish(seat, his + GIN_BONUS, "gin")
        elif his <= mine:
            self.finish(other, mine - his + UNDERCUT, "undercut")
        else:
            self.finish(seat, his - mine, "knock")

    def finish(self, winner: int | None, won: int, why: str) -> None:
        self.actor = None
        if winner is None:
            self.open = {s: (*best(self.hands[s])[:2], set(),
                             best(self.hands[s])[2]) for s in (0, 1)}
        else:
            self.scores[winner] += won
            self.boxes[winner] += 1
        self.state = BETWEEN
        self.tell("hand over", winner, won, why)
        if winner is not None and self.scores[winner] >= self.rules.target:
            self.state = OVER
            shutout = not self.scores[1 - winner]
            self.final = [self.scores[s] + BOX * self.boxes[s]
                          for s in (0, 1)]
            self.final[winner] += GAME_BONUS * (2 if shutout else 1)
            self.tell("game over", winner, shutout)

    def go_on(self) -> None:
        if self.state == BETWEEN:
            self.deal()

    # ---- the computer ----------------------------------------------------
    def wants(self, seat: int) -> bool:
        """Is the open card worth taking?"""
        hand = set(self.hands[seat])
        after = hand | {self.up}
        throw = self.pick(seat, after, self.up)
        left, melds, _ = best(after - {throw})
        return any(self.up in meld for meld in melds) and (
            left < deadwood(hand)) or left < deadwood(hand) - 7

    def pick(self, seat: int, hand: set[Card], keep: Card | None) -> Card:
        """What to discard. It looks at its own hand and at cards that lay
        open: what the other took, and what is in the pile."""
        seen, theirs = set(self.pile), self.taken[1 - seat]

        def cost(card):
            left = hand - {card}
            total = deadwood(left)
            if self.level:               # what may still become a meld
                near = sum(any(
                    is_meld({card, a, b}) for b in new_cards - hand - seen)
                    for a in left)
                total += 0.35 * near
            if self.level == 2:          # does the other one collect it?
                total += 2.5 * sum(
                    c.rank == card.rank or c.suit == card.suit
                    and abs(low(c) - low(card)) <= 2 for c in theirs)
            return total - points([card]) * 0.05, card
        return min((c for c in hand if c != keep), key=cost)

    def choose(self, seat: int) -> None:
        if self.state == OFFER:
            if self.wants(seat):
                self.take()
            else:
                self.skip()
        elif self.state == DRAW:
            if self.pile and not self.must_stock and self.wants(seat):
                self.take()
            else:
                self.draw()
        else:
            hand = set(self.hands[seat])
            card = self.pick(seat, hand, self.took)
            lowest = min((c for c in hand if c != self.took),
                         key=lambda c: (deadwood(hand - {c}), -points([c])))
            left = deadwood(hand - {lowest})
            early = len(self.deck) > 18
            if left <= self.limit and (not left or early or left <= 5
                                       or self.level == 0):
                self.discard(lowest, knock=True)
            else:
                self.discard(card)


new_cards = {Card(rank, suit) for rank in range(2, 15) for suit in "SHDC"}


class Rummy(CardGame):
    """Basic rummy for two to four: put melds down, and be out first."""

    def __init__(self, names=("You", "Ada"), humans=(0,), seed=0, level=1,
                 pace=0.8, target=100) -> None:
        super().__init__(list(names), humans, seed, level, pace)
        self.target = target
        self.scores = [0] * len(names)
        self.dealer = self.dice.randrange(len(names))
        self.round = 0
        self.deal()

    def deal(self) -> None:
        count = len(self.names)
        self.round += 1
        self.dealer = (self.dealer + 1) % count
        self.deck = new_deck(self.dice)
        size = 10 if count == 2 else 7
        self.hands = [[self.deck.pop() for _ in range(size)]
                      for _ in range(count)]
        self.pile = [self.deck.pop()]
        self.melds: list[frozenset[Card]] = []
        self.took: Card | None = None
        self.turned = 0                  # how often the pile was turned over
        self.state = DRAW
        self.tell("dealt", self.round, self.dealer)
        self.turn((self.dealer + 1) % count)

    @property
    def up(self) -> Card | None:
        return self.pile[-1] if self.pile else None

    def take(self) -> bool:
        if self.state != DRAW or not self.pile:
            self.tell("refused", "take")
            return False
        self.took = self.pile.pop()
        self.hands[self.actor].append(self.took)
        self.state = DISCARD
        self.tell("took", self.actor, self.took)
        self.turn(self.actor)
        return True

    def draw(self) -> bool:
        if self.state != DRAW:
            self.tell("refused", "draw")
            return False
        if not self.deck:                # the pile becomes the new stock
            self.turned += 1
            if self.turned > 2 or len(self.pile) < 2:
                self.finish(None)
                return True
            self.deck, self.pile = self.pile[-2::-1], self.pile[-1:]
            self.tell("turned over")
        card = self.deck.pop()
        self.hands[self.actor].append(card)
        self.took, self.state = None, DISCARD
        self.tell("drew", self.actor, card)
        self.turn(self.actor)
        return True

    def lay(self, cards: set[Card]) -> bool:
        """Put down a new meld."""
        hand = self.hands[self.actor]
        if self.state != DISCARD or not cards <= set(hand) or not is_meld(
                cards):
            self.tell("no meld")
            return False
        self.hands[self.actor] = [c for c in hand if c not in cards]
        self.melds.append(frozenset(cards))
        self.tell("melded", self.actor, frozenset(cards))
        self.check_out()
        return True

    def fits(self, card: Card) -> int | None:
        return next((i for i, meld in enumerate(self.melds)
                     if is_meld(meld | {card})), None)

    def add(self, card: Card) -> bool:
        """Lay a card off on any meld on the table."""
        at = self.fits(card)
        if self.state != DISCARD or at is None or (
                card not in self.hands[self.actor]):
            self.tell("does not fit")
            return False
        self.hands[self.actor].remove(card)
        self.melds[at] |= {card}
        self.tell("laid off", self.actor, card, self.melds[at])
        self.check_out()
        return True

    def discard(self, card: Card) -> bool:
        if self.state != DISCARD or card not in self.hands[self.actor]:
            self.tell("refused", "discard")
            return False
        if card == self.took and len(self.hands[self.actor]) > 1:
            self.tell("same card")
            return False
        self.hands[self.actor].remove(card)
        self.pile.append(card)
        self.tell("discarded", self.actor, card)
        if not self.check_out():
            self.state = DRAW
            self.turn((self.actor + 1) % len(self.names))
        return True

    def check_out(self) -> bool:
        if self.hands[self.actor]:
            return False
        self.finish(self.actor)
        return True

    def finish(self, winner: int | None) -> None:
        self.actor = None
        won = sum(map(points, self.hands)) if winner is not None else 0
        self.state = BETWEEN
        if winner is not None:
            self.scores[winner] += won
        self.tell("hand over", winner, won)
        if winner is not None and self.scores[winner] >= self.target:
            self.state = OVER
            self.tell("game over", winner, False)

    def go_on(self) -> None:
        if self.state == BETWEEN:
            self.deal()

    def choose(self, seat: int) -> None:
        hand = set(self.hands[seat])
        if self.state == DRAW:
            useful = self.up and (self.fits(self.up) is not None or any(
                self.up in meld for meld in all_melds(
                    frozenset(hand | {self.up}))))
            if useful and (self.level or self.dice.random() < 0.6):
                self.take()
            else:
                self.draw()
            return
        melds = best(hand)[1]
        if melds:
            self.lay(set(melds[0]))
        elif self.melds and (fit := [
                c for c in hand if self.fits(c) is not None]):
            self.add(fit[0])
        else:
            can = [c for c in hand if c != self.took] or [*hand]

            def cost(card):
                near = sum(any(is_meld({card, a, b}) for b in new_cards - hand)
                           for a in hand - {card})
                return -points([card]) + 4 * near * (self.level > 0), card
            self.discard(min(can, key=cost))
            return
        if self.state == DISCARD:
            self.later()


def result_text(open_hand: tuple) -> str:
    left, melds, gone, _ = open_hand
    return (f"{melds_text(melds)}, {left} left"
            + (f" after laying off {len(gone)}" if gone else ""))
