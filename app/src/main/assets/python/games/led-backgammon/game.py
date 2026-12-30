"""Games and matches of backgammon, with the doubling cube.

This file knows nothing about sound, pictures or the keyboard. Side 0 is
the player and side 1 the computer or the second player.
"""
import random
from typing import Any

import board
from board import BAR, OFF, START, Position, can_move, chance, plays
from players import OVER, Turns

ROLL, MOVE, OFFER, DONE = "roll", "move", "offer", "done"
ME, OTHER = 0, 1
NOISE = (0.16, 0.1, 0.06, 0.035, 0.015, 0.0)     # by level, 1 to 6
AHEAD = 5                      # plays that level 6 looks at more closely
MOST = 64                      # the highest side of the cube
DOUBLE, TOO_GOOD, TAKE = 0.70, 0.90, 0.26
ROLLS = [(a, b) for a in range(1, 7) for b in range(a, 7)]


def four(a: int, b: int) -> tuple[int, ...]:
    return (a,) * 4 if a == b else (a, b)


def look_ahead(position: Position, side: int) -> float:
    """The chance of side after the best answer to each roll."""
    if position[side][OFF] == 15:
        return 1.0
    total = 0.0
    for a, b in ROLLS:
        after = plays(position, 1 - side, four(a, b)) or [position]
        best = max(chance(new, 1 - side) for new in after)
        total += (1 - best) * (1 if a == b else 2)
    return total / 36


def choose(position: Position, side: int, dice, level: int, seed: int
           ) -> tuple:
    """The steps of a play. The computer does not know future rolls."""
    found = plays(position, side, dice)
    if not found:
        return ()
    dice_ = random.Random(seed)
    noise = NOISE[level - 1]
    rated = sorted(((chance(new, side) + dice_.gauss(0, noise), i, new)
                    for i, new in enumerate(found)), reverse=True)
    if level == 6 and len(rated) > 1:
        return found[max(rated[:AHEAD], key=lambda one: look_ahead(
            one[2], side))[2]]
    return found[rated[0][2]]


