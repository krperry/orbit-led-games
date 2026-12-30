"""Trick games: following suit, taking tricks, and four seats at a table.

This file is the same in LED Bridge, LED Hearts and LED Spades. The seats go
clockwise: 0 is south, 1 west, 2 north and 3 east.
"""
import random
from typing import Iterable

import pygame

from cardplay import BETWEEN, CardGame, CardPlay
from cards import ONE, SUIT_NAMES, SUITS, Card, CardPanel, in_order, new_deck
from cards import rank_short
from panel import WHITE, YELLOW
from players import ACT, OVER

PLAY, TAKEN = "play", "taken"
Trick = list[tuple[int, Card]]


def winner_of(trick: Trick, trump: str = "") -> int:
    """The highest trump, or else the highest card of the suit led."""
    led = trick[0][1].suit
    return max(trick, key=lambda one: (one[1].suit == trump,
                                       one[1].suit == led, one[1].rank))[0]


def follow(hand: Iterable[Card], trick: Trick) -> list[Card]:
    """The cards that follow suit, or all if there are none."""
    hand = list(hand)
    if not trick:
        return hand
    led = trick[0][1].suit
    return [c for c in hand if c.suit == led] or hand


class Sim:
    """A quick game without a table, for the computer's thoughts.

    policy() picks a card by simple rules. It may only read the hand of the
    seat that plays, the table, and hands in self.open.
    """

    def __init__(self, hands, trick, due, trump="", won=(), gone=(),
                 open_=()) -> None:
        self.hands = [list(hand) for hand in hands]
        self.trick: Trick = list(trick)
        self.due, self.trump = due, trump
        self.won = list(won) or [0] * len(hands)
        self.gone, self.open = set(gone), set(open_)

    def copy(self, hands) -> "Sim":
        other = object.__new__(type(self))
        other.__dict__.update(self.__dict__)
        other.hands = [list(hand) for hand in hands]
        other.trick, other.won = list(self.trick), list(self.won)
        other.gone = set(self.gone)
        return other

    def legal(self) -> list[Card]:
        return follow(self.hands[self.due], self.trick)

    def policy(self, options: list[Card]) -> Card:
        raise NotImplementedError

    def master(self, one: Card) -> bool:
        """Is no higher card of this suit left with somebody else?"""
        mine = self.hands[self.due]
        return all(Card(rank, one.suit) in self.gone
                   or Card(rank, one.suit) in mine
                   for rank in range(one.rank + 1, 15))

    def duck(self, options: list[Card]) -> Card:
        """Take no trick: the highest card that does not win."""
        under = [c for c in options if not self.beats(c)]
        if under:
            return max(under, key=lambda c: c.rank)
        last = len(self.trick) == len(self.hands) - 1
        return (max if last and self.trick else min)(
            options, key=lambda c: c.rank)

    def winning(self) -> int | None:
        return winner_of(self.trick, self.trump) if self.trick else None

    def beats(self, one: Card) -> bool:
        """Would this card win the trick as it is now?"""
        return winner_of([*self.trick, (self.due, one)],
                         self.trump) == self.due

    def put(self, one: Card) -> None:
        self.hands[self.due].remove(one)
        self.trick.append((self.due, one))
        self.gone.add(one)
        if len(self.trick) == len(self.hands):
            seat = winner_of(self.trick, self.trump)
            self.won[seat] += 1
            self.taken(seat, [c for _, c in self.trick])
            self.trick, self.due = [], seat
        else:
            self.due = (self.due + 1) % len(self.hands)

    def taken(self, seat: int, cards: list[Card]) -> None: ...

    def run(self) -> None:
        while self.hands[self.due]:
            options = self.legal()
            self.put(options[0] if len(options) == 1
                     else self.policy(options))

    def value(self, seat: int) -> float:
        """How good the end is for this seat."""
        raise NotImplementedError


def spread(dice: random.Random, known: dict[int, list[Card]],
           unseen: list[Card], counts: list[int],
           voids: list[set[str]]) -> list[list[Card]]:
    """Give the unseen cards to the hidden hands, as they could lie.

    A player who did not follow a suit has none of it.
    """
    for trial in range(12):
        hands = [list(known.get(seat, ())) for seat in range(len(counts))]
        room = {seat: counts[seat] for seat in range(len(counts))
                if seat not in known}
        rest = unseen[:]
        dice.shuffle(rest)
        rest.sort(key=lambda c: sum(c.suit not in voids[s] for s in room))
        for one in rest:
            fits = [s for s in room if len(hands[s]) < room[s] and (
                trial == 11 or one.suit not in voids[s])]
            if not fits:
                break
            hands[dice.choices(fits, [room[s] - len(hands[s])
                                      for s in fits])[0]].append(one)
        else:
            return hands
    return hands


