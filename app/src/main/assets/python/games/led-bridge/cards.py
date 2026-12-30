"""Playing cards: the deck, their names and how they look.

This file is the same in all games that have it.
"""
import random
from typing import Iterable, NamedTuple

import pygame

from device import CYAN, Device
from panel import RED, WHITE, YELLOW

SUITS = "SHDC"                           # the order in a hand
SUIT_NAMES = {"C": "clubs", "D": "diamonds", "H": "hearts", "S": "spades"}
ONE = {"C": "club", "D": "diamond", "H": "heart", "S": "spade"}
ACE, KING, QUEEN, JACK = 14, 13, 12, 11
RANK_NAMES = {ACE: "ace", KING: "king", QUEEN: "queen", JACK: "jack"}
SHORT = {ACE: "A", KING: "K", QUEEN: "Q", JACK: "J"}


class Card(NamedTuple):
    rank: int                            # 2 to 14; the ace is 14
    suit: str

    @property
    def name(self) -> str:
        return f"{rank_name(self.rank)} of {SUIT_NAMES[self.suit]}"

    @property
    def short(self) -> str:
        return rank_short(self.rank) + self.suit


def rank_name(rank: int) -> str:
    return RANK_NAMES.get(rank, str(rank))


def ranks_name(rank: int) -> str:
    """Many of them: sixes, kings."""
    words = {6: "sixes", 2: "twos", 3: "threes", 4: "fours", 5: "fives",
             7: "sevens", 8: "eights", 9: "nines", 10: "tens"}
    return words.get(rank) or RANK_NAMES[rank] + "s"


def rank_short(rank: int) -> str:
    return SHORT.get(rank, str(rank))


def card(short: str) -> Card:
    """card("QH") is the queen of hearts."""
    ranks = {letter: rank for rank, letter in SHORT.items()}
    head = short[:-1]
    return Card(ranks[head] if head in ranks else int(head), short[-1])


def cards(text: str) -> list[Card]:
    return [card(each) for each in text.split()]


def new_deck(dice: random.Random, decks: int = 1,
             lowest: int = 2) -> list[Card]:
    """A shuffled deck. Python's shuffle is a Fisher-Yates shuffle."""
    deck = [Card(rank, suit) for _ in range(decks) for suit in SUITS
            for rank in range(lowest, ACE + 1)]
    dice.shuffle(deck)
    return deck


def in_order(hand: Iterable[Card], ace_low: bool = False) -> list[Card]:
    """By suit, and the highest first."""
    return sorted(hand, key=lambda c: (SUITS.index(c.suit), -(
        1 if ace_low and c.rank == ACE else c.rank)))


def by_rank(hand: Iterable[Card], ace_low: bool = False) -> list[Card]:
    return sorted(hand, key=lambda c: (
        1 if ace_low and c.rank == ACE else c.rank, SUITS.index(c.suit)))


def names(hand: Iterable[Card]) -> str:
    return ", ".join(each.name for each in hand) or "no cards"


def suits_text(hand: Iterable[Card], ace_low: bool = False) -> str:
    """Spades: ace, 5. Hearts: none."""
    hand = in_order(hand, ace_low)
    found = []
    for suit in SUITS:
        ranks = [rank_name(c.rank) for c in hand if c.suit == suit]
        if ranks:
            found.append(f"{SUIT_NAMES[suit].capitalize()}: "
                         f"{', '.join(ranks)}.")
    return " ".join(found) or "No cards."