class Backgammon(Turns):
    def __init__(self, seed=0, level=3, cube=True, target=0, people=1,
                 strict=True, position=None, pace=0.8) -> None:
        super().__init__(pace)
        self.dice_box = random.Random(seed)
        self.level, self.people = level, people
        self.use_cube, self.target = cube, target
        self.strict = strict             # must both dice be used?
        self.points = [0, 0]             # in a match
        self.crawford = self.was_crawford = False
        self.mistakes: list[tuple] = []  # for the review
        self.forced: tuple | None = None     # dice that a person chose
        self.position: Position = position or START
        self.deal()

    @property
    def computer(self) -> int | None:
        return OTHER if self.people == 1 else None

    def deal(self) -> None:
        """A new game, of a match or alone."""
        self.position = START
        self.cube, self.owner = 1, None      # None: in the middle
        self.who: int = ME
        self.state, self.dice, self.left = ROLL, (), ()
        self.first = True                # one die each
        self.turns = 0
        self.steps: list[tuple] = []
        self.before = self.position
        self.winner: int | None = None
        self.tell("new game")

    # ---- dice ------------------------------------------------------------
    def one(self) -> int:
        return self.dice_box.randint(1, 6)

    def roll(self, chosen: tuple | None = None) -> bool:
        """Roll for the one whose turn it is. At first, one die each."""
        if self.state != ROLL or self.moving:
            return False
        if self.first:
            its, mine = chosen or (self.one(), self.one())
            self.dice = its, mine        # the upper die is the computer's
            self.tell("opening", mine, its)
            if mine == its:
                return True
            self.first = False
            self.who = ME if mine > its else OTHER
            self.start_moves((mine, its))
        else:
            dice = chosen or self.forced or (self.one(), self.one())
            self.forced = None
            self.start_moves(dice)
        return True

    def start_moves(self, dice) -> None:
        self.turns += 1
        self.dice, self.left = tuple(dice), four(*dice)
        self.steps, self.before = [], self.position
        self.state = MOVE
        self.tell("rolled", self.who, *dice)
        if not plays(self.position, self.who, self.left):
            self.tell("no play", self.who)
            self.later(1.5)
            self.next_step = self.next_turn
        elif self.who == self.computer:
            self.later()
            self.next_step = self.computer_thinks

    # ---- moves of a person -----------------------------------------------
    def can(self, start: int, die: int) -> str:
        """Why this step is not possible, or an empty text."""
        men = self.position[self.who]
        if self.state != MOVE or self.moving or self.who == self.computer:
            return "wait"
        if die not in self.left:
            return "no such die"
        if men[BAR] and start != BAR:
            return "bar"
        if not men[start]:
            return "nobody"
        if not can_move(self.position, self.who, start, die):
            goal = start - die
            return "blocked" if goal > 0 else "not home"
        if self.strict and (start, die) not in board.all_first_steps(
                self.position, self.who, self.left):
            return "both dice"
        return ""

    def step_man(self, start: int, die: int) -> bool:
        why = self.can(start, die)
        if why:
            self.tell("refused", why, start, die)
            return False
        self.carry(start, die)
        return True

    def carry(self, start: int, die: int) -> None:
        self.position, hit = board.move(self.position, self.who, start, die)
        left = list(self.left)
        left.remove(die)
        self.left = tuple(left)
        self.steps.append((start, die))
        self.tell("stepped", self.who, start, max(OFF, start - die), hit)
        if self.position[self.who][OFF] == 15:
            self.won(self.who, board.worth(self.position, self.who))

    def clear(self) -> bool:
        """Take the moves of this turn back."""
        if self.state != MOVE or not self.steps or self.moving:
            return False
        self.position, self.steps = self.before, []
        self.left = four(*self.dice)
        self.tell("cleared")
        return True

    @property
    def more(self) -> bool:
        """Can another man be moved?"""
        return self.state == MOVE and bool(plays(
            self.position, self.who, self.left))

    def finish(self) -> bool:
        """The turn is over."""
        if self.state != MOVE or self.moving or self.who == self.computer:
            return False
        if self.strict and self.more:
            self.tell("not finished")
            return False
        self.rate()
        self.next_turn()
        return True

    def rate(self) -> None:
        """Remember plays that were much worse than the best one."""
        found = plays(self.before, self.who, four(*self.dice))
        if self.who != ME or len(found) < 2:
            return
        best = max(found, key=lambda new: chance(new, self.who))
        loss = chance(best, self.who) - chance(self.position, self.who)
        if loss > 0.03:
            self.mistakes.append((loss, self.turns, self.dice,
                                  tuple(self.steps), found[best]))

    # ---- turns -----------------------------------------------------------
    def next_turn(self) -> None:
        self.who = 1 - self.who
        self.state, self.left = ROLL, ()
        self.tell("turn", self.who)
        if self.who == self.computer:
            self.later()
            self.next_step = self.computer_rolls

    next_step: Any = None

    def step(self) -> None:
        self.next_step()

    def computer_rolls(self) -> None:
        if self.may_double() and self.wants_double():
            self.double()
        else:
            self.roll()

    def computer_thinks(self) -> None:
        work = (self.position, self.who, self.left, self.level,
                self.dice_box.randrange(10 ** 9))
        # the dice must not depend on the level
        self.think(lambda: choose(*work), self.computer_moves)

    def computer_moves(self, steps: tuple) -> None:
        if not steps:
            self.next_turn()
            return
        self.carry(*steps[0])
        if self.state == MOVE:
            self.later(0.8)
            self.next_step = lambda: self.computer_moves(steps[1:])

    # ---- the cube --------------------------------------------------------
    def may_double(self) -> bool:
        return self.use_cube and self.state == ROLL and not self.first \
            and self.owner in (None, self.who) and self.cube < MOST \
            and not self.crawford and not self.moving

    def before_roll(self, side: int) -> float:
        """The chance of the side that is about to roll."""
        return 1 - chance(self.position, 1 - side)

    def wants_double(self) -> bool:
        if self.target and self.points[OTHER] + self.cube >= self.target:
            return False                 # this game is enough already
        behind = self.target and self.was_crawford \
            and self.points[ME] == self.target - 1
        now = self.before_roll(OTHER)
        return behind or DOUBLE <= now <= TOO_GOOD

    def takes(self) -> bool:
        if self.target and self.points[ME] + self.cube >= self.target:
            return True                  # nothing to lose
        return 1 - self.before_roll(ME) >= TAKE

    def double(self) -> bool:
        if not self.may_double():
            self.tell("no double")
            return False
        self.tell("doubles", self.who, self.cube * 2)
        self.state = OFFER
        if self.who != self.computer and self.people == 1:
            self.later(1.5)
            self.next_step = lambda: self.answer(self.takes())
        return True

    def answer(self, take: bool) -> bool:
        """The other side takes the double or gives up the game."""
        if self.state != OFFER or self.moving:
            return False
        other = 1 - self.who
        if not take:
            self.tell("dropped", other)
            self.won(self.who, 1)
            return True
        self.cube *= 2
        self.owner = other
        self.state = ROLL
        self.tell("taken", other, self.cube)
        if self.who == self.computer:
            self.later()
            self.next_step = self.roll
        return True

    # ---- the end ---------------------------------------------------------
    def won(self, side: int, times: int) -> None:
        self.winner, self.times = side, times
        value = times * self.cube
        self.points[side] += value
        self.wait, self.left = 0.0, ()
        self.state = OVER
        if self.target and self.points[side] < self.target:
            self.state = DONE            # the match goes on
        self.tell("won", side, times, value)

    def next_game(self) -> bool:
        """The next game of a match. In the first game after a side has
        only one point to go, nobody may double."""
        if self.state != DONE:
            return False
        near = self.target - 1 in self.points
        self.was_crawford = self.was_crawford or self.crawford
        self.crawford = near and not self.was_crawford
        self.deal()
        return True