def look_ahead(dice, view: Sim, known, unseen, counts, voids, options,
               seat: int, samples: int) -> Card:
    """Try each card in many possible worlds, and take the best on average.
    """
    total = dict.fromkeys(options, 0.0)
    for _ in range(samples):
        hands = spread(dice, known, unseen, counts, voids)
        for one in options:
            world = view.copy(hands)
            world.put(one)
            world.run()
            total[one] += world.value(seat)
    first = view.policy(options)         # the simple rules decide a tie
    return max(options, key=lambda c: (round(total[c], 6), c == first))


class TrickGame(CardGame):
    """Cards are played to tricks. The rules of each game are in subclasses.
    """
    SIM: type[Sim]
    SAMPLES = (0, 4, 14)                 # worlds to think of, by level
    SLIPS = 0.15                         # how often an easy player errs

    def __init__(self, seats, humans=(0,), seed=0, level=1, pace=0.8):
        super().__init__(seats, humans, seed, level, pace)
        self.trick: Trick = []
        self.last: Trick = []
        self.history: list[Trick] = []   # all tricks of this hand
        self.trump, self.due = "", 0
        self.won = [0] * len(seats)
        self.gone: set[Card] = set()     # played in tricks before
        self.voids: list[set[str]] = [set() for _ in seats]
        self.open: set[int] = set()      # hands that all can see

    def deal_all(self) -> None:
        deck, count = new_deck(self.dice), len(self.names)
        self.hands = [in_order(deck[seat::count]) for seat in range(count)]

    def start_tricks(self, leader: int) -> None:
        count = len(self.names)
        self.trick, self.last, self.won = [], [], [0] * count
        self.history = []
        self.gone, self.voids = set(), [set() for _ in range(count)]
        self.state = PLAY
        self.next_card(leader)

    def controller(self, seat: int) -> int:
        """Who chooses this seat's cards."""
        return seat

    def next_card(self, seat: int) -> None:
        self.due = seat
        self.turn(self.controller(seat))

    def legal_cards(self) -> list[Card]:
        return follow(self.hands[self.due], self.trick)

    def play(self, one: Card | None) -> bool:
        if self.state != PLAY or one not in self.legal_cards():
            self.tell("illegal", one)
            return False
        seat = self.due
        self.hands[seat].remove(one)
        if self.trick and one.suit != self.trick[0][1].suit:
            self.voids[seat].add(self.trick[0][1].suit)
        self.trick.append((seat, one))
        self.tell("played", seat, one, len(self.trick) == 1)
        self.card_played(seat, one)
        if len(self.trick) == len(self.names):
            self.state = TAKEN
            self.actor = None
            self.later()
        else:
            self.next_card((seat + 1) % len(self.names))
        return True

    def card_played(self, seat: int, one: Card) -> None: ...

    def step(self) -> None:
        if self.state != TAKEN:
            super().step()
            return
        seat = winner_of(self.trick, self.trump)
        self.won[seat] += 1
        self.last, self.trick = self.trick, []
        self.history.append(self.last)
        self.gone |= {c for _, c in self.last}
        self.taken(seat, [c for _, c in self.last])
        self.tell("trick", seat, self.won[seat])
        self.state = PLAY
        if self.hands[seat]:
            self.next_card(seat)
        else:
            self.play_over()

    def taken(self, seat: int, cards: list[Card]) -> None: ...
    def play_over(self) -> None: ...

    # ---- the computer ----------------------------------------------------
    def view(self, seat: int) -> Sim:
        """What this seat knows: its own hand and the open ones."""
        hands = [self.hands[s] if s == seat or s in self.open else []
                 for s in range(len(self.names))]
        return self.SIM(hands, self.trick, self.due, self.trump, self.won,
                        self.gone | {c for _, c in self.trick}, self.open)

    def choose(self, seat: int) -> None:
        options = self.legal_cards()
        view = self.view(seat)
        if len(options) == 1:
            self.play(options[0])
        elif self.level == 0 and self.dice.random() < self.SLIPS:
            self.play(self.dice.choice(options))
        elif not self.SAMPLES[self.level]:
            self.play(view.policy(options))
        else:
            known = {s: list(self.hands[s]) for s in range(len(self.names))
                     if s == seat or s in self.open}
            mine = {c for hand in known.values() for c in hand} | view.gone
            unseen = [c for c in new_deck(random.Random(1)) if c not in mine]
            counts = [len(hand) for hand in self.hands]
            dice = random.Random(self.dice.random())
            voids = [set(each) for each in self.voids]
            self.think(lambda: look_ahead(
                dice, view, known, unseen, counts, voids, options, seat,
                self.SAMPLES[self.level]), self.play)


