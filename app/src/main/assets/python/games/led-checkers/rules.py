"""The rules of English checkers, and of international draughts.

Both have their own Rules. BLACK starts on the low numbers and moves to the
high ones, WHITE the other way. A square is a number from 0 here; people
count from 1. A man is +1 or -1, a king +2 or -2.

A move is (path, taken): all squares where the man stands, and the squares
of the men that it takes. Taken men leave the board at the end of the move.
"""
from typing import NamedTuple

BLACK, WHITE = 1, -1
MAN, KING = 1, 2


class Rules(NamedTuple):
    name: str
    size: int                            # squares in a row
    men: int                             # of each side
    first: int                           # who begins
    backward: bool                       # men also take backward
    flying: bool                         # kings go any distance
    most: bool                           # you must take as many as you can
    quiet: int                           # moves of each side until a draw
    number: int                          # in PDN files


ENGLISH = Rules("checkers", 8, 12, BLACK, False, False, False, 40, 21)
INTERNATIONAL = Rules("draughts", 10, 20, WHITE, True, True, True, 25, 20)


def place(square: int, size: int) -> tuple[int, int]:
    """Row and column, from the corner of the low numbers."""
    row, i = divmod(square, size // 2)
    return row, 2 * i + (row % 2 == 0)


def rays_of(size: int) -> list[list[list[int]]]:
    """All squares from each square in four directions; the first two go to
    the high numbers, as the black men do."""
    found = []
    for square in range(size * size // 2):
        row, column = place(square, size)
        lines = []
        for down, right in ((1, -1), (1, 1), (-1, -1), (-1, 1)):
            line, r, c = [], row + down, column + right
            while 0 <= r < size and 0 <= c < size:
                line.append((r * size + c) // 2)
                r, c = r + down, c + right
            lines.append(line)
        found.append(lines)
    return found


RAYS = {size: rays_of(size) for size in (8, 10)}


class Position:
    def __init__(self, rules: Rules = ENGLISH, cells=None, side=0) -> None:
        self.rules = rules
        self.rays = RAYS[rules.size]
        self.count = len(self.rays)
        gap = self.count - 2 * rules.men
        self.cells = list(cells) if cells else (
            [BLACK] * rules.men + [0] * gap + [WHITE] * rules.men)
        self.side = side or rules.first
        self.undo: list[tuple] = []

    def copy(self) -> "Position":
        return Position(self.rules, self.cells, self.side)

    @property
    def key(self) -> tuple:
        return (self.side, *self.cells)

    def crowns(self, square: int, side: int) -> bool:
        half = self.rules.size // 2
        return square >= self.count - half if side == BLACK else \
            square < half

    # ---- moves -----------------------------------------------------------
    def jumps(self) -> list[tuple]:
        """All ways to take, each to its end."""
        cells, side, rays = self.cells, self.side, self.rays
        rules, found = self.rules, []

        def go(square, king, path, taken):
            more = False
            lines = rays[square]
            if not king and not rules.backward:
                lines = lines[:2] if side == BLACK else lines[2:]
            for line in lines:
                if king and rules.flying:
                    i = 0
                    while i < len(line) and not cells[line[i]]:
                        i += 1
                    end = len(line)
                else:
                    i, end = 0, 2
                if i + 1 >= len(line) or cells[line[i]] * side >= 0 \
                        or line[i] in taken:
                    continue
                for to in line[i + 1:end]:
                    if cells[to]:
                        break
                    more = True
                    go(to, king, (*path, to), (*taken, line[i]))
            if not more and taken:
                found.append((path, taken))

        for square in range(self.count):
            piece = cells[square]
            if piece * side > 0:
                cells[square] = 0        # it may come back to its place
                go(square, abs(piece) == KING, (square,), ())
                cells[square] = piece
        if rules.most and len(found) > 1:
            best = max(len(taken) for _, taken in found)
            found = [move for move in found if len(move[1]) == best]
        return found

    def moves(self) -> list[tuple]:
        """All legal moves. Whoever can take must take."""
        jumps = self.jumps()
        if jumps:
            return jumps
        cells, side, found = self.cells, self.side, []
        for square in range(self.count):
            piece = cells[square]
            if piece * side <= 0:
                continue
            lines = self.rays[square]
            king = abs(piece) == KING
            if not king:
                lines = lines[:2] if side == BLACK else lines[2:]
            far = self.rules.size if king and self.rules.flying else 1
            for line in lines:
                for to in line[:far]:
                    if cells[to]:
                        break
                    found.append(((square, to), ()))
        return found

    def make(self, move: tuple) -> None:
        path, taken = move
        cells = self.cells
        start, end = path[0], path[-1]
        piece = cells[start]
        self.undo.append((move, piece, [cells[s] for s in taken]))
        cells[start] = 0
        for square in taken:
            cells[square] = 0
        if abs(piece) == MAN and self.crowns(end, self.side):
            piece *= KING
        cells[end] = piece
        self.side = -self.side

    def unmake(self) -> None:
        (path, taken), piece, men = self.undo.pop()
        self.side = -self.side
        self.cells[path[-1]] = 0
        self.cells[path[0]] = piece
        for square, man in zip(taken, men):
            self.cells[square] = man

    # ---- counting and writing --------------------------------------------
    def men(self, side: int, kind: int = 0) -> list[int]:
        """The squares of a side, of men, kings or both."""
        return [s for s, piece in enumerate(self.cells)
                if piece * side > 0 and kind in (0, abs(piece))]

    def write(self, move: tuple) -> str:
        """11-15, 15x24, or 1x10x19 if the ends could mean two jumps."""
        path, taken = move
        if not taken:
            return f"{path[0] + 1}-{path[-1] + 1}"
        twins = [m for m in self.moves()
                 if (m[0][0], m[0][-1]) == (path[0], path[-1])]
        if path[0] != path[-1] and len({
                tuple(sorted(m[1])) for m in twins}) == 1:
            path = (path[0], path[-1])
        return "x".join(str(square + 1) for square in path)

    def text(self) -> str:
        """The position as PDN files write it."""
        parts = []
        for side, letter in ((WHITE, "W"), (BLACK, "B")):
            men = [("K" if abs(self.cells[s]) == KING else "") + str(s + 1)
                   for s in self.men(side)]
            parts.append(letter + ",".join(men))
        return ":".join(["W" if self.side == WHITE else "B", *parts])


def read(text: str, rules: Rules = ENGLISH) -> Position:
    """A position from a text such as B:W18,K22:B1,2."""
    turn, *parts = text.split(":")
    cells = [0] * (rules.size ** 2 // 2)
    for part in parts:
        side = WHITE if part[0] == "W" else BLACK
        for name in filter(None, part[1:].split(",")):
            king = name.startswith("K")
            cells[int(name.lstrip("K")) - 1] = side * (1 + king)
    return Position(rules, cells, WHITE if turn == "W" else BLACK)


def different(moves: list[tuple]) -> int:
    """Two ways that take the same men and end at the same square count as
    one move."""
    return len({(p[0], p[-1], tuple(sorted(t))) for p, t in moves})


def perft(p: Position, depth: int) -> int:
    """How many games of this length there are."""
    moves = p.moves()
    if depth == 1:
        return different(moves)
    total, seen = 0, set()
    for path, taken in moves:
        name = (path[0], path[-1], tuple(sorted(taken)))
        if name in seen:
            continue
        seen.add(name)
        p.make((path, taken))
        total += perft(p, depth - 1)
        p.unmake()
    return total
