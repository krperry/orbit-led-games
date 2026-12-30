"""The boards: their shapes, their names, and the ways that lights can jump.

Columns are letters and rows are numbers on every board. On a triangular
board each place touches six others, so its ways to jump are different ones.
This file knows nothing about sound or pictures.
"""
from dataclasses import dataclass, field

COLUMNS, ROWS = "ABCDEFGHIJ", "123456789"        # the most that a board has
Place = tuple[int, int]
STRAIGHT = {"up": (0, -1), "right": (1, 0), "down": (0, 1), "left": (-1, 0)}
WAYS = {"up": (0, -1), "up right": (1, -1), "right": (1, 0),
        "down right": (1, 1), "down": (0, 1), "down left": (-1, 1),
        "left": (-1, 0), "up left": (-1, -1)}
# Each row of a triangle is drawn half a place to the left of the one above.
SIX_WAYS = {"up right": (0, -1), "right": (1, 0), "down right": (1, 1),
            "down left": (0, 1), "left": (-1, 0), "up left": (-1, -1)}


def place_name(place: Place) -> str:
    return f"{COLUMNS[place[0]]}{ROWS[place[1]]}"


def place_of(name: str) -> Place:
    return COLUMNS.index(name[0]), ROWS.index(name[1])


@dataclass(frozen=True)
class Board:
    """A shape. In rows, o is a place."""
    name: str
    rows: tuple[str, ...]
    hole: str                            # the usual first hole
    corners: bool = False                # do lights usually jump across them?
    six: bool = False                    # is it a triangular board?
    never: str = ""                      # first holes without a solution
    places: tuple[Place, ...] = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "places", tuple(
            (x, y) for y, row in enumerate(self.rows)
            for x, mark in enumerate(row) if mark == "o"))

    @property
    def wide(self) -> int:
        return max(x for x, _ in self.places) + 1

    @property
    def high(self) -> int:
        return len(self.rows)

    def ways(self, corners: bool) -> dict[str, tuple[int, int]]:
        return SIX_WAYS if self.six else WAYS if corners else STRAIGHT

    def usual_hole(self, corners: bool) -> Place:
        """The usual one, or the nearest from which one light can be left."""
        x, y = place_of(self.hole)
        return min(self.first_holes(corners), key=lambda p: (
            (p[0] - x) ** 2 + (p[1] - y) ** 2, p))

    def first_holes(self, corners: bool) -> list[Place]:
        """Where the first hole can be, so that one light can be left."""
        never = [] if corners and not self.six else self.never.split()
        return [p for p in self.places if place_name(p) not in never]


def rectangle(wide: int, high: int, hole: str, **more) -> Board:
    return Board(f"{wide} by {high}", ("o" * wide,) * high, hole,
                 corners=True, **more)


def rows(text: str) -> tuple[str, ...]:
    return tuple(text.split("/"))


def triangle(side: int) -> tuple[str, ...]:
    return tuple("o" * n for n in range(1, side + 1))


ORIGINAL = rectangle(6, 5, "C3")
EIGHT_BY_SEVEN = rectangle(8, 7, "D4",
    never="C1 F1 A2 B2 D2 E2 G2 H2 A3 B3 D3 E3 G3 H3 C4 F4 A5 B5 "
          "D5 E5 G5 H5 A6 B6 D6 E6 G6 H6 C7 F7")
RECTANGLES = {board.name: board for board in (
    ORIGINAL, rectangle(7, 6, "D3"), EIGHT_BY_SEVEN,
    rectangle(9, 8, "E4"), rectangle(10, 9, "E5"))}
PLUS = Board("Plus", rows(
    "  ooo/  ooo/ooooooo/ooooooo/ooooooo/  ooo/  ooo"), "D4")
BIG_PLUS = Board("Big plus", rows(
    "   ooo/   ooo/   ooo/ooooooooo/ooooooooo/ooooooooo/   ooo/   ooo/   ooo"),
    "E5")
UNEVEN = Board("Uneven plus", rows(
    "   ooo/   ooo/   ooo/oooooooo/oooooooo/oooooooo/   ooo/   ooo"), "E5")
FRENCH = Board("French board", rows(
    "  ooo/ ooooo/ooooooo/ooooooo/ooooooo/ ooooo/  ooo"), "D3",
    never="D1 B2 C2 E2 F2 B3 C3 E3 F3 A4 D4 G4 B5 C5 E5 F5 B6 C6 "
          "E6 F6 D7")
DIAMOND = Board("Diamond", rows(
    "    o/   ooo/  ooooo/ ooooooo/ooooooooo/ ooooooo/  ooooo/   ooo/    o"),
    "E5", corners=True,
    never="E1 E2 C3 D3 F3 G3 C4 D4 E4 F4 G4 A5 B5 D5 E5 F5 H5 I5 "
          "C6 D6 E6 F6 G6 C7 D7 F7 G7 E8 E9")
TRIANGLE = Board("Triangle", triangle(5), "A1", six=True)
BIG_TRIANGLE = Board("Big triangle", triangle(7), "A2", six=True,
    never="A1 B3 A4 D4 C5 B6 E6 A7 D7 G7")
HEXAGON = Board("Hexagon", rows(
    "oooo/ooooo/oooooo/ooooooo/ oooooo/  ooooo/   oooo"), "C4", six=True,
    never="A1 D1 C2 B3 E3 A4 D4 G4 C5 F5 E6 D7 G7")
STAR = Board("Star", rows(" o/oooo/ ooo/ oooo/   o"), "B1",
             six=True, never="C3")
SHAPES = {board.name: board for board in (
    PLUS, BIG_PLUS, UNEVEN, FRENCH, DIAMOND, TRIANGLE, BIG_TRIANGLE, HEXAGON,
    STAR)}
