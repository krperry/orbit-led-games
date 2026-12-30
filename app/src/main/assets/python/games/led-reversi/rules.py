"""The rules of Reversi, on a board of any even size.

All black pieces are one number and all white pieces another, with a bit for
each square. Each row has a bit more than squares, so lines never run on
into the next row. A square is the number of its bit.
"""
BLACK, WHITE = 1, -1
LETTERS = "abcdefghij"


class Shape:
    """The measures of a board."""

    def __init__(self, size: int = 8) -> None:
        self.size, self.wide = size, size + 1
        self.squares = [y * self.wide + x for y in range(size)
                        for x in range(size)]
        self.full = sum(1 << square for square in self.squares)
        self.ways = (1, self.wide, self.wide + 1, self.wide - 1)
        self.corners = [self.at(x, y) for x in (0, size - 1)
                        for y in (0, size - 1)]

    def at(self, x: int, y: int) -> int:
        return y * self.wide + x

    def spot(self, square: int) -> tuple[int, int]:
        """Column and row, from the corner of a1."""
        return square % self.wide, square // self.wide

    def name(self, square: int) -> str:
        x, y = self.spot(square)
        return f"{LETTERS[x]}{y + 1}"

    def square(self, name: str) -> int:
        return self.at(LETTERS.index(name[0]), int(name[1:]) - 1)

    def start(self, setup: str = "A") -> tuple[int, int]:
        """The four first pieces: crosswise (A), or side by side (B)."""
        low, high = self.size // 2 - 1, self.size // 2
        a, b, c, d = (1 << self.at(x, y) for y in (low, high)
                      for x in (low, high))
        return (b | c, a | d) if setup == "A" else (b | d, a | c)


SHAPES = {size: Shape(size) for size in (6, 8, 10)}


def spread(own: int, other: int, shape: Shape) -> int:
    """All squares where own may go, as bits."""
    found, runs = 0, shape.size - 3
    for way in shape.ways:
        x = other & (own << way)
        if x:
            for _ in range(runs):
                x |= other & (x << way)
            found |= x << way
        x = other & (own >> way)
        if x:
            for _ in range(runs):
                x |= other & (x >> way)
            found |= x >> way
    return found & shape.full & ~(own | other)


def turned(own: int, other: int, bit: int, shape: Shape) -> int:
    """The pieces that a new one turns, as bits."""
    found = 0
    for way in shape.ways:
        line, x = 0, (bit << way) & other
        while x:
            line |= x
            x <<= way
            if x & own:
                found |= line
                break
            x &= other
        line, x = 0, (bit >> way) & other
        while x:
            line |= x
            x >>= way
            if x & own:
                found |= line
                break
            x &= other
    return found


def bits(value: int) -> list[int]:
    """The squares of a number."""
    found = []
    while value:
        low = value & -value
        found.append(low.bit_length() - 1)
        value ^= low
    return found


class Position:
    def __init__(self, shape: Shape = SHAPES[8], setup: str = "A") -> None:
        self.shape = shape
        self.men = dict(zip((BLACK, WHITE), shape.start(setup)))
        self.side = BLACK

    def copy(self) -> "Position":
        new = Position(self.shape)
        new.men, new.side = dict(self.men), self.side
        return new

    @property
    def key(self) -> tuple:
        return self.men[BLACK], self.men[WHITE], self.side

    def moves(self, side: int = 0) -> list[int]:
        side = side or self.side
        return bits(spread(self.men[side], self.men[-side], self.shape))

    def flips(self, square: int) -> list[int]:
        """The pieces that turn if the side that moves goes there."""
        own, other = self.men[self.side], self.men[-self.side]
        if (own | other) >> square & 1 or square not in self.shape.squares:
            return []
        return bits(turned(own, other, 1 << square, self.shape))

    def play(self, square: int) -> list[int]:
        """Put a piece and turn the others. The other side is next, also if
        it cannot move."""
        flips = self.flips(square)
        assert flips
        change = sum(1 << s for s in flips)
        self.men[self.side] |= change | 1 << square
        self.men[-self.side] &= ~change
        self.side = -self.side
        return flips

    def over(self) -> bool:
        return not self.moves(1) and not self.moves(-1)

    def count(self, side: int) -> int:
        return self.men[side].bit_count()

    def at(self, square: int) -> int:
        """BLACK, WHITE or 0."""
        return (self.men[BLACK] >> square & 1) - (
            self.men[WHITE] >> square & 1)


def perft(p: Position, depth: int, passed: bool = False) -> int:
    """How many games of this length there are."""
    if depth == 0:
        return 1
    moves = p.moves()
    if not moves:
        if passed:
            return 1
        q = p.copy()
        q.side = -q.side
        return perft(q, depth - 1, True)
    total = 0
    for square in moves:
        q = p.copy()
        q.play(square)
        total += perft(q, depth - 1)
    return total
