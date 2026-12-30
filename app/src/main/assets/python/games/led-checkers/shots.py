"""Positions with one move that wins two men or more, and how to check it.

They come from games that the program played against itself.
"""
from rules import KING, Position

DEEP = 4                                 # moves after the first one


def count(p: Position, side: int) -> int:
    """Men minus the men of the other side. A king counts as one and a
    half, so all is doubled."""
    return sum((3 if abs(piece) == KING else 2) * (1 if piece * side > 0
                                                   else -1)
               for piece in p.cells if piece)


def best_line(p: Position, depth: int, low=-999, high=999) -> tuple:
    """(worth for the side that moves, the moves that lead there). All
    moves are tried, and jumps are followed to the end."""
    jumps = p.jumps()
    if depth <= 0 and not jumps:
        return count(p, p.side), ()
    moves = jumps or p.moves()
    if not moves:
        return -500, ()
    best, line = -999, ()
    for move in moves:
        p.make(move)
        score, rest = best_line(p, depth - 1, -high, -low)
        p.unmake()
        if -score > best:
            best, line = -score, (move, *rest)
            low = max(low, best)
            if low >= high:
                break
    return best, line


def shot(p: Position) -> tuple | None:
    """The one move that wins two men, or None. No other move wins more
    than half a man."""
    now, found = count(p, p.side), None
    for move in p.moves():
        p.make(move)
        score = -best_line(p, DEEP)[0]
        p.unmake()
        if score >= now + 4:
            if found:
                return None
            found = move
        elif score > now + 1:
            return None
    return found


SHOTS = [
    "B:WK2:BK15,K29,K32",
    "W:WK18:BK21",
    "B:W10,12,19,21,23,27:B3,11,16,20,22",
    "W:W13,15,21,22,25:B6,8,14,18,19,K32",
    "W:WK7,K19:BK31",
    "B:W12,21:B4,10,23,K32",
    "W:WK1,K4,K6,K7:BK12,K18",
    "B:WK13:B8,K10,K15,K19",
    "B:W19,22,23,24,25,26,27,29,30:B1,2,3,4,5,10,11,12,13,21",
    "W:WK4,K8,K19:BK31",
    "W:WK1,14,17,22,K26,28,30:B5,27,K29,K32",
    "W:WK2,K10,K11,12,28,29:BK13,20",
    "W:WK2,K5,K15,16,K27:BK14",
    "W:WK2,K12,K17,24:BK13",
    "B:WK4:B14,K15,17,K19,K30",
    "B:WK19:B17,K27,K28,K30",
    "B:WK12:BK4,K15",
    "B:WK4:BK9,K15,K26",
    "B:WK20:BK10,K15,K31",
    "B:WK2:BK4,K15,K18",
    "W:WK2,K13,K14:BK3",
    "B:WK21:BK19,K20,K26",
    "B:WK8,15,19,21,25,26:B6,10,12,13,K27",
    "B:WK13,K20:BK14,K15",
    "B:WK13:B4,K10,K23,K30",
    "B:WK2:BK14,K19",
    "B:WK20:BK11,K31",
    "B:W9,15,18,21,22,24:B8,11,13,20,K27",
    "B:WK11:BK19,K23,27",
    "B:WK14:BK2,12,K15,K23,K30",
]
