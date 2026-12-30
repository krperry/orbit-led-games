"""Draws LED Memory Match: the black pyramid, and boards with shapes."""
import math

import pygame

import classic
from cards import CardPanel
from device import CYAN, GREEN
from panel import BLACK, RED, WHITE, YELLOW


def star(points=5, inner=0.42, turn=-90.0):
    return [(math.cos(a) * r, math.sin(a) * r) for i in range(points * 2)
            for a in [math.radians(turn + i * 180 / points)]
            for r in [1 if i % 2 == 0 else inner]]


def round_(count=28, r=1.0, dx=0.0, dy=0.0):
    return [(dx + r * math.cos(math.tau * i / count),
             dy + r * math.sin(math.tau * i / count)) for i in range(count)]


# Each shape is a list of outlines from -1 to 1. One that starts with None is
# cut out of those before it.
SHAPES = {
    "circle": [round_()],
    "ring": [round_(), [None, *round_(r=0.55)]],
    "square": [[(-.8, -.8), (.8, -.8), (.8, .8), (-.8, .8)]],
    "triangle": [[(0, -.9), (.95, .8), (-.95, .8)]],
    "star": [star()],
    "sun": [star(12, 0.6)],
    "cross": [[(-.3, -.9), (.3, -.9), (.3, -.3), (.9, -.3), (.9, .3),
               (.3, .3), (.3, .9), (-.3, .9), (-.3, .3), (-.9, .3),
               (-.9, -.3), (-.3, -.3)]],
    "heart": [round_(r=.5, dx=-.45, dy=-.35), round_(r=.5, dx=.45, dy=-.35),
              [(-.9, -.12), (.9, -.12), (0, .95)]],
    "moon": [round_(), [None, *round_(r=.85, dx=.5, dy=-.2)]],
    "arrow": [[(-.95, -.28), (.1, -.28), (.1, -.8), (.95, 0), (.1, .8),
               (.1, .28), (-.95, .28)]],
    "house": [[(0, -.95), (.95, -.1), (-.95, -.1)],
              [(-.7, -.1), (.7, -.1), (.7, .9), (-.7, .9)],
              [None, (-.2, .3), (.2, .3), (.2, .9), (-.2, .9)]],
    "tree": [[(0, -.95), (.8, .4), (-.8, .4)],
             [(-.2, .4), (.2, .4), (.2, .95), (-.2, .95)]],
    "boat": [[(-.95, .3), (.95, .3), (.6, .85), (-.6, .85)],
             [(-.05, -.95), (.7, .15), (-.05, .15)],
             [(-.2, -.7), (-.2, .15), (-.75, .15)]],
    "cup": [[(-.8, -.6), (.5, -.6), (.35, .8), (-.65, .8)],
            round_(r=.38, dx=.55, dy=-.05),
            [None, *round_(r=.18, dx=.58, dy=-.05)]],
    "key": [round_(r=.45, dx=-.5), [None, *round_(r=.2, dx=-.5)],
            [(-.1, -.12), (.95, -.12), (.95, .5), (.7, .5), (.7, .12),
             (.45, .12), (.45, .4), (.22, .4), (.22, .12), (-.1, .12)]],
    "fish": [[(x * .7 - .2, y * .55) for x, y in round_()],
             [(.35, 0), (.95, -.6), (.95, .6)],
             [None, *round_(r=.1, dx=-.55, dy=-.15)]],
    "flag": [[(-.7, -.95), (-.52, -.95), (-.52, .95), (-.7, .95)],
             [(-.52, -.9), (.85, -.45), (-.52, 0)]],
    "bell": [[(-.2, -.9), (.2, -.9), (.55, -.3), (.6, .35), (.9, .6),
              (-.9, .6), (-.6, .35), (-.55, -.3)],
             round_(r=.2, dy=.75)]}


class Word(str):
    """A panel that shows a word, and not the shape with this name."""


