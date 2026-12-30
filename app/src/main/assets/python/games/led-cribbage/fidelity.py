"""The look of Fidelity's card machines of about 1980.

This file is the same in LED Bridge and LED Cribbage. A window with eight
characters of fourteen lines, eight lamps, and a block of four rows of eight
keys.
"""
import pygame

from cards import Card, CardPanel, rank_short
from device import CYAN
from panel import BLACK, RED, WHITE, YELLOW

# Each character is made of up to fourteen lines:
#  a top, b and c right side, d bottom, e and f left side, g and h middle,
#  i j k above the middle (slant, upright, slant), n m l below it
LINES = {
    "A": "abcefgh", "B": "abcdhjm", "C": "adef", "D": "abcdjm",
    "E": "adefgh", "F": "aefgh", "G": "acdefh", "H": "bcefgh", "I": "adjm",
    "J": "bcde", "K": "efgkl", "L": "def", "M": "bcefik", "N": "bcefil",
    "O": "abcdef", "P": "abefgh", "Q": "abcdefl", "R": "abefghl",
    "S": "acdfgh", "T": "ajm", "U": "bcdef", "V": "efkn", "W": "bcefln",
    "X": "ikln", "Y": "ikm", "Z": "adkn", "0": "abcdefkn", "1": "bck",
    "2": "abdegh", "3": "abcdh", "4": "bcfgh", "5": "acdfgh",
    "6": "acdefgh", "7": "abc", "8": "abcdefgh", "9": "abcdfgh",
    "-": "gh", "+": "ghjm", "*": "ghijklmn", "?": "abhm", "/": "kn",
    "=": "dgh"}
PLASTIC, KEYS, INK = (58, 40, 30), (34, 32, 34), (226, 220, 208)


class CardMachine(CardPanel):
    """Panel of a machine that lies beside real cards on a table."""

    def character(self, surface, x, y, sign, high=44, color=CYAN) -> None:
        wide, thick = high * 55 // 100, max(3, high // 11)
        mid, cx = y + high // 2, x + wide // 2
        ends = {
            "a": ((x, y), (x + wide, y)), "b": ((x + wide, y),
                                               (x + wide, mid)),
            "c": ((x + wide, mid), (x + wide, y + high)),
            "d": ((x, y + high), (x + wide, y + high)),
            "e": ((x, mid), (x, y + high)), "f": ((x, y), (x, mid)),
            "g": ((x, mid), (cx, mid)), "h": ((cx, mid), (x + wide, mid)),
            "i": ((x, y), (cx, mid)), "j": ((cx, y), (cx, mid)),
            "k": ((x + wide, y), (cx, mid)),
            "l": ((cx, mid), (x + wide, y + high)),
            "m": ((cx, mid), (cx, y + high)), "n": ((cx, mid),
                                                    (x, y + high))}
        on = self.lit(WHITE if self.contrast else color)
        for line in LINES.get(sign, ""):
            pygame.draw.line(surface, on, *ends[line], thick)

    def machine(self, surface, rect, text, lamps, keys) -> None:
        """lamps: (label, on). keys: rows of (label, key) or None. A label
        of one of the letters S H D C with a star is a suit.
        """
        rect = pygame.Rect(rect)
        self.body(surface, rect, PLASTIC, radius=22)
        window = pygame.Rect(rect.x + 40, rect.y + 24, rect.w - 80, 92)
        self.lens(surface, window)
        gap = window.w / 8
        for i, sign in enumerate(f"{text:<8}"[:8]):
            self.character(surface, round(window.x + gap * (i + 0.24)),
                           window.y + 22, sign)
        for i, (label, on) in enumerate(lamps):
            x = round(window.x + gap * (i + 0.5))
            self.lamp(surface, (x, window.bottom + 20), on, RED, 8)
            self.text(surface, label, (x, window.bottom + 42), 15,
                      WHITE if self.contrast else INK)
        top = window.bottom + (62 if lamps else 20)
        high = (rect.bottom - 18 - top) / len(keys)
        wide = (rect.w - 44) / len(keys[0])
        for r, row in enumerate(keys):
            for c, one in enumerate(row):
                if one is None:
                    continue
                label, code = one
                box = pygame.Rect(rect.x + 22 + c * wide + 4,
                                  top + r * high + 3, wide - 8, high - 11)
                suit = label[0] if label.endswith("*") else ""
                self.key(surface, box, "" if suit else label, code, KEYS,
                         INK, 17 if len(label) < 5 else 12)
                if suit:
                    self.pip(surface, suit, box.center, 9,
                             WHITE if self.contrast else
                             (255, 90, 90) if suit in "HD" else INK)

    def paper(self, surface, box, hand, at=-1, marked=(), wide=52,
              high=84, label="") -> None:
        """Real cards, as they lay beside the machine. None is a back."""
        box = pygame.Rect(box)
        if label:
            self.text(surface, label, (box.centerx, box.y - 16), 19)
        if not hand:
            return
        gap = min(wide + 6, (box.w - wide) / max(1, len(hand) - 1))
        left = box.x + (box.w - gap * (len(hand) - 1) - wide) / 2
        order = [i for i in range(len(hand)) if i != at]
        if 0 <= at < len(hand):
            order.append(at)
        for i in order:
            one = hand[i]
            up = 14 if one is not None and one in marked else 0
            spot = pygame.Rect(left + i * gap, box.y - up, wide, high)
            plain = self.contrast
            face = (BLACK if plain else (60, 84, 150) if one is None
                    else (242, 240, 232))
            pygame.draw.rect(surface, face, spot, border_radius=5)
            pygame.draw.rect(surface, YELLOW if i == at else
                             WHITE if plain or up else (90, 88, 84), spot,
                             5 if i == at else 2, border_radius=5)
            if isinstance(one, Card):
                ink = (WHITE if plain else (200, 20, 30)
                       if one.suit in "HD" else (14, 14, 18))
                image = self.font(23, True).render(rank_short(one.rank),
                                                   True, ink)
                surface.blit(image, (spot.x + 6, spot.y + 5))
                self.pip(surface, one.suit, (spot.x + 17, spot.y + 48), 9,
                         ink)
            if i == at:
                self.hot.append((spot, pygame.K_RETURN))
