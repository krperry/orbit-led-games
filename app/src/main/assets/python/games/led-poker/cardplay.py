"""What the card games have in common: a hand to walk through, and players.

This file is the same in all games that have it.
"""
import random

import pygame

from cards import Card, in_order, names, suits_text
from players import ACT, OVER, Play, Turns

BETWEEN, SHOW = "between", "show"


class CardGame(Turns):
    """The rules' side: seats, hands and whose turn it is.

    humans are the seats that people play. The computer plays the others,
    and choose() may only use what that seat can see.
    """

    def __init__(self, seats: list[str], humans=(0,), seed=0, level=1,
                 pace=0.8) -> None:
        super().__init__(pace)
        self.names, self.humans, self.level = seats, set(humans), level
        self.dice = random.Random(seed)
        self.hands: list[list[Card]] = [[] for _ in seats]
        self.actor: int | None = None    # who must do something now

    @property
    def human_turn(self) -> bool:
        return (self.actor in self.humans and not self.moving
                and self.state != OVER)

    def turn(self, seat: int | None) -> None:
        """It is this seat's turn now."""
        self.actor = seat
        if seat is not None and seat not in self.humans:
            self.later()

    def step(self) -> None:
        if self.actor is not None and self.actor not in self.humans \
                and self.state != OVER:
            self.choose(self.actor)

    def choose(self, seat: int) -> None:
        """The computer's turn."""


class CardPlay(Play):
    """The player's side: walking through a hand, and hiding it."""
    MARKS = False                        # can cards be marked with Space?

    def __init__(self, app, seed, **how):
        self.at, self.marked, self.seat = 0, set(), 0
        self.covered = False             # hidden until the next player looks
        super().__init__(app, seed, **how)

    # ---- the hand --------------------------------------------------------
    def hand(self) -> list[Card]:
        """The hand of the player who looks now, in the order shown."""
        return in_order(self.game.hands[self.seat])

    @property
    def card(self) -> Card | None:
        hand = self.hand()
        return hand[min(self.at, len(hand) - 1)] if hand else None

    def card_text(self, one: Card) -> str:
        return one.name + (", marked" if one in self.marked else "")

    def hand_text(self) -> str:
        if self.covered:
            return self.cover_text()
        return f"{len(self.hand())} cards. {suits_text(self.hand())}"

    def walk(self, key: int) -> bool:
        """The arrow keys. False if it was another key."""
        hand = self.hand()
        if key not in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_HOME,
                       pygame.K_END, pygame.K_UP, pygame.K_DOWN):
            return False
        if not hand:
            self.app.play("keys", "edge")
            self.say("No cards.")
            return True
        old = self.at = min(self.at, len(hand) - 1)
        last = len(hand) - 1
        if key == pygame.K_HOME:
            self.at = 0
        elif key == pygame.K_END:
            self.at = last
        elif key == pygame.K_LEFT:
            self.at = max(0, old - 1)
        elif key == pygame.K_RIGHT:
            self.at = min(last, old + 1)
        else:                            # the next or last suit
            starts = [i for i, one in enumerate(hand)
                      if not i or hand[i - 1].suit != one.suit]
            self.at = (min([i for i in starts if i > old], default=old)
                       if key == pygame.K_DOWN else
                       max([i for i in starts if i < old], default=0))
        edge = self.at == old and last > 0
        self.app.play("keys", "edge" if edge else "step")
        self.say(self.card_text(hand[self.at]))
        return True

    def mark(self, most: int = 99) -> None:
        one = self.card
        if one is None:
            return
        if one in self.marked:
            self.marked.discard(one)
            self.app.play("keys", "unmark")
        elif len(self.marked) >= most:
            self.app.play("keys", "refused")
            self.say(f"{most} are marked already.")
            return
        else:
            self.marked.add(one)
            self.app.play("keys", "mark")
        self.say(f"{one.name} {'marked' if one in self.marked else 'free'}. "
                 f"{len(self.marked)} marked.")

    # ---- more than one player at one keyboard ----------------------------
    def cover_text(self) -> str:
        who = self.game.names[self.seat]
        return (f"The cards are hidden. {who}, press Enter when nobody else "
                "looks or listens.")

    def check_cover(self) -> bool:
        """Hide the hand when another person must act. True if it is hidden.
        """
        g = self.game
        if len(g.humans) > 1 and g.human_turn and g.actor != self.seat \
                and g.state not in (OVER, BETWEEN):
            self.seat, self.covered = g.actor, True
            self.at, self.marked = 0, set()
            self.note(self.cover_text(), log=False)
        return self.covered

    def show_events(self) -> None:
        for kind, *details in self.game.take_events():
            handler = getattr(self, "on_" + kind.replace(" ", "_"), None)
            if handler:
                handler(*details)
        self.check_cover()
        self.tell_notes()

    # ---- keys ------------------------------------------------------------
    def questions(self):
        return {pygame.K_h: self.hand_text, pygame.K_s: self.score_text,
                pygame.K_t: self.table_text, pygame.K_l: self.legal_text}

    def press(self, key: int) -> None:
        g = self.game
        if self.covered:
            if key in ACT:
                self.covered = False
                self.app.play("keys", "step")
                self.say(f"{self.what_to_do()} {self.hand_text()}")
            return
        if g.state == BETWEEN:
            if key in ACT:
                self.app.be_quiet()
                g.go_on()
            return
        if self.walk(key):
            return
        if not g.human_turn:
            self.app.play("keys", "edge")
            return
        self.command(key)

    def command(self, key: int) -> None:
        """A key on the player's own turn."""

    # ---- words -----------------------------------------------------------
    def score_text(self) -> str: return ""
    def table_text(self) -> str: return ""

    def legal_text(self) -> str:
        return ("It is not your turn." if not self.game.human_turn else
                f"You can play: {names(self.legal())}.")

    def legal(self) -> list[Card]:
        return self.hand()

    def who(self, seat: int) -> str:
        """You, or a name."""
        return ("You" if seat in self.game.humans
                and len(self.game.humans) == 1 else self.game.names[seat])

    def verb(self, seat: int, you: str, they: str) -> str:
        who = self.who(seat)
        return f"{who} {you if who == 'You' else they}"

    def board_view(self):
        return (*super().board_view(), self.at, tuple(sorted(self.marked)),
                self.seat, self.covered, self.game.actor)

    @classmethod
    def learn_items(cls):
        return [
            ("A step through your cards", "keys", "step", (), 0),
            ("The end of your cards", "keys", "edge", (), 0),
            ("This cannot be done", "keys", "refused", (), 0),
            ("A card is played", "arcade", "place", (), 0),
            ("A card is drawn", "arcade", "draw_card", (), 0),
            ("The cards are shuffled", "arcade", "shuffle", (), 0),
            ("You win", "arcade", "win", (), 0),
            ("You lose", "arcade", "lose", (), 0),
            ("Nobody wins", "arcade", "tie", (), 0)]
