"""The extended puzzles. No sound, picture, speech or keys here.

Each is a grid of squares with one square that the player looks at.
"""
import random
from itertools import product

from players import OVER, Turns

YOU, THEY = 1, 2


class Grid(Turns):
    def __init__(self, seed: int = 0, size: int = 4) -> None:
        super().__init__(0.6)
        self.dice, self.size = random.Random(seed), size
        self.cells = {at: 0 for at in product(range(size), repeat=2)}
        self.moves = 0

    def near(self, at) -> list[tuple[int, int]]:
        row, column = at
        return [each for each in ((row - 1, column), (row + 1, column),
                                  (row, column - 1), (row, column + 1))
                if each in self.cells]

    def press(self, at) -> None: ...


class BigLine(Grid):
    """Four in a line, on 4 by 4 or 5 by 5 squares."""
    LENGTH = 4

    def __init__(self, seed=0, size=5, level=1, two=False) -> None:
        super().__init__(seed, size)
        self.level, self.two, self.turn, self.winner = level, two, YOU, 0
        ways = ((0, 1), (1, 0), (1, 1), (1, -1))
        self.lines = [line for at in self.cells for way in ways
                      if set(line := tuple(
                          (at[0] + n * way[0], at[1] + n * way[1])
                          for n in range(self.LENGTH))) <= set(self.cells)]

    def press(self, at) -> None:
        if self.state == OVER or self.moving:
            return
        if self.cells[at]:
            self.tell("taken")
            return
        self.put(at)

    def put(self, at) -> None:
        who = self.turn
        self.cells[at] = who
        self.moves += 1
        self.tell("marked", at, who)
        if any(all(self.cells[c] == who for c in line)
               for line in self.lines):
            self.state, self.winner = OVER, who
            self.tell("ended", who)
        elif all(self.cells.values()):
            self.state = OVER
            self.tell("ended", 0)
        else:
            self.turn = 3 - who
            if self.turn == THEY and not self.two:
                self.later()

    def worth(self, at) -> float:
        """How good this square is for the player whose turn it is."""
        total = self.dice.random() * (0.5, 0.2, 0.05)[self.level]
        for line in self.lines:
            if at not in line:
                continue
            marks = [self.cells[c] for c in line]
            mine, theirs = marks.count(self.turn), marks.count(3 - self.turn)
            if not theirs:
                total += (1, 6, 40, 5000)[mine]
            elif not mine:
                total += (1, 5, 30, 1000)[theirs]
        return total

    def step(self) -> None:
        free = [at for at, who in self.cells.items() if not who]
        if self.level == 0 and self.dice.random() < 0.35:
            self.put(self.dice.choice(free))
        else:
            self.put(max(free, key=self.worth))