# ---- the player's side ---------------------------------------------------
SIDES = (0.0, -1.0, 0.0, 1.0)            # where the seats are, by ear


class TrickPlay(CardPlay):
    """A hand of a trick game for the player, by ear and by eye."""
    LAST = pygame.K_y
    TRICK_KEYS = [
        ("Left and Right Arrow", "Go through your cards"),
        ("Up and Down Arrow", "Go to another suit"),
        ("Enter or Space", "Play this card, or go on"),
        ("H", "Your cards"), ("T", "The trick on the table"),
        ("Y", "The last trick"), ("S", "Score"),
        ("L", "The cards you can play now"),
        ("Left and Right Arrow after a hand", "Go through its tricks")]

    def questions(self):
        return {**super().questions(), self.LAST: self.last_text}

    def place_of(self, seat: int) -> int:
        """0 is you, then clockwise: left, across, right."""
        return (seat - self.seat) % len(self.game.names)

    def side_of(self, seat: int) -> float:
        return SIDES[self.place_of(seat)]

    def legal(self):
        return in_order(self.game.legal_cards())

    def command(self, key):
        if key in ACT and self.game.state == PLAY:
            self.game.play(self.card)

    # ---- what happened ---------------------------------------------------
    def on_illegal(self, one):
        self.app.play("keys", "refused")
        trick = self.game.trick
        if trick and one is not None:
            led = trick[0][1].suit
            if one.suit != led and any(c.suit == led for c in self.hand()):
                self.say(f"You must follow with a {ONE[led]}.")
                return
        self.say(self.why_not(one))

    def why_not(self, one) -> str:
        return "You cannot play that now."

    def on_played(self, seat, one, leads):
        self.app.play("arcade", "place", side=self.side_of(seat))
        self.note(f"{self.verb(seat, 'lead', 'leads')} the {one.name}."
                  if leads else f"{self.who(seat)}, {one.name}.",
                  log=True, short=f"{self.who(seat)}, {one.name}.")
        self.at = max(0, min(self.at, len(self.hand()) - 1))
        self.replayed = -1

    def on_trick(self, seat, count):
        self.app.play("arcade", "trick", self.mine(seat),
                      side=self.side_of(seat))
        self.note(f"{self.verb(seat, 'take', 'takes')} the trick.")
        if self.watching and self.game.hands[seat]:
            self.tell_now()

    @property
    def watching(self) -> bool:
        """Do only the others play, as when this hand is the dummy?"""
        g = self.game
        return g.state in (PLAY, TAKEN) and not any(
            g.controller(seat) in g.humans for seat in range(len(g.names)))

    replayed = -1                        # the trick told last

    def look_back(self, way: int) -> None:
        """After a hand: go through its tricks."""
        tricks = self.game.history
        new = max(0, min(len(tricks) - 1, self.replayed + way))
        self.app.play("keys", "edge" if new == self.replayed else "step")
        self.replayed = new
        won = winner_of(tricks[new], self.game.trump)
        self.say(f"Trick {new + 1}. {self.trick_text(tricks[new])} "
                 f"{self.verb(won, 'took', 'took')} it.")

    def tell_now(self) -> None:
        """Each trick is told by itself, with time to hear it."""
        text, self.notes = " ".join(self.notes), []
        self.app.announce(0.3, text, needed=True)
        self.app.message = text
        self.game.wait = max(self.game.wait, 4 * self.game.pace)

    def press(self, key):
        if self.game.state == BETWEEN and self.game.history and key in (
                pygame.K_LEFT, pygame.K_RIGHT):
            self.look_back(1 if key == pygame.K_RIGHT else -1)
            return
        if key in ACT and self.watching and self.game.wait > 0:
            self.game.wait = 0.02        # on with it
            return
        super().press(key)

    def mine(self, seat) -> bool:
        """Is this good for the player?"""
        return seat == self.seat

    # ---- words -----------------------------------------------------------
    def trick_text(self, trick) -> str:
        return ". ".join(f"{self.who(s)}, {c.name}" for s, c in trick) + "."

    def table_text(self):
        g = self.game
        if g.trick:
            return self.trick_text(g.trick)
        return "No card is on the table."

    def last_text(self):
        g = self.game
        if not g.last:
            return "There is no last trick."
        return (f"{self.trick_text(g.last)} "
                f"{self.verb(winner_of(g.last, g.trump), 'took', 'took')} "
                "it.")

    def turn_text(self) -> str:
        """What the player does in a trick."""
        g = self.game
        if not g.trick:
            return "You lead."
        led = g.trick[0][1].suit
        if any(c.suit == led for c in self.hand()):
            return f"Follow with a {ONE[led]}."
        return f"No {SUIT_NAMES[led]} here. Play any card."

    def board_view(self):
        g = self.game
        return (*super().board_view(), tuple(g.trick), tuple(g.won),
                tuple(map(len, g.hands)), g.due)

    @classmethod
    def learn_items(cls):
        return [
            ("A step through your cards", "keys", "step", (), 0),
            ("The end of your cards", "keys", "edge", (), 0),
            ("This cannot be done", "keys", "refused", (), 0),
            ("A card is played. You hear it from that player's side",
             "arcade", "place", (), 0),
            ("You take a trick", "arcade", "trick", (True,), 0),
            ("Another player takes a trick", "arcade", "trick", (False,), 0),
            ("The cards are dealt", "arcade", "shuffle", (), 0),
            ("You win", "arcade", "win", (), 0),
            ("You lose", "arcade", "lose", (), 0)]


