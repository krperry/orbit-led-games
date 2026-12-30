"""The rules of the peg game of lights, on any board.

The original is Grandstand's Electronic Solitaire: 29 of 30 lights are on. A
light jumps over a neighbour into a hole, and the neighbour goes out. Without
other settings PegGame is that game. The extended games give it other boards.
This file knows nothing about sound or pictures.
"""
import random

from boards import COLUMNS, ORIGINAL, ROWS, Board, Place, place_name
from engine import TICK
from players import OVER, Turns
from solver import Solver

AMATEUR, PROFESSIONAL, NO_CLOCK = "amateur", "professional", "off"
UNITS = {AMATEUR: 8.0, PROFESSIONAL: 4.0, NO_CLOCK: 0.0}
MOST_TIME = 99
__all__ = ["COLUMNS", "ROWS", "place_name", "PegGame", "everywhere"]


def everywhere() -> list[Place]:
    """The places of the original."""
    return list(ORIGINAL.places)


class PegGame(Turns):
    """States: play, jump while a light moves, and over.

    limit is a time in seconds and takes the place of the clock. With undo a
    game without a jump left is not over, as the player can go back.
    """

    def __init__(self, seed: int = 0, clock: str = AMATEUR,
                 board: Board = ORIGINAL, corners: bool = True,
                 limit: int = 0, undo: bool = False,
                 hole: Place | None = None) -> None:
        super().__init__(0.4)
        self.board, self.corners, self.can_undo = board, corners, undo
        self.places = set(board.places)
        self.directions = board.ways(corners)
        self.hole = hole or random.Random(seed).choice(
            board.first_holes(corners))
        self.unit, self.most = ((1.0, limit) if limit else
                                (UNITS[clock], MOST_TIME))
        self.time, self.passed = 0, 0.0
        self.helped = False              # by undo or a hint
        self.set_up()

    def set_up(self) -> None:
        self.dots = self.places - {self.hole}
        self.column: int | None = None
        self.row: int | None = None
        self.jump: tuple[Place, Place, Place] | None = None
        self.last: tuple | None = None
        self.past: list[tuple] = []      # the jumps that were made
        self.stuck = False

    @property
    def jumps(self) -> int:
        return len(self.past)

    @property
    def chosen(self) -> Place | None:
        if self.column is None or self.row is None:
            return None
        return self.column, self.row

    def after(self, place: Place, way: str, steps: int = 1) -> Place:
        dx, dy = self.directions[way]
        return place[0] + dx * steps, place[1] + dy * steps

    def ways(self, place: Place) -> list[str]:
        """Where this light can jump."""
        return [way for way in self.directions if place in self.dots
                and self.after(place, way) in self.dots
                and self.after(place, way, 2) in self.places - self.dots]

    def all_moves(self) -> dict[Place, list[str]]:
        return {place: ways for place in self.board.places
                if (ways := self.ways(place))}

    # ---- the buttons -----------------------------------------------------
    def letter(self, column: int) -> None:
        self.pick(column, self.row if self.chosen is None else None)

    def number(self, row: int) -> None:
        self.pick(self.column if self.chosen is None else None, row)

    def pick(self, column: int | None, row: int | None) -> None:
        if self.state != "play":
            return
        self.column, self.row = column, row
        place = self.chosen
        if place is None:
            self.tell("half", column, row)
        elif place in self.dots:
            self.tell("chosen", place)
        else:
            self.column = self.row = None
            self.tell("error", "hole" if place in self.places
                      else "outside", place)

    def go(self, way: str) -> bool:
        place = self.chosen
        if self.state != "play" or place is None:
            self.tell("error", "choose first", None)
            return False
        if way not in self.ways(place):
            self.tell("error", "no jump" if way in self.directions
                      else "no such way", place)
            return False
        self.jump = place, self.after(place, way), self.after(place, way, 2)
        self.state = "jump"
        self.later()
        return True

    # ---- help ------------------------------------------------------------
    def undo(self) -> None:
        if self.state != "play" or not self.can_undo or not self.past:
            self.tell("no undo", not self.can_undo)
            return
        start, over, end = self.past.pop()
        self.dots = self.dots - {end} | {start, over}
        self.last = self.column = self.row = None
        self.stuck, self.helped = False, True
        self.tell("undone", start, over, end, len(self.dots))

    def again(self) -> None:
        """The same board from its start. The time goes on."""
        if self.state == "play":
            self.set_up()
            self.tell("again")

    def ask_hint(self) -> None:
        """A search may take a moment, so it runs beside the game."""
        if self.state != "play" or self.thoughts is not None:
            return
        self.helped = True
        lights, solver = frozenset(self.dots), Solver(self.board,
                                                      self.corners)

        def answer(path):
            if self.state == "play" and lights == self.dots:
                self.tell("hint", path, len(lights) - len(path))
        self.think(lambda: solver.search(lights), answer)

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        super().tick()
        if self.state == OVER or not self.unit or self.stuck:
            return
        self.passed += TICK
        if self.passed >= self.unit - 1e-9:
            self.passed = 0.0
            self.time += 1
            self.tell("time", self.time)
            if self.time >= self.most:
                self.state, self.wait = OVER, 0.0
                self.tell("game over", len(self.dots), "time")

    def step(self) -> None:
        """The light has landed."""
        start, over, end = self.jump
        self.dots = self.dots - {start, over} | {end}
        self.last, self.jump = self.jump, None
        self.past.append(self.last)
        self.column = self.row = None
        self.state = "play"
        self.tell("jumped", start, over, end, len(self.dots))
        if len(self.dots) == 1:
            self.state = OVER
            self.tell("game over", 1, "win")
        elif not self.all_moves():
            if self.can_undo:
                self.stuck = True
                self.tell("stuck", len(self.dots))
            else:
                self.state = OVER
                self.tell("game over", len(self.dots), "stuck")
