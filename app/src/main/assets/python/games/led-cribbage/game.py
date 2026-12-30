"""The rules of six-card cribbage for two, and the computer's play.

This file knows nothing about sound, pictures or the keyboard.
"""
import random
from itertools import combinations
from statistics import fmean

from cardplay import BETWEEN, CardGame
from cards import JACK, Card, in_order, new_deck
from counting import Points, count_hand, count_play, low, pips, total
from players import OVER

DISCARD, PLAY, SHOW = "discard", "play", "show"
SKUNK = 31                               # so far behind is a skunk


class Cribbage(CardGame):
    def __init__(self, names=("You", "Ada"), humans=(0,), seed=0, level=1,
                 pace=0.8, target=121) -> None:
        super().__init__(names, humans, seed, level, pace)
        self.target = target
        self.scores, self.before = [0, 0], [0, 0]    # both pegs
        self.round = 0
        self.crib: list[Card] = []
        self.starter: Card | None = None
        self.played: list[tuple[int, Card]] = []     # since the last reset
        self.gone: list[Card] = []       # played before that
        self.goes: frozenset[int] = frozenset()      # who said go
        self.kept: list[list[Card]] = [[], []]
        self.shows: list[tuple[str, int]] = []
        self.cut_for_deal()
        self.new_round()

    def cut_for_deal(self) -> None:
        """The lower card deals first. The ace is low."""
        while True:
            a, b = new_deck(self.dice)[:2]
            if low(a) != low(b):
                break
        self.dealer = 0 if low(a) < low(b) else 1
        self.tell("cut", a, b, self.dealer)

    def new_round(self) -> None:
        self.round += 1
        deck = new_deck(self.dice)
        other = 1 - self.dealer          # is dealt to first
        self.hands = [[], []]
        self.hands[other] = in_order(deck[0:12:2], True)
        self.hands[self.dealer] = in_order(deck[1:12:2], True)
        self.deck = deck[12:]
        self.crib, self.starter = [], None
        self.played, self.gone, self.kept = [], [], [[], []]
        self.goes = frozenset()
        self.state = DISCARD
        self.tell("dealt", self.round, self.dealer)
        self.turn(other)

    @property
    def count(self) -> int:
        return sum(pips(c) for _, c in self.played)

    # ---- the crib --------------------------------------------------------
    def lay_away(self, two) -> bool:
        """Two cards go to the crib, face down."""
        two, seat = list(two), self.actor
        if self.state != DISCARD or len(set(two)) != 2 or not set(
                two) <= set(self.hands[seat]):
            self.tell("two cards")
            return False
        for one in two:
            self.hands[seat].remove(one)
        self.crib += two
        self.tell("laid away", seat)
        if len(self.crib) < 4:
            self.turn(1 - seat)
            return True
        self.kept = [hand[:] for hand in self.hands]
        self.starter = self.deck[self.dice.randrange(len(self.deck))]
        self.state = PLAY
        self.tell("starter", self.starter)
        if self.starter.rank == JACK:
            if self.score(self.dealer, [Points(2, "his heels")]):
                return True
        self.turn(1 - self.dealer)
        return True

    # ---- points ----------------------------------------------------------
    def score(self, seat: int, found: list[Points]) -> bool:
        """Move the peg. True if that wins the game, at once."""
        worth = total(found)
        if worth:
            self.before[seat] = self.scores[seat]
            self.scores[seat] = min(self.target, self.scores[seat] + worth)
            self.tell("points", seat, found)
        if self.scores[seat] < self.target:
            return False
        self.state, self.actor = OVER, None
        behind = self.target - self.scores[1 - seat]
        self.tell("game over", seat, behind >= SKUNK * self.target // 121)
        return True

    # ---- the play --------------------------------------------------------
    def playable(self, seat: int) -> list[Card]:
        return [c for c in self.hands[seat] if pips(c) + self.count <= 31]

    def play(self, one: Card | None) -> bool:
        seat = self.actor
        if self.state != PLAY or one not in self.playable(seat):
            self.tell("too high", one)
            return False
        self.hands[seat].remove(one)
        self.played.append((seat, one))
        self.tell("played", seat, one, self.count)
        if self.score(seat, count_play([c for _, c in self.played])):
            return True
        if self.count == 31:
            self.reset(seat)
        else:
            self.next_player(1 - seat)
        return True

    def next_player(self, seat: int) -> None:
        """Seat plays, or says go, or the other goes on."""
        if self.playable(seat):
            self.turn(seat)
        elif self.hands[seat] and seat not in self.goes \
                and seat != self.played[-1][0]:
            self.turn(seat)              # has cards, but none that fits
        elif self.playable(1 - seat):
            self.turn(1 - seat)
        else:                            # nobody can: one for the last card
            last = self.played[-1][0]
            if not self.score(last, [Points(1, "the last card" if not any(
                    self.hands) else "go")]):
                self.reset(last)

    def go(self) -> bool:
        """Say that no card fits under 31."""
        seat = self.actor
        if self.state != PLAY or self.playable(seat):
            self.tell("must play")
            return False
        self.goes |= {seat}
        self.tell("go", seat)
        self.next_player(1 - seat)
        return True

    def reset(self, last: int) -> None:
        """The count starts at 0 again. The other player leads."""
        self.gone += [c for _, c in self.played]
        self.played, self.goes = [], frozenset()
        if any(self.hands):
            self.tell("new count")
            other = 1 - last
            self.turn(other if self.hands[other] else last)
            return
        self.state, self.actor = SHOW, None
        self.hands = [hand[:] for hand in self.kept]
        self.shows = [("hand", 1 - self.dealer), ("hand", self.dealer),
                      ("crib", self.dealer)]
        self.tell("show")
        self.later(1.2)

    # ---- the show --------------------------------------------------------
    def step(self) -> None:
        if self.state != SHOW:
            super().step()
            return
        what, seat = self.shows.pop(0)
        cards = self.crib if what == "crib" else self.kept[seat]
        found = count_hand(cards, self.starter, what == "crib")
        self.tell("shown", what, seat, list(cards), found)
        if self.score(seat, found):
            return
        if self.shows:
            self.later(1.5)
        else:
            self.state = BETWEEN
            self.tell("round over")

    def go_on(self) -> None:
        if self.state == BETWEEN:
            self.dealer = 1 - self.dealer
            self.new_round()

    # ---- the computer ----------------------------------------------------
    def choose(self, seat: int) -> None:
        if self.state == DISCARD:
            self.lay_away(best_away(self.hands[seat], seat == self.dealer,
                                    self.level, self.dice))
        elif not self.playable(seat):
            self.go()
        else:
            self.play(best_play(self, seat))


def best_away(hand: list[Card], my_crib: bool, level: int,
              dice: random.Random) -> tuple[Card, ...]:
    """Which two cards to lay away: keep the four with the best average."""
    unseen = [c for c in new_deck(random.Random(3)) if c not in hand]
    starts = (0, 12, 46)[level]
    choices = []
    cribs = [dice.sample(unseen, 3) for _ in range(starts)]
    for two in combinations(hand, 2):
        rest = [c for c in hand if c not in two]
        if not starts:
            choices.append((total(count_hand(rest, rest[0])) / 2
                            + 3 * dice.random(), two))
            continue
        worth = fmean(total(count_hand(rest, start))
                      for start in unseen[:starts])
        crib = fmean(total(count_hand([*two, *more[:2]], more[2], True))
                     for more in cribs)
        choices.append((worth + (crib if my_crib else -crib) * level / 2,
                        two))
    return max(choices, key=lambda each: each[0])[1]


def best_play(game: Cribbage, seat: int) -> Card:
    """Points now, less what the other could make of it on average."""
    table = [c for _, c in game.played]
    options = game.playable(seat)
    if game.level == 0 and game.dice.random() < 0.4:
        return game.dice.choice(options)
    seen = {*game.kept[seat], *table, *game.gone, game.starter}
    unseen = [c for c in new_deck(random.Random(3)) if c not in seen]

    def worth(one):
        now = [*table, one]
        points = total(count_play(now))
        if game.level == 0:
            return points
        if sum(map(pips, now)) == 31:
            return points + 0.5
        answers = [total(count_play([*now, c])) if sum(map(
            pips, now)) + pips(c) <= 31 else 0 for c in unseen]
        rest = game.hands[seat]
        mates = sum(pips(one) + pips(c) == 15 or c.rank == one.rank
                    for c in rest if c != one)
        return points - fmean(answers) * game.level / 2 + (
            0.15 * mates + 0.02 * pips(one))
    return max(options, key=lambda c: (worth(c), c))