class CardPanel(Device):
    """Cards made of light."""

    def pip(self, surface, suit, center, size, color) -> None:
        """The sign of a suit. The four shapes differ, not only the colours.
        """
        x, y = center
        r = max(2, size // 2)
        if suit == "D":
            pygame.draw.polygon(surface, color, (
                (x, y - size), (x + size * 3 // 4, y), (x, y + size),
                (x - size * 3 // 4, y)))
        elif suit == "H":
            for way in (-1, 1):
                pygame.draw.circle(surface, color, (
                    x + way * r, y - r // 2), r)
            pygame.draw.polygon(surface, color, (
                (x - size + 1, y - r // 4), (x + size - 1, y - r // 4),
                (x, y + size)))
        elif suit == "S":
            for way in (-1, 1):
                pygame.draw.circle(surface, color, (
                    x + way * r, y + r // 3), r)
            pygame.draw.polygon(surface, color, (
                (x - size + 1, y), (x + size - 1, y), (x, y - size)))
            pygame.draw.rect(surface, color, (
                x - size // 6 - 1, y + r // 3, size // 3 + 2, size - 1))
        else:
            for dx, dy in ((-r, r // 3), (r, r // 3), (0, -r)):
                pygame.draw.circle(surface, color, (x + dx, y + dy),
                                   max(2, size * 45 // 100))
            pygame.draw.rect(surface, color, (
                x - size // 6 - 1, y, size // 3 + 2, size))

    def suit_color(self, suit) -> tuple:
        if self.contrast:
            return WHITE
        return self.lit(RED if suit in "HD" else CYAN)

    def card(self, surface, rect, one: Card | None, chosen=False,
             marked=False, key=None, dim=False) -> None:
        """A card. None is the back of one."""
        rect = pygame.Rect(rect)
        if marked:
            rect = rect.move(0, -18)
        pygame.draw.rect(surface, (20, 22, 30), rect, border_radius=7)
        edge = (YELLOW if chosen else WHITE if marked else
                (96, 102, 120))
        pygame.draw.rect(surface, edge, rect, 5 if chosen else 2,
                         border_radius=7)
        if one is None:
            for y in range(rect.y + 12, rect.bottom - 8, 12):
                pygame.draw.line(surface, (70, 84, 120), (rect.x + 9, y),
                                 (rect.right - 10, y), 3)
        else:
            color = self.suit_color(one.suit)
            if dim:
                color = tuple(c // 2 for c in color)
            size = max(16, rect.h // 4)
            image = self.font(size, True).render(rank_short(one.rank), True,
                                                 color)
            surface.blit(image, (rect.x + 7, rect.y + 6))
            self.pip(surface, one.suit, (
                rect.x + min(rect.w // 2, 34), rect.y + rect.h * 66 // 100),
                max(8, rect.h // 8), color)
        if marked:
            self.text(surface, "*", (rect.x + rect.w - 14, rect.y + 16), 28,
                      YELLOW)
        if key is not None:
            self.hot.append((rect, key))

    def row(self, surface, box, hand, at=-1, marked=(), wide=84,
            high=122) -> None:
        """Cards side by side. Many of them lie over each other."""
        box = pygame.Rect(box)
        if not hand:
            return
        gap = min(wide + 8, (box.w - wide) / max(1, len(hand) - 1))
        left = box.x + (box.w - gap * (len(hand) - 1) - wide) / 2
        for i, one in enumerate(hand):
            if i != at:
                self.card(surface, (left + i * gap, box.y, wide, high), one,
                          False, one is not None and one in marked)
        if 0 <= at < len(hand):          # the chosen card lies on top
            self.card(surface, (left + at * gap, box.y, wide, high),
                      hand[at], True, hand[at] in marked, pygame.K_RETURN)

    def others(self, surface, players, y=150) -> None:
        """The other players side by side: (name, how many cards or the
        cards themselves, is it their turn).
        """
        wide = 1080 // max(1, len(players))
        for i, (name, hand, now) in enumerate(players):
            x = 60 + i * wide
            self.text(surface, name, (x + wide // 2, y), 22,
                      YELLOW if now else WHITE)
            if isinstance(hand, int):
                hand = [None] * hand
            self.row(surface, (x + 10, y + 18, wide - 20, 88), hand,
                     wide=60, high=88)

    def vfd_card(self, surface, x, y, one, size=16, color=CYAN,
                 on=True) -> None:
        """A card of the old displays: a sign and up to one of four suits.

        The suits have fixed places: heart above left, club above right,
        spade below left and diamond below right. "back" is a face-down card.
        """
        if not on or one is None:
            return
        text = "#" if one == "back" else {10: "0"}.get(
            one.rank, rank_short(one.rank))
        self.segments(surface, x, y, text, size, color)
        if one == "back":
            return
        places = {"H": (0, -18), "C": (size, -18), "S": (0, size * 2 + 20),
                  "D": (size, size * 2 + 20)}
        dx, dy = places[one.suit]
        self.pip(surface, one.suit, (x + dx + 2, y + dy), 8,
                 self.lit(WHITE if self.contrast else color))
