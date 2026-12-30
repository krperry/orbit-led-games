"""Mazes with walls: made, explored, locked and raced through.

This file knows nothing about sound, pictures or the keyboard. A cell is
(column, row), counted from 0, with row 0 in the north.
"""
import random
from collections import deque

from engine import TICK
from players import OVER, Turns

NORTH, EAST, SOUTH, WEST = "north", "east", "south", "west"
WAYS = {NORTH: (0, -1), EAST: (1, 0), SOUTH: (0, 1), WEST: (-1, 0)}
OPPOSITE = {NORTH: SOUTH, SOUTH: NORTH, EAST: WEST, WEST: EAST}
STUDY, WALK = "study", "walk"
KEYS = ("round", "square", "star")
TURN_STEPS = 4                 # in the race
Cell = tuple[int, int]


class Maze:
    """Cells and the passages between them. All cells can be reached."""

    def __init__(self, size: int, dice: random.Random,
                 loops: float = 0.0) -> None:
        self.size = size
        self.cells = [(x, y) for y in range(size) for x in range(size)]
        self.open: dict[Cell, set[str]] = {cell: set() for cell in self.cells}
        # a tree that reaches every cell, made by a walk that goes back
        # when it is stuck
        way = [dice.choice(self.cells)]
        seen = set(way)
        while way:
            free = [d for d in WAYS if (new := self.beside(way[-1], d))
                    and new not in seen]
            if not free:
                way.pop()
                continue
            side = dice.choice(free)
            self.join(way[-1], side)
            way.append(self.beside(way[-1], side))
            seen.add(way[-1])
        walls = [(cell, d) for cell in self.cells for d in (EAST, SOUTH)
                 if self.beside(cell, d) and d not in self.open[cell]]
        for cell, side in dice.sample(walls, round(len(walls) * loops)):
            self.join(cell, side)
        self.start = 0, dice.randrange(size)
        self.exit = size - 1, dice.randrange(size)

    def beside(self, cell: Cell, way: str) -> Cell | None:
        x, y = cell[0] + WAYS[way][0], cell[1] + WAYS[way][1]
        return (x, y) if 0 <= x < self.size and 0 <= y < self.size else None

    def join(self, cell: Cell, way: str) -> None:
        self.open[cell].add(way)
        self.open[self.beside(cell, way)].add(OPPOSITE[way])

    def route(self, start: Cell, goal: Cell, shut=(), known=None
              ) -> list[Cell]:
        """The shortest way, without the start. Empty if there is none.

        shut has pairs (cell, way) that are closed. With known, only these
        cells may be walked through.
        """
        before = {start: start}
        todo = deque([start])
        while todo:
            cell = todo.popleft()
            if cell == goal:
                break
            if known is not None and cell not in known:
                continue
            for way in WAYS:             # always in the same order
                if way in self.open[cell] and (cell, way) not in shut:
                    new = self.beside(cell, way)
                    if new not in before:
                        before[new] = cell
                        todo.append(new)
        if goal not in before:
            return []
        way = [goal]
        while before[way[-1]] != way[-1]:
            way.append(before[way[-1]])
        return way[-2::-1]

    def reach(self, start: Cell, shut=()) -> list[Cell]:
        found, todo = {start}, [start]
        while todo:
            cell = todo.pop()
            for way in self.open[cell]:
                new = self.beside(cell, way)
                if new not in found and (cell, way) not in shut:
                    found.add(new)
                    todo.append(new)
        return [cell for cell in self.cells if cell in found]


class Walker:
    """Somebody in the maze, and the cells that they have seen."""

    def __init__(self, at: Cell) -> None:
        self.at = at
        self.seen: set[Cell] = {at}
        self.moves = self.bumps = 0