class LightSwitch(Grid):
    """A press turns a square and its neighbours. Make all of them dark."""

    def __init__(self, seed=0, size=4) -> None:
        super().__init__(seed, size)
        self.scramble()
        self.first = dict(self.cells)

    def scramble(self) -> None:
        while not any(self.cells.values()):
            for at in self.dice.sample(sorted(self.cells),
                                       self.size + self.size // 2):
                self.turn(at)

    def turn(self, at) -> None:
        for each in (at, *self.near(at)):
            self.cells[each] ^= 1

    def press(self, at) -> None:
        if self.state == OVER:
            return
        self.turn(at)
        self.moves += 1
        self.tell("turned", at)
        if not any(self.cells.values()):
            self.state = OVER
            self.tell("ended", self.moves)

    def restart(self) -> None:
        self.cells, self.moves = dict(self.first), 0
        self.tell("restarted")


class Paths(Grid):
    """Walk from corner to corner over the numbers 1, 2, 3, 1, 2, 3..."""

    def __init__(self, seed=0, size=4) -> None:
        super().__init__(seed, size)
        self.start, self.goal = (0, 0), (size - 1, size - 1)
        path = self.walk()
        for at in self.cells:
            self.cells[at] = self.dice.randint(1, 3)
        for n, at in enumerate(path):
            self.cells[at] = n % 3 + 1
        self.path = [self.start]
        self.shortest = len(path) - 1

    def walk(self) -> list:
        """A random way that never crosses itself."""
        while True:
            path = [self.start]
            while path[-1] != self.goal:
                free = [at for at in self.near(path[-1]) if at not in path]
                if not free:
                    break
                path.append(self.dice.choice(free))
            else:
                if len(path) > self.size * 2:
                    return path

    @property
    def wanted(self) -> int:
        return len(self.path) % 3 + 1

    def press(self, at) -> None:
        if self.state == OVER:
            return
        if len(self.path) > 1 and at == self.path[-2]:
            self.path.pop()
            self.tell("back", self.path[-1])
        elif at not in self.near(self.path[-1]):
            self.tell("too far")
        elif at in self.path:
            self.tell("used")
        elif self.cells[at] != self.wanted:
            self.tell("wrong number", self.cells[at], self.wanted)
        else:
            self.path.append(at)
            self.moves += 1
            self.tell("walked", at)
            if at == self.goal:
                self.state = OVER
                self.tell("ended", len(self.path) - 1)


class SumGrid(Grid):
    """Switch numbers off until every row and column has its sum."""

    def __init__(self, seed=0, size=3) -> None:
        super().__init__(seed, size)
        self.numbers = {at: self.dice.randint(1, 9) for at in self.cells}
        while True:
            keep = {at: self.dice.random() < 0.6 for at in self.cells}
            if 0 < sum(keep.values()) < len(keep):
                break
        self.cells = {at: 1 for at in self.cells}
        self.rows = [self.total(keep, 0, n) for n in range(size)]
        self.columns = [self.total(keep, 1, n) for n in range(size)]

    def total(self, on, axis: int, n: int) -> int:
        return sum(self.numbers[at] for at in self.numbers
                   if at[axis] == n and on[at])

    def now(self, axis: int, n: int) -> int:
        return self.total(self.cells, axis, n)

    def press(self, at) -> None:
        if self.state == OVER:
            return
        self.cells[at] ^= 1
        self.moves += 1
        self.tell("switched", at)
        size = range(self.size)
        if ([self.now(0, n) for n in size] == self.rows
                and [self.now(1, n) for n in size] == self.columns):
            self.state = OVER
            self.tell("ended", self.moves)


class Recall(Turns):
    """A row of signals that grows by one after each right answer."""
    SIGNALS = 5

    def __init__(self, seed=0, beat=0.6, backward=False) -> None:
        super().__init__(beat)
        self.dice, self.backward = random.Random(seed), backward
        self.row = [self.dice.randrange(self.SIGNALS)]
        self.showing, self.at, self.lit = -1, 0, None
        self.state, self.best = "ready", 0

    def go_on(self) -> None:
        if self.state == "ready":
            self.next()

    def next(self) -> None:
        self.row.append(self.dice.randrange(self.SIGNALS))
        self.showing, self.state, self.lit = 0, "show", None
        self.later()

    def step(self) -> None:
        if self.state == "right":
            self.next()
        elif self.showing < len(self.row):
            self.lit = self.row[self.showing]
            self.tell("signal", self.lit)
            self.showing += 1
            self.later()
        else:
            self.state, self.at, self.lit = "answer", 0, None
            self.tell("your turn", len(self.row))

    @property
    def wanted(self) -> list[int]:
        return self.row[::-1] if self.backward else self.row

    def press(self, signal: int) -> None:
        if self.state != "answer":
            return
        self.tell("signal", signal)
        if signal != self.wanted[self.at]:
            self.state = OVER
            self.tell("ended", self.best, self.wanted[self.at])
            return
        self.at += 1
        if self.at == len(self.row):
            self.best, self.state = len(self.row), "right"
            self.tell("right", self.best)
            self.later(1.6)


class Target(Turns):
    """Keep or skip numbers from a bag to reach a target, never above it."""
    DRAWS, ROUNDS = 8, 5

    def __init__(self, seed=0) -> None:
        super().__init__()
        self.dice, self.score, self.round = random.Random(seed), 0, 0
        self.deal()

    def deal(self) -> None:
        self.bag = [n for n in range(1, 10) for _ in range(2)]
        self.dice.shuffle(self.bag)
        self.target = self.dice.randint(18, 30)
        self.kept: list[int] = []
        self.drawn = 1
        self.number = self.bag.pop()
        self.round += 1
        self.state = "play"
        self.tell("dealt")

    @property
    def total(self) -> int:
        return sum(self.kept)

    def choose(self, keep: bool) -> None:
        if self.state != "play":
            return
        if keep:
            self.kept.append(self.number)
        self.tell("kept" if keep else "skipped", self.number)
        if self.total >= self.target or self.drawn == self.DRAWS:
            self.stop()
            return
        self.drawn += 1
        self.number = self.bag.pop()
        self.tell("drawn", self.number)

    def stop(self) -> None:
        if self.state != "play":
            return
        short = self.target - self.total
        points = 0 if short < 0 else 20 if short == 0 else max(0, 10 - short)
        self.score += points
        self.state = OVER if self.round == self.ROUNDS else "between"
        self.tell("round over", short, points)

    def go_on(self) -> None:
        if self.state == "between":
            self.deal()


class TonePad(Turns):
    """Ten notes to play with. It learns only what the player plays."""
    NOTES, MOST = 10, 60

    def __init__(self, seed=0, beat=0.4) -> None:
        super().__init__(beat)
        self.tune: list[int] = []
        self.at, self.lit = -1, None

    @property
    def playing(self) -> bool:
        return self.at >= 0

    def press(self, note: int) -> None:
        if self.playing:
            return
        self.tell("note", note)
        self.lit = note
        if len(self.tune) < self.MOST:
            self.tune.append(note)
        else:
            self.tell("full")

    def play(self) -> None:
        if self.tune and not self.playing:
            self.at = 0
            self.step()

    def step(self) -> None:
        if self.at < len(self.tune):
            self.lit = self.tune[self.at]
            self.tell("note", self.lit)
            self.at += 1
            self.later()
        else:
            self.halt()

    def halt(self) -> None:
        if self.playing:
            self.at, self.wait, self.lit = -1, 0.0, None
            self.tell("stopped")

    def clear(self) -> None:
        self.halt()
        self.tune = []
        self.tell("cleared")

    def rub_out(self) -> None:
        if self.tune and not self.playing:
            self.tune.pop()
            self.tell("rubbed out")