class Board(CardPanel):
    CASE, TRIM = (36, 28, 66), (170, 150, 240)

    # ---- the original ----------------------------------------------------
    def pyramid(self, surface, game, cursor, blink, kind, words) -> None:
        """A black pyramid from above, with the screen deep in its middle.
        The green player sits at the top and the red one at the bottom.
        """
        line = WHITE if self.contrast else (92, 92, 104)
        outer = pygame.Rect(300, 134, 600, 546)
        pygame.draw.rect(surface, BLACK if self.contrast else (24, 24, 28),
                         outer)
        inner = pygame.Rect(418, 206, 364, 402)
        pygame.draw.rect(surface, BLACK if self.contrast else (12, 12, 15),
                         inner)
        for box in (outer, inner):
            pygame.draw.rect(surface, line, box, 3)
        for a, b in ((outer.topleft, inner.topleft),
                     (outer.topright, inner.topright),
                     (outer.bottomleft, inner.bottomleft),
                     (outer.bottomright, inner.bottomright)):
            pygame.draw.line(surface, line, a, b, 3)
        self.panel_keys(surface, 636, False)
        self.panel_keys(surface, 150, True)
        left, top, dx, dy = 455, 256, 58, 60
        for name, (row, column) in zip("1234", ((0, 0), (0, 5), (5, 0),
                                                (5, 5))):
            if kind == name:
                self.segments_at(surface, (left + column * dx,
                                           top + row * dy), name, 13, CYAN)
        for place in game.places:
            x, y = left + place[1] * dx, top + place[0] * dy
            owner = game.owner.get(place)
            if place in game.open:
                owner = game.actor
            if owner == classic.RED:
                self.light(surface, (x, y), "square", RED, 15)
            elif owner == classic.GREEN:
                self.light(surface, (x, y), "frame", GREEN, 20)
            else:
                pygame.draw.rect(surface, (110, 110, 110) if self.contrast
                                 else (30, 32, 38), (x - 17, y - 17, 34, 34),
                                 1)
            if place == cursor and blink:
                mine = RED if game.actor == classic.RED else GREEN
                pygame.draw.rect(surface, YELLOW if self.contrast else mine,
                                 (x - 25, y - 25, 50, 50), 4)
        for i, (place, word) in enumerate(words.items()):
            self.text(surface, f"{'ABCDEF'[place[1]]} {place[0] + 1}",
                      (1030, 320 + i * 110), 24)
            self.text(surface, word, (1030, 358 + i * 110), 38, self.lit(
                RED if game.actor == classic.RED else GREEN))
        if game.state != classic.READY:  # the bars show whose turn it is
            red = game.actor == classic.RED
            for i in range(6):
                for j in range(3):
                    y = 592 + j * 5 if red else 212 + j * 5
                    pygame.draw.rect(surface, self.lit(RED if red else
                                                       GREEN), (
                        left - 18 + i * dx, y, 36, 3))
        self.text(surface, "RED", (240, 650), 24)
        self.text(surface, str(game.points(classic.RED)), (240, 610), 34,
                  self.lit(RED))
        self.text(surface, "GREEN", (240, 166), 24)
        self.text(surface, str(game.points(classic.GREEN)), (240, 206), 34,
                  self.lit(GREEN))

    def panel_keys(self, surface, y, top) -> None:
        """Each player has four arrows and START/SET."""
        for i, (label, key) in enumerate((
                ("<", pygame.K_LEFT), ("^", pygame.K_UP),
                ("v", pygame.K_DOWN), (">", pygame.K_RIGHT))):
            x = (650 if top else 400) + i * 40
            self.key(surface, (x, y, 34, 26), label, key, size=16)
        self.key(surface, (430 if top else 700, y, 110, 26), "START/SET",
                 pygame.K_RETURN, (200, 60, 50) if not top else (60, 160, 90),
                 WHITE, 15)

    # ---- other boards ----------------------------------------------------
    def shape(self, surface, name, center, size, color) -> None:
        image = pygame.Surface((size * 2 + 4, size * 2 + 4), pygame.SRCALPHA)
        for outline in SHAPES[name]:
            cut = outline[0] is None
            pygame.draw.polygon(
                image, (0, 0, 0, 0) if cut else color,
                [(size + 2 + x * size, size + 2 + y * size)
                 for x, y in outline[cut:]])
        surface.blit(image, image.get_rect(center=center))

    def board(self, surface, game, faces, cursor) -> None:
        rows = max(p[0] for p in game.places) + 1
        columns = max(p[1] for p in game.places) + 1
        size = min(118, 520 // rows)
        left, top = 600 - columns * size // 2, 420 - rows * size // 2
        for i in range(columns):
            self.text(surface, "ABCDEF"[i], (left + i * size + size // 2,
                                             top - 14), 20)
        for i in range(rows):
            self.text(surface, str(i + 1), (left - 20,
                                            top + i * size + size // 2), 20)
        for place in game.places:
            box = pygame.Rect(left + place[1] * size + 4,
                              top + place[0] * size + 4, size - 8, size - 8)
            gone = place in game.owner
            pygame.draw.rect(surface, BLACK if gone else (38, 42, 66), box,
                             border_radius=8)
            if place == cursor:
                pygame.draw.rect(surface, YELLOW, box, 6, border_radius=8)
            elif not gone:
                pygame.draw.rect(surface, (110, 120, 170), box, 2,
                                 border_radius=8)
            if place in faces:
                self.face(surface, faces[place], box, gone)

    def face(self, surface, what, box, gone) -> None:
        color = (70, 74, 90) if gone else self.lit(
            WHITE if self.contrast else CYAN)
        if isinstance(what, Word):
            self.text(surface, what, box.center, box.w // 5, color)
        elif isinstance(what, str):
            self.shape(surface, what, box.center, box.w * 32 // 100, color)
        elif isinstance(what, int):      # a sound has a note as its sign
            if not gone:
                self.text(surface, "SOUND", box.center, box.w // 5, color)
        else:
            self.card(surface, box.inflate(-14, -14), what, dim=gone)


def draw_icon(big: pygame.Surface) -> None:
    pygame.draw.rect(big, (58, 46, 110), (0, 0, 1024, 1024),
                     border_radius=180)
    pygame.draw.rect(big, BLACK, (90, 90, 844, 844), border_radius=80)
    board = Board()
    for x, y, color in ((330, 330, RED), (694, 330, CYAN), (330, 694, CYAN),
                        (694, 694, RED)):
        board.shape(big, "star" if color == RED else "moon", (x, y), 130,
                    color)
