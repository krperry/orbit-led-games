"""The rules of chess. No sound, picture or keys here.

The board is a list of 120 places, ten in a row with a border, so a step
over the edge is seen at once. a1 is 21, h1 is 28 and a8 is 91. White men
are 1 to 6, black men -1 to -6: pawn, knight, bishop, rook, queen, king. A
move is a tuple (from, to, new piece or 0).
"""
import random

PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING = range(1, 7)
WHITE, BLACK = 1, -1
BORDER = 99
LETTERS = ".PNBRQK"
NAMES = ("", "pawn", "knight", "bishop", "rook", "queen", "king")
KNIGHTS = (21, 19, 12, 8, -8, -12, -19, -21)
SLANTS, LINES = (11, 9, -9, -11), (10, 1, -1, -10)
ALL = LINES + SLANTS
RIDES = {BISHOP: SLANTS, ROOK: LINES, QUEEN: ALL}
SQUARES = [r * 10 + f + 21 for r in range(8) for f in range(8)]
A1, E1, H1, A8, E8, H8 = 21, 25, 28, 91, 95, 98
RIGHTS = {E1: 3, H1: 1, A1: 2, E8: 12, H8: 4, A8: 8}  # K Q k q as bits
START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
_dice = random.Random(1977)
HASH = {(piece, square): _dice.getrandbits(62) for piece in range(-6, 7)
        for square in SQUARES}
SIDE = _dice.getrandbits(62)
CASTLES = [_dice.getrandbits(62) for _ in range(16)]
PASSING = [_dice.getrandbits(62) for _ in range(120)]


def square_of(name: str) -> int:
    return "abcdefgh".index(name[0].lower()) + 21 + 10 * (int(name[1]) - 1)


