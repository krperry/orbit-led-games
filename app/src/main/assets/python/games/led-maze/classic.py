"""The hidden path of 1978: 25 squares, and a way that nobody can see.

This file knows nothing about sound, pictures or the keyboard. Its rules
come from the manual of Coleco's Amaze-A-Tron. The squares are 1 to 25, row
by row from the top.
"""
import random
from typing import NamedTuple

from engine import TICK
from players import OVER, Turns

GREEN, RED = 0, 1
NORTH, EAST, SOUTH, WEST = "north", "east", "south", "west"
WAYS = {NORTH: -5, EAST: 1, SOUTH: 5, WEST: -1}
PLACE, TURN, BACK = "place", "turn", "back"
SONG = 1.1                     # seconds of a song. Nobody may move before
TICKS = 0.5                    # from tick to tock
FORGETS = 0.12                 # the computer guesses without thinking
START_FINISH = 4               # at least so many steps apart


class Program(NamedTuple):
    people: int
    alleys: bool = False       # squares that seem right and lead nowhere
    back: bool = False         # a mistake sends you back to your start
    opposite: bool = False     # each starts where the other one finishes


PROGRAMS = {1: Program(2), 2: Program(2, alleys=True),
            3: Program(2, back=True), 4: Program(2, True, True),
            5: Program(1), 6: Program(1, back=True),
            7: Program(2, opposite=True), 8: Program(2, False, True, True)}


def next_to(square: int, way: str) -> int | None:
    """The square beside this one, or None at the edge."""
    column = (square - 1) % 5
    if way == EAST and column == 4 or way == WEST and column == 0:
        return None
    new = square + WAYS[way]
    return new if 1 <= new <= 25 else None


def beside(square: int) -> list[int]:
    return [new for way in WAYS if (new := next_to(square, way))]


def make_path(dice: random.Random) -> list[int]:
    """A way without crossings from a start to a finish."""
    while True:
        path = [dice.randint(1, 25)]
        length = dice.randint(7, 13)
        while len(path) < length:
            free = [s for s in beside(path[-1]) if s not in path]
            if not free:
                break
            path.append(dice.choice(free))
        rows = abs((path[0] - 1) // 5 - (path[-1] - 1) // 5)
        columns = abs((path[0] - 1) % 5 - (path[-1] - 1) % 5)
        if len(path) == length and rows + columns >= START_FINISH:
            return path


class Hidden(Turns):
    def __init__(self, program=1, seed=0, limit=10.0, computer=False,
                 pace=0.8) -> None:
        super().__init__(pace)
        self.dice = random.Random(seed)
        self.rules, self.number = PROGRAMS[program], program
        self.limit = limit               # 0: as long as you like
        self.path = make_path(self.dice)
        self.alleys: dict[int, int] = {}     # blind square: way back
        if self.rules.alleys:
            self.make_alleys()
        self.computer = RED if computer and self.rules.people == 2 else None
        ends = self.path[0], self.path[-1]
        self.starts = [ends[0], ends[1] if self.rules.opposite else ends[0]]
        self.goals = [ends[1], ends[0] if self.rules.opposite else ends[1]]
        self.at = list(self.starts)
        self.mistakes = [0, 0]
        self.who = RED if self.rules.opposite else GREEN
        self.placed = 0
        self.state, self.left, self.winner = PLACE, 0.0, None
        # what everybody could see: to which goal, from where, which step
        self.tried: dict[tuple[int, int, int], bool] = {}
        self.tell("place", self.marks[0], 0)

    def make_alleys(self) -> None:
        for one in self.path[1:-1]:
            free = [s for s in beside(one) if s not in self.path
                    and s not in self.alleys]
            if free and self.dice.random() < 0.45:
                self.alleys[self.dice.choice(free)] = one

    @property
    def marks(self) -> tuple[int, int]:
        """The two squares that the display shows, in their order."""
        ends = self.path[0], self.path[-1]
        return ends[::-1] if self.rules.opposite else ends

    # ---- moves -----------------------------------------------------------
    def right(self, new: int) -> bool:
        """Is this the next square of the hidden way?"""
        at = self.at[self.who]
        if at in self.alleys:
            return new == self.alleys[at]
        if self.alleys.get(new) == at:
            return True
        way = self.path if self.goals[self.who] == self.path[-1] \
            else self.path[::-1]
        return new == way[way.index(at) + 1]

    def press(self, square: int | None) -> bool:
        """Press on a square. None: beyond the edge."""
        if self.moving or self.who == self.computer and self.state != PLACE:
            return False
        if self.state == PLACE:
            if square != self.marks[self.placed]:
                self.tell("wrong mark", self.marks[self.placed])
                return False
            self.placed += 1
            self.tell("placed", square)
            if self.placed == 2:
                self.turn()
            else:
                self.tell("place", self.marks[1], 1)
            return True
        if self.state == BACK:
            if square != self.starts[self.who]:
                self.tell("wrong mark", self.starts[self.who])
                return False
            self.go_home()
            return True
        if self.state != TURN:
            return False
        self.move(square)
        return True

    def move(self, square: int | None) -> None:
        at = self.at[self.who]
        if square is None or square not in beside(at):
            self.wrong(square, "far")
            return
        good = self.right(square)
        self.tried[self.goals[self.who], at, square] = good
        if not good:
            self.wrong(square, "wrong")
            return
        self.at[self.who] = square
        self.tell("right", self.who, square)
        if square == self.goals[self.who]:
            self.state, self.winner = OVER, self.who
            self.tell("game over", self.who)
        else:
            self.turn()

    def wrong(self, square: int | None, why: str) -> None:
        self.mistakes[self.who] += 1
        self.tell("wrong", self.who, square, why)
        if self.rules.back and self.at[self.who] != self.starts[self.who]:
            self.state = BACK
            if self.who == self.computer:
                self.go_home()
            else:
                self.tell("go back", self.who, self.starts[self.who])
        else:
            self.other()

    def go_home(self) -> None:
        self.at[self.who] = self.starts[self.who]
        self.tell("home", self.who, self.at[self.who])
        self.other()

    def other(self) -> None:
        if self.rules.people == 2:
            self.who = 1 - self.who
        self.turn()

    # ---- time ------------------------------------------------------------
    def turn(self) -> None:
        """The song of a colour, and then the clock goes."""
        self.state, self.left = TURN, self.limit
        self.tell("song", self.who)
        self.wait = SONG
        self.thinks = self.who == self.computer

    def step(self) -> None:
        if self.state != TURN or self.who != self.computer:
            return
        if self.thinks:
            self.thinks = False
            self.later()
            return
        self.move(self.guess())

    def guess(self) -> int:
        """The computer knows only the steps that all have seen."""
        at = self.at[self.who]

        def known(a, b):
            return self.tried.get((self.goals[self.who], a, b))
        came = next((s for s in beside(at) if known(s, at)), None)
        ahead = [s for s in beside(at) if s != came and known(at, s)
                 and not known(s, at)]   # from an alley one can go back
        if self.dice.random() < FORGETS:
            return self.dice.choice(beside(at))
        if ahead:
            return ahead[0]
        fresh = [s for s in beside(at) if s != came
                 and known(at, s) is None]
        return self.dice.choice(fresh) if fresh else came

    def tick(self) -> None:
        super().tick()
        if self.state == TURN and not self.moving and self.limit \
                and self.who != self.computer:
            before = int(self.left / TICKS + 1e-6)
            self.left -= TICK
            if self.left <= 1e-6:
                self.wrong(None, "late")
            elif int(self.left / TICKS + 1e-6) < before:
                self.tell("tick", before % 2)