class TrickPanel(CardPanel):
    """A table for four, seen from the player's seat."""

    def suit_lines(self, surface, x, y, hand, size=24, key=None) -> None:
        """An open hand in four lines, one for each suit."""
        for i, suit in enumerate(SUITS):
            ranks = " ".join(rank_short(c.rank) for c in in_order(hand)
                             if c.suit == suit) or "-"
            color = self.suit_color(suit)
            self.pip(surface, suit, (x + 10, y + i * (size + 9) + 14), 9,
                     color)
            image = self.font(size, True).render(ranks, True, color)
            surface.blit(image, (x + 30, y + i * (size + 9)))

    def table(self, surface, seats, trick, mine, at=-1, marked=(), notes=(),
              dimmed=()) -> None:
        """seats: for the places left, across and right (name, cards, now).
        cards is a number, or the cards of an open hand. trick: (place,
        card). notes: lines of text in the corner.
        """
        spots = {1: (150, 300), 2: (600, 150), 3: (1050, 300)}
        for i, (name, hand, now) in enumerate(seats):
            x, y = spots[i + 1]
            self.text(surface, name, (x, y), 24, YELLOW if now else WHITE)
            if isinstance(hand, int):
                for j in range(hand):
                    left = x - hand * 5 + j * 10 - 14
                    pygame.draw.rect(surface, (20, 22, 30),
                                     (left, y + 18, 36, 50), border_radius=5)
                    pygame.draw.rect(surface, (96, 102, 120),
                                     (left, y + 18, 36, 50), 2,
                                     border_radius=5)
            elif i == 1:
                self.suit_lines(surface, x + 170, y - 12, hand, 22)
            else:
                self.suit_lines(surface, x - 95, y + 20, hand, 22)
        where = {0: (560, 408), 1: (462, 330), 2: (560, 252), 3: (658, 330)}
        for place, one in trick:
            self.card(surface, (*where[place], 80, 112), one)
        for i, line in enumerate(notes):
            image = self.font(20, True).render(line, True, WHITE)
            surface.blit(image, (64, 146 + i * 28))
        self.row(surface, (70, 556, 1060, 130), mine, at, marked, 90, 130)


def seats_of(play: TrickPlay) -> list[tuple]:
    """The three other seats for TrickPanel.table()."""
    g, count = play.game, len(play.game.names)
    found = []
    for place in range(1, count):
        seat = (play.seat + place) % count
        found.append((g.names[seat], g.hands[seat] if seat in g.open
                      else len(g.hands[seat]),
                      g.due == seat and g.state not in (OVER, BETWEEN)))
    return found