def name_of(square: int) -> str:
    return "abcdefgh"[square % 10 - 1] + str(square // 10 - 1)


def is_light(square: int) -> bool:
    return (square % 10 + square // 10) % 2 == 0


# ---- what a piece is worth on a square, for the computer -------------------
WORTH = (0, 100, 320, 330, 500, 900, 0)


def _tables() -> dict[int, list[int]]:
    """Made from simple ideas: the middle is good, pawns go forward, and
    the king hides in the opening."""
    made = {piece: [0] * 120 for piece in range(1, 8)}
    for square in SQUARES:
        file, rank = square % 10 - 1, square // 10 - 2
        middle = 3.5 - max(abs(file - 3.5), abs(rank - 3.5))     # 0 to 3
        inner = 3.5 - abs(file - 3.5)
        made[PAWN][square] = int(rank ** 2 * 1.6 + (
            inner * 5 * (rank in (2, 3, 4))) - 8 * (
                rank == 1 and file in (3, 4)))
        made[KNIGHT][square] = int(middle * 14 - 28 + 3 * (rank > 2))
        made[BISHOP][square] = int(middle * 7 - 10 - 6 * (rank == 0))
        made[ROOK][square] = (18 if rank == 6 else 0) + (
            6 if file in (3, 4) else 0)
        made[QUEEN][square] = int(middle * 4 - 6)
        made[KING][square] = int(-22 * rank - inner * 8 + 24 * (
            rank == 0 and file in (1, 6)) + 10 * (rank == 0 and file == 2))
        made[7][square] = int(middle * 16 - 24)      # the king at the end
    return made


TABLES = _tables()


def mirror(square: int) -> int:
    return (11 - square // 10) * 10 + square % 10


VALUE = {}
for _piece in range(1, 7):
    for _square in SQUARES:
        _worth = WORTH[_piece] + (TABLES[_piece][_square]
                                  if _piece != KING else 0)
        VALUE[_piece, _square] = _worth
        VALUE[-_piece, mirror(_square)] = -_worth


class Position:
    """The men, whose move it is, and everything the rules need."""

    def __init__(self, text: str = START) -> None:
        self.read(text)

    def read(self, text: str) -> None:
        """From the usual notation for positions (FEN)."""
        men, side, castles, passing, *more = text.split()
        self.b = [BORDER] * 120
        for square in SQUARES:
            self.b[square] = 0
        for r, row in enumerate(men.split("/")):
            square = A8 - 10 * r
            for letter in row:
                if letter.isdigit():
                    square += int(letter)
                else:
                    piece = LETTERS.index(letter.upper())
                    self.b[square] = piece if letter.isupper() else -piece
                    square += 1
        self.side = WHITE if side == "w" else BLACK
        self.castles = sum(1 << i for i, c in enumerate("KQkq")
                           if c in castles)
        self.passing = 0 if passing == "-" else square_of(passing)
        self.half, self.full = (int(x) for x in (more or ("0", "1")))
        self.kings = {side: self.b.index(KING * side)
                      for side in (WHITE, BLACK)}
        self.score = self.big = 0        # men on squares; pieces in all
        self.key = CASTLES[self.castles] ^ PASSING[self.passing]
        for square in SQUARES:
            if piece := self.b[square]:
                self.key ^= HASH[piece, square]
                self.score += VALUE[piece, square]
                if abs(piece) in (2, 3, 4, 5):
                    self.big += WORTH[abs(piece)]
        if self.side == BLACK:
            self.key ^= SIDE
        self.undo: list[tuple] = []

    def text(self) -> str:
        rows = []
        for r in range(8):
            row, empty = "", 0
            for f in range(8):
                piece = self.b[A8 - 10 * r + f]
                if not piece:
                    empty += 1
                    continue
                letter = LETTERS[abs(piece)]
                row += (str(empty) if empty else "") + (
                    letter if piece > 0 else letter.lower())
                empty = 0
            rows.append(row + (str(empty) if empty else ""))
        castles = "".join(c for i, c in enumerate("KQkq")
                          if self.castles >> i & 1)
        return " ".join((
            "/".join(rows), "w" if self.side == WHITE else "b",
            castles or "-", name_of(self.passing) if self.passing else "-",
            str(self.half), str(self.full)))

    # ---- moves -----------------------------------------------------------
    def attacked(self, square: int, by: int) -> bool:
        b = self.b
        for step in KNIGHTS:
            if b[square + step] == KNIGHT * by:
                return True
        if b[square - 9 * by] == by or b[square - 11 * by] == by:
            return True
        queen, king = QUEEN * by, KING * by
        for steps, rider in ((LINES, ROOK * by), (SLANTS, BISHOP * by)):
            for step in steps:
                at = square + step
                piece = b[at]
                if piece == king:
                    return True
                while piece == 0:
                    at += step
                    piece = b[at]
                if piece == rider or piece == queen:
                    return True
        return False

    def in_check(self, side: int = 0) -> bool:
        side = side or self.side
        return self.attacked(self.kings[side], -side)

    def tries(self, captures: bool = False) -> list[tuple]:
        """Moves that may still leave the own king in check."""
        b, side, found = self.b, self.side, []
        add = found.append
        for square in SQUARES:
            piece = b[square] * side
            if piece <= 0 or piece > 6:
                continue
            if piece == PAWN:
                step = 10 * side
                last = 9 if side == WHITE else 2
                to = square + step
                if b[to] == 0 and (not captures or to // 10 == last):
                    if to // 10 == last:
                        for new in (QUEEN, ROOK, BISHOP, KNIGHT):
                            add((square, to, new))
                    else:
                        add((square, to, 0))
                        if square // 10 == (3 if side == WHITE else 8) \
                                and b[to + step] == 0:
                            add((square, to + step, 0))
                for to in (square + step - 1, square + step + 1):
                    other = b[to]
                    if other != BORDER and other * side < 0:
                        if to // 10 == last:
                            for new in (QUEEN, ROOK, BISHOP, KNIGHT):
                                add((square, to, new))
                        else:
                            add((square, to, 0))
                    elif to == self.passing and to:
                        add((square, to, 0))
            elif piece == KNIGHT or piece == KING:
                for step in KNIGHTS if piece == KNIGHT else ALL:
                    other = b[square + step]
                    if other != BORDER and (other * side < 0 or (
                            other == 0 and not captures)):
                        add((square, square + step, 0))
            else:
                for step in RIDES[piece]:
                    to = square + step
                    while (other := b[to]) == 0:
                        if not captures:
                            add((square, to, 0))
                        to += step
                    if other != BORDER and other * side < 0:
                        add((square, to, 0))
        if not captures:
            self.add_castles(add)
        return found

    def add_castles(self, add) -> None:
        """The way must be free, and the king may not come out of check, go
        over or land on an attacked square."""
        b, side = self.b, self.side
        king = E1 if side == WHITE else E8
        rights = self.castles if side == WHITE else self.castles >> 2
        if not rights & 3 or self.attacked(king, -side):
            return
        if rights & 1 and b[king + 1] == b[king + 2] == 0 \
                and not self.attacked(king + 1, -side):
            add((king, king + 2, 0))
        if rights & 2 and b[king - 1] == b[king - 2] == b[king - 3] == 0 \
                and not self.attacked(king - 1, -side):
            add((king, king - 2, 0))

    def make(self, move: tuple) -> bool:
        """Do it. False if it leaves the king in check: then undo it."""
        start, to, new = move
        b, side = self.b, self.side
        piece, taken = b[start], b[to]
        self.undo.append((move, piece, taken, self.castles, self.passing,
                          self.half, self.key, self.score, self.big))
        key = self.key ^ HASH[piece, start] ^ SIDE ^ PASSING[self.passing]
        score = self.score - VALUE[piece, start]
        kind, passing = piece * side, 0
        self.half += 1
        if taken:
            key ^= HASH[taken, to]
            score -= VALUE[taken, to]
            self.half = 0
            if abs(taken) != PAWN:
                self.big -= WORTH[abs(taken)]
        b[start] = 0
        if kind == PAWN:
            self.half = 0
            if to == self.passing:
                other = to - 10 * side
                key ^= HASH[-side, other]
                score -= VALUE[-side, other]
                b[other] = 0
            elif abs(to - start) == 20:
                middle = (start + to) // 2
                # only if a pawn stands ready to take it
                if b[to - 1] == -side or b[to + 1] == -side:
                    passing = middle
            if new:
                piece = new * side
                self.big += WORTH[new]
        elif kind == KING:
            self.kings[side] = to
            if abs(to - start) == 2:
                rook = to + 1 if to > start else to - 2
                over = (start + to) // 2
                b[rook], b[over] = 0, ROOK * side
                key ^= HASH[ROOK * side, rook] ^ HASH[ROOK * side, over]
                score += VALUE[ROOK * side, over] - VALUE[ROOK * side, rook]
        b[to] = piece
        key ^= HASH[piece, to] ^ PASSING[passing]
        score += VALUE[piece, to]
        if self.castles and (start in RIGHTS or to in RIGHTS):
            key ^= CASTLES[self.castles]
            self.castles &= ~(RIGHTS.get(start, 0) | RIGHTS.get(to, 0))
            key ^= CASTLES[self.castles]
        self.key, self.score, self.passing = key, score, passing
        self.side = -side
        if side == BLACK:
            self.full += 1
        return not self.attacked(self.kings[side], -side)

    def unmake(self) -> None:
        (move, piece, taken, self.castles, self.passing, self.half, self.key,
         self.score, self.big) = self.undo.pop()
        start, to, _ = move
        b, side = self.b, -self.side
        self.side = side
        if side == BLACK:
            self.full -= 1
        b[start], b[to] = piece, taken
        kind = piece * side
        if kind == KING:
            self.kings[side] = start
            if abs(to - start) == 2:
                rook = to + 1 if to > start else to - 2
                b[rook], b[(start + to) // 2] = ROOK * side, 0
        elif kind == PAWN and to == self.passing and not taken:
            b[to - 10 * side] = -side

    def moves(self) -> list[tuple]:
        """All legal moves."""
        found = []
        for move in self.tries():
            if self.make(move):
                found.append(move)
            self.unmake()
        return found

    # ---- the end ---------------------------------------------------------
    def too_few(self) -> bool:
        """Can nobody mate any more? Kings alone, with one knight or bishop,
        or with bishops on squares of one colour."""
        men = [(abs(self.b[s]), s) for s in SQUARES
               if self.b[s] and abs(self.b[s]) != KING]
        if any(kind in (PAWN, ROOK, QUEEN) for kind, _ in men):
            return False
        if len(men) < 2:
            return True
        return all(kind == BISHOP for kind, _ in men) and len(
            {is_light(square) for _, square in men}) == 1

    def alone(self, side: int) -> bool:
        """Has this side only its king?"""
        return not any(self.b[s] * side in range(1, 6) for s in SQUARES)

    # ---- notation --------------------------------------------------------
    def san(self, move: tuple) -> str:
        """The usual short notation, such as Nf3 or exd5."""
        start, to, new = move
        kind = abs(self.b[start])
        legal = self.moves()
        if kind == KING and abs(to - start) == 2:
            text = "O-O" if to > start else "O-O-O"
        else:
            takes = "x" if self.b[to] or (
                kind == PAWN and start % 10 != to % 10) else ""
            if kind == PAWN:
                text = name_of(start)[0] if takes else ""
            else:
                text = LETTERS[kind]
                others = [m[0] for m in legal if m[1] == to and m[0] != start
                          and self.b[m[0]] == self.b[start]]
                if others:
                    same_file = any(s % 10 == start % 10 for s in others)
                    same_rank = any(s // 10 == start // 10 for s in others)
                    name = name_of(start)
                    text += name if same_file and same_rank else \
                        name[1] if same_file else name[0]
            text += takes + name_of(to) + (f"={LETTERS[new]}" if new else "")
        self.make(move)
        if self.in_check():
            text += "+" if self.moves() else "#"
        self.unmake()
        return text


def perft(position: Position, depth: int) -> int:
    """Count all ways to move, to compare with numbers that are known."""
    if depth == 0:
        return 1
    total = 0
    for move in position.tries():
        if position.make(move):
            total += perft(position, depth - 1)
        position.unmake()
    return total
