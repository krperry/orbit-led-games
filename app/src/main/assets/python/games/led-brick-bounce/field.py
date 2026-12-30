"""How a ball flies between bricks, one small step at a time.

Columns go from left to right and rows from the top down. The ball always
stands in one square, so it can never jump over a brick. In each step it
first goes sideways and then up or down; that order also decides which brick
is hit first in a corner.
"""
import random

STEEL = -1                               # a brick that nothing breaks


class Ball:
    """slant is how many columns it goes in two rows: -2 to 2."""

    def __init__(self, x: int, y: int, slant: int, down: bool) -> None:
        self.x, self.y, self.slant, self.down = x, y, slant, down
        self.rest = 0                    # half columns that wait
        self.goal = -1                   # where it will land, once told

    def copy(self) -> "Ball":
        new = Ball(self.x, self.y, self.slant, self.down)
        new.rest = self.rest
        return new


class Field:
    def __init__(self, columns: int, rows: int) -> None:
        self.columns, self.rows = columns, rows      # the last is the paddle's
        self.bricks: dict[tuple[int, int], int] = {}

    def strike(self, place: tuple[int, int]) -> tuple:
        """A brick is hit. Harder ones need more than one hit."""
        left = self.bricks[place]
        if left == STEEL:
            return "steel", *place
        if left > 1:
            self.bricks[place] = left - 1
            return "crack", *place
        del self.bricks[place]
        return "brick", *place

    def advance(self, ball: Ball) -> list[tuple]:
        """One row farther. Tells what happened on the way."""
        found = []
        ball.rest += abs(ball.slant)
        if ball.rest >= 2:
            ball.rest -= 2
            to = ball.x + (1 if ball.slant > 0 else -1)
            if not 0 <= to < self.columns:
                ball.slant = -ball.slant
                to = ball.x + (1 if ball.slant > 0 else -1)
                found.append(("side", ball.x, ball.y))
            if (to, ball.y) in self.bricks:
                found.append(self.strike((to, ball.y)))
                ball.slant = -ball.slant
            else:
                ball.x = to
        to = ball.y + (1 if ball.down else -1)
        if to < 0:
            ball.down = True
            found.append(("top", ball.x, 0))
            to = ball.y + 1
        if (ball.x, to) in self.bricks:
            found.append(self.strike((ball.x, to)))
            ball.down = not ball.down
        elif to == self.rows - 1:
            found.append(("paddle", ball.x, to))
        else:
            ball.y = to
        return found

    def landing(self, ball: Ball, most: int = 400) -> tuple[int, int]:
        """(the column where it comes down, after how many steps), if
        nothing else moves. (-1, most) if that takes too long."""
        copy = Field(self.columns, self.rows)
        copy.bricks = dict(self.bricks)
        ball = ball.copy()
        for step in range(1, most):
            for kind, x, _ in copy.advance(ball):
                if kind == "paddle":
                    return x, step
        return -1, most


# ---- walls -----------------------------------------------------------------
def wall(seed: int, stage: int, columns: int, top: int, rows: int,
         kind: str = "plain") -> dict[tuple[int, int], int]:
    """A pattern by chance, the same on the left and on the right.

    kind is plain, hard (some need two hits) or steel (some never break).
    """
    dice = random.Random(f"{seed} {stage}")
    half = (columns + 1) // 2
    while True:
        bricks = {}
        for r in range(rows):
            share = dice.choice((0.35, 0.6, 0.8, 1.0))
            for c in range(half):
                if dice.random() < share:
                    hits = 2 if kind != "plain" and dice.random() < min(
                        0.6, 0.15 + stage * 0.08) else 1
                    for column in {c, columns - 1 - c}:
                        bricks[column, top + r] = hits
        if columns * rows * 2 <= len(bricks) * 5 <= columns * rows * 4:
            break
    if kind == "steel":                  # at most two pairs, not together
        for r in dice.sample(range(rows), 1 + (stage > 2)):
            c = dice.randrange(1, half - 1)
            for column in (c, columns - 1 - c):
                bricks[column, top + r] = STEEL
    return bricks