class Run(Turns):
    """One maze, for one player or for a race."""

    def __init__(self, size=7, seed=0, loops=0.0, limit=0, people=1,
                 computer=False, doors=0, treasures=0, study=False,
                 told=True, pace=0.6) -> None:
        super().__init__(pace)
        dice = self.dice = random.Random(seed)
        self.maze = Maze(size, dice, 0.0 if doors else loops)
        self.told = told                 # is the exit known?
        self.doors: dict[tuple[Cell, str], int] = {}
        self.keys: dict[Cell, int] = {}
        self.mine: set[int] = set()
        self.treasures: dict[Cell, int] = {}
        self.value = 0
        if doors:
            self.lock(doors)
        if treasures:
            self.hide(treasures)
        self.oil = 3 * size * size if treasures else 0
        self.walkers = [Walker(self.maze.start) for _ in range(people)]
        self.computer = 1 if computer and people == 2 else None
        self.who, self.steps = 0, 0
        self.limit = self.left = float(limit)
        self.time = 0.0
        self.hints = 0
        self.winner: int | None = None
        self.lost = ""
        self.state = STUDY if study else WALK
        self.tell("start")

    # ---- keys, doors and treasures ---------------------------------------
    def lock(self, count: int) -> None:
        """Doors on the way to the exit. The key of each door lies on the
        near side of it, so there is always a way."""
        maze = self.maze
        way = [maze.start, *maze.route(maze.start, maze.exit)]
        count = min(count, len(way) - 2)
        places = sorted(self.dice.sample(range(1, len(way) - 1), count))
        for number, place in enumerate(places):
            a, b = way[place], way[place + 1]
            side = next(d for d in WAYS if maze.beside(a, d) == b)
            self.doors[a, side] = self.doors[b, OPPOSITE[side]] = number
        for number in range(count):
            shut = [at for at, n in self.doors.items() if n >= number]
            free = [cell for cell in maze.reach(maze.start, shut)
                    if cell not in self.keys and cell != maze.start]
            new = [cell for cell in free if cell not in maze.reach(
                maze.start, [at for at, n in self.doors.items()
                             if n >= number - 1])] if number else free
            self.keys[self.dice.choice(new or free)] = number

    def hide(self, count: int) -> None:
        """Treasures, first in dead ends, and the far ones are worth more."""
        maze = self.maze
        free = [c for c in maze.cells if c not in (maze.start, maze.exit)]
        self.dice.shuffle(free)
        free.sort(key=lambda c: len(maze.open[c]) > 1)
        for cell in free[:count]:
            far = len(maze.route(maze.start, cell))
            self.treasures[cell] = 10 * (1 + far // 5)

    def shut(self) -> list[tuple[Cell, str]]:
        return [at for at, n in self.doors.items() if n not in self.mine]

    # ---- what a player may know ------------------------------------------
    @property
    def me(self) -> Walker:
        return self.walkers[self.who]

    def view(self, who: int | None = None) -> dict[Cell, set[str]]:
        """The openings of the cells that this player has seen."""
        seen = self.maze.cells if self.state in (STUDY, OVER) else \
            self.walkers[self.who if who is None else who].seen
        return {cell: self.maze.open[cell] for cell in seen}

    # ---- moves -----------------------------------------------------------
    def go(self, way: str) -> bool:
        if self.moving or self.state != WALK or self.who == self.computer:
            return False
        return self.move(way)

    def move(self, way: str) -> bool:
        me, maze = self.me, self.maze
        door = self.doors.get((me.at, way))
        if way not in maze.open[me.at]:
            me.bumps += 1
            self.tell("bump", self.who, way)
            if len(self.walkers) == 2:
                self.next_turn()
            return False
        if door is not None and door not in self.mine:
            self.tell("locked", door)
            return False
        if door is not None:
            self.tell("door", door)
        me.at = maze.beside(me.at, way)
        new = me.at not in me.seen
        me.seen.add(me.at)
        me.moves += 1
        self.tell("moved", self.who, way, me.at, new)
        if me.at in self.keys:
            number = self.keys.pop(me.at)
            self.mine.add(number)
            self.tell("key", number)
        if me.at in self.treasures:
            worth = self.treasures.pop(me.at)
            self.value += worth
            self.tell("treasure", worth, len(self.treasures))
        if me.at == maze.exit:
            self.end(self.who)
        elif self.oil:
            self.oil -= 1
            if self.oil == 0:
                self.end(None, "oil")
            elif self.oil in (10, 30):
                self.tell("oil", self.oil)
        elif len(self.walkers) == 2:
            self.steps += 1
            if self.steps == TURN_STEPS:
                self.next_turn()
        return True

    def end(self, winner: int | None, lost: str = "") -> None:
        self.state, self.winner, self.lost = OVER, winner, lost
        self.tell("game over", winner, lost)

    def next_turn(self) -> None:
        self.who, self.steps = 1 - self.who, 0
        self.tell("turn", self.who)
        if self.who == self.computer:
            self.later(1.5)

    def begin(self) -> None:
        """The map is learned. Now it is hidden."""
        if self.state == STUDY:
            self.state = WALK
            self.tell("hidden")

    def hint(self) -> str:
        """The next step of a good way: to a key, or to the exit."""
        self.hints += 1
        goals = [*(c for c, n in self.keys.items()), self.maze.exit]
        ways = [w for g in goals if (w := self.maze.route(
            self.me.at, g, self.shut()))]
        if self.maze.route(self.me.at, self.maze.exit, self.shut()):
            way = self.maze.route(self.me.at, self.maze.exit, self.shut())
        else:
            way = min(ways, key=len)
        return next(d for d in WAYS if self.maze.beside(
            self.me.at, d) == way[0])

    # ---- the computer in the race ----------------------------------------
    def step(self) -> None:
        if self.who != self.computer or self.state != WALK:
            return
        me = self.me
        target = self.choose()
        way = self.maze.route(me.at, target, known=me.seen)
        side = next(d for d in WAYS if self.maze.beside(me.at, d) == way[0])
        self.move(side)
        if self.who == self.computer and self.state == WALK:
            self.later()

    def choose(self) -> Cell:
        """The best cell that it has not seen, from what it has seen: near
        to itself, and near to the exit if the exit is known."""
        me, maze = self.me, self.maze
        edge = {maze.beside(cell, way) for cell in me.seen
                for way in maze.open[cell]} - me.seen

        def cost(cell):
            far = len(maze.route(me.at, cell, known=me.seen))
            left = abs(cell[0] - maze.exit[0]) + abs(cell[1] - maze.exit[1])
            return far + (left if self.told else 0), cell
        return min(edge, key=cost)

    def tick(self) -> None:
        super().tick()
        if self.state != WALK:
            return
        self.time += TICK
        if self.limit:
            before = int(self.left + 1e-6)
            self.left -= TICK
            if self.left <= 1e-6:
                self.left = 0.0
                self.end(None, "time")
            elif int(self.left + 1e-6) < before and before in (
                    60, 30, 10, 5, 4, 3, 2, 1):
                self.tell("time left", before)
