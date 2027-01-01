"""Practice: which man can move, and small puzzles."""
import random

import board
from board import OFF, can_move, plays
from game import ME, MOVE, Backgammon, choose, four
from players import OVER, Turns

HIT, TWO, MAKE, SAFE, HOME = "hit", "hit two", "make", "safe", "off"


def middle(dice: random.Random, turns: int) -> board.Position:
    """A position from a game that the computer plays with itself."""
    position, side = board.START, dice.randrange(2)
    for _ in range(turns * 2):
        roll = four(dice.randint(1, 6), dice.randint(1, 6))
        steps = choose(position, side, roll, 4, dice.randrange(10 ** 9))
        for step in steps:
            position, _ = board.move(position, side, *step)
        if position[side][OFF] >= 13:
            break
        side = 1 - side
    return position


class CanMove(Turns):
    """Can this man move so far? Yes or no."""

    def __init__(self, count=10, seed=0) -> None:
        super().__init__()
        self.dice = random.Random(seed)
        self.count, self.asked, self.good = count, 0, 0
        self.ask()

    def ask(self) -> None:
        wanted = self.dice.random() < 0.5
        while True:
            self.position = middle(self.dice, self.dice.randint(3, 22))
            mine = self.position[ME]
            starts = [p for p in range(1, 26) if mine[p]]
            if not starts:               # all of them are home and off
                continue
            self.start = self.dice.choice(starts)
            self.die = self.dice.randint(1, 6)
            self.answer = can_move(self.position, ME, self.start, self.die)
            if self.answer == wanted:
                break
        self.asked += 1
        self.tell("asked", self.start, self.die)

    def why(self) -> str:
        """The reason for a no."""
        mine, its = self.position[ME], self.position[1 - ME]
        goal = self.start - self.die
        if mine[board.BAR] and self.start != board.BAR:
            return "bar"
        return "blocked" if goal > 0 and its[25 - goal] > 1 else "not home"

    def reply(self, yes: bool) -> None:
        if self.state == OVER:
            return
        right = yes == self.answer
        self.good += right
        self.tell("checked", right, self.answer,
                  "" if self.answer else self.why())
        if self.asked == self.count:
            self.state = OVER
            self.tell("game over")
        else:
            self.ask()


class Puzzle(Backgammon):
    """Find a play that does something. There may be several."""

    def __init__(self, count=5, seed=0, **how) -> None:
        self.count, self.asked, self.good = count, 0, 0
        self.maker = random.Random(seed)
        super().__init__(seed, cube=False, people=2, **how)

    def deal(self) -> None:
        super().deal()
        self.take_events()
        self.first = False
        while True:
            self.position = middle(self.maker, self.maker.randint(4, 24))
            roll = self.maker.randint(1, 6), self.maker.randint(1, 6)
            found = plays(self.position, ME, four(*roll))
            goals = [goal for goal in self.goals() if 0 < sum(
                self.reached(goal, new) for new in found)
                <= max(1, len(found) // 5)]
            if len(found) >= 4 and goals:
                break
        self.goal = self.maker.choice(goals)
        self.asked += 1
        self.start_moves(roll)
        self.take_events()
        self.tell("puzzle", self.goal, *roll)

    def goals(self) -> list[tuple]:
        mine = self.position[ME]
        return [(HIT, 0), (TWO, 0), (SAFE, 0), (HOME, 0), *(
            (MAKE, p) for p in (3, 4, 5, 6, 7, 8, 18, 20, 21)
            if mine[p] < 2)]

    def reached(self, goal: tuple, new: board.Position) -> bool:
        kind, point = goal
        mine = new[ME]
        hits = new[1][board.BAR] - self.position[1][board.BAR]
        if kind == HIT:
            return hits > 0
        if kind == TWO:
            return hits > 1
        if kind == MAKE:
            return mine[point] >= 2
        if kind == HOME:
            return mine[OFF] - self.position[ME][OFF] >= 2
        safe = not any(count == 1 for count in mine[1:25])
        return safe and any(c == 1 for c in self.position[ME][1:25])

    def finish(self) -> bool:
        if self.state != MOVE:
            return False
        if self.more:
            self.tell("not finished")
            return False
        self.check()
        return True

    def won(self, side: int, times: int) -> None:
        self.check()                     # all men off is a good answer too

    def check(self) -> None:
        now, self.position = self.position, self.before
        right = self.reached(self.goal, now)
        self.good += right
        found = plays(self.position, ME, four(*self.dice))
        best = max((new for new in found if self.reached(self.goal, new)),
                   key=lambda new: board.chance(new, ME))
        self.tell("solved", right, found[best])
        if self.asked == self.count:
            self.state = OVER
            self.tell("game over", self.good)
        else:
            self.deal_again()

    def deal_again(self) -> None:
        kept = self.events
        self.events = []
        self.deal()
        self.events = [*kept, *self.events]
