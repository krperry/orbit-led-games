"""Games of Reversi: turns, passing, taking back, and practice.

This file knows nothing about sound, pictures or the keyboard.
"""
import random
import threading

from brain import EXPERT, Brain, Level, choose
from engine import TICK
from players import OVER, Turns
from rules import BLACK, SHAPES, WHITE, Position

SOLVED = Level(30, 400000, 30, True)     # plays to the end


class Reversi(Turns):
    """human is the side of the player, or 0 if two people play. If press
    is true, each move is shown first and must be pressed down, as on the
    handheld."""

    def __init__(self, seed=0, level=EXPERT[0], human=BLACK, size=8,
                 setup="A", press=False, luck=False, limit=0,
                 pace=0.6) -> None:
        super().__init__(pace)
        self.dice = random.Random(seed)
        self.level, self.human = level, human
        self.p = Position(SHAPES[size], setup)
        self.press, self.luck = press, luck
        self.limit = limit               # seconds for a move, or 0
        self.left = float(limit)
        self.shown: int | None = None    # a move that waits to be pressed
        self.flips: list[int] = []       # and the pieces that it turns
        self.past: list[Position] = []
        self.record: list[tuple] = []    # (side, square, turned)
        self.helped = False              # taken back, shown or changed
        self.halt = threading.Event()
        self.tell("start")
        self.go_on()

    @property
    def side(self) -> int:
        return self.p.side

    @property
    def computer(self) -> int:
        return -self.human

    @property
    def mine(self) -> bool:
        """Is it the turn of a person?"""
        return self.state != OVER and self.side != self.computer

    # ---- moves -----------------------------------------------------------
    def play(self, square: int) -> bool:
        """Press a square."""
        if self.state == OVER or self.moving:
            return False
        if self.shown is not None and square == self.shown:
            self.finish_move()
            return True
        if not self.mine:
            self.tell("press the light")
            return False
        flips = self.p.flips(square)
        if not flips:
            self.tell("illegal", square)
            return False
        self.shown, self.flips = square, flips
        if self.press:
            self.tell("shown", self.side, square, tuple(flips))
        else:
            self.finish_move()
        return True

    def finish_move(self) -> None:
        square, side = self.shown, self.side
        self.past.append(self.p.copy())
        flips = self.p.play(square)
        self.shown, self.flips = None, []
        self.record.append((side, square, tuple(flips)))
        self.left = float(self.limit)
        self.tell("moved", side, square, tuple(flips))
        self.pass_or_end()
        self.go_on()

    def clear(self) -> bool:
        """Take back your move before it is pressed down."""
        if self.shown is None or not self.mine:
            return False
        self.shown, self.flips = None, []
        self.tell("cleared")
        return True

    def pass_or_end(self) -> None:
        p = self.p
        if p.over():
            self.end()
        elif not p.moves():
            self.tell("passes", p.side)
            p.side = -p.side

    def end(self) -> None:
        self.state, self.wait = OVER, 0.0
        self.tell("game over", self.p.count(BLACK), self.p.count(WHITE))

    def go_on(self) -> None:
        if self.state != OVER and self.side == self.computer:
            self.halt.clear()
            self.later()

    def step(self) -> None:
        if self.state == OVER or self.side != self.computer:
            return
        p = self.p
        work = (p.men[p.side], p.men[-p.side], p.shape, self.level,
                self.dice.randrange(10 ** 9), self.luck, self.halt)
        self.think(lambda: choose(*work), self.answer)

    def answer(self, square: int) -> None:
        if self.state == OVER:
            return
        self.shown, self.flips = square, self.p.flips(square)
        if self.press:
            self.tell("shown", self.side, square, tuple(self.flips))
        else:
            self.finish_move()

    # ---- the special keys ------------------------------------------------
    def stop(self) -> None:
        """The computer plays the best move that it has found so far."""
        self.halt.set()

    def swap(self) -> bool:
        """Change sides with the computer, which moves now."""
        if not self.human or not self.mine or self.moving:
            return False
        self.shown, self.flips = None, []
        self.helped = self.helped or bool(self.record)
        self.human = -self.human
        self.tell("swapped", self.human)
        self.go_on()
        return True

    def hint(self) -> int | None:
        """The move that the computer would make for you."""
        p = self.p
        if not self.mine or self.moving or not p.moves():
            return None
        self.helped = True
        level = self.level._replace(nodes=min(self.level.nodes, 20000))
        return choose(p.men[p.side], p.men[-p.side], p.shape, level)

    def undo(self) -> bool:
        """Back to the last time that you could move. Again and again, up
        to the start."""
        if self.moving or not self.past or self.state == "edit":
            return False
        self.shown, self.flips = None, []
        while self.past:
            self.p = self.past.pop()
            self.record.pop()
            if self.side != self.computer:
                break
        self.state, self.helped = "play", True
        self.left = float(self.limit)
        self.tell("undone")
        self.go_on()
        return True

    # ---- the problem mode ------------------------------------------------
    def edit(self) -> None:
        self.state, self.helped = "edit", True
        self.shown, self.flips = None, []
        self.past, self.record = [], []

    def put(self, square: int, side: int) -> int:
        """Put a piece, or take it away. What is there now?"""
        men, bit = self.p.men, 1 << square
        there = self.p.at(square)
        men[BLACK] &= ~bit
        men[WHITE] &= ~bit
        if there != side:
            men[side] |= bit
        return self.p.at(square)

    def leave_edit(self, side: int) -> None:
        """It is always your turn, with the colour of your choice."""
        self.state, self.p.side = "play", side
        if self.human:
            self.human = side
        self.tell("edited", side)
        self.pass_or_end()
        self.go_on()

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        super().tick()
        if self.limit and self.mine and self.state == "play":
            before = self.left
            self.left -= TICK
            if self.left <= 1e-6:
                self.tell("too late")
                self.play(self.dice.choice(self.p.moves()))
            elif int(before) > int(self.left) and self.left < 3:
                self.tell("hurry")

    def moves_text(self) -> str:
        name = self.p.shape.name
        return " ".join(name(square) for _, square, _ in self.record)

    def analysis(self) -> list[tuple[int, int]]:
        """(move, worth), the best first. Near the end the worth is the
        exact count, black or white pieces more, in steps of one."""
        p = self.p
        empty = p.shape.size ** 2 - p.count(1) - p.count(-1)
        self.helped = True
        brain = Brain(p.men[p.side], p.men[-p.side], p.shape, SOLVED)
        scores = brain.scores(p.moves(), empty if empty <= 8 else 3)
        self.exact = empty <= 8
        return sorted(((s, v // 10000 if self.exact else v)
                       for s, v in scores.items()), key=lambda x: -x[1])


def random_board(dice: random.Random, moves: int, size=8) -> Position:
    """A board after so many moves by chance."""
    while True:
        p = Position(SHAPES[size])
        for _ in range(moves):
            options = p.moves()
            if not options:
                break
            p.play(dice.choice(options))
        else:
            if len(p.moves()) >= 3:
                return p


class Questions(Turns):
    """Five boards with a question. kind is count (how many pieces turn)
    or best (the best of the last moves)."""

    human = 0
    shown = None
    flips: list[int] = []

    def __init__(self, kind="count", count=5, seed=0) -> None:
        super().__init__()
        self.dice, self.kind, self.count = random.Random(seed), kind, count
        self.asked = self.good = 0
        self.next()

    @property
    def side(self) -> int:
        return self.p.side

    def next(self) -> None:
        if self.asked == self.count:
            self.state = OVER
            self.tell("questions over", self.good)
            return
        self.asked += 1
        self.tries = 0
        if self.kind == "count":
            self.p = random_board(self.dice, 8 + 5 * self.asked)
            moves = self.p.moves()
            # rather a move that turns pieces in more than one way
            self.square = max(self.dice.sample(moves, 3),
                              key=lambda s: len(self.p.flips(s)))
            self.answer = len(self.p.flips(self.square))
        else:
            while True:
                self.p = random_board(self.dice, 53)
                p = self.p
                brain = Brain(p.men[p.side], p.men[-p.side], p.shape, SOLVED)
                self.worth = brain.scores(p.moves(), 7)
                best = sorted(self.worth.values())
                if best[-1] > best[-2] and best[-1] > 0:
                    break
            self.answer = max(self.worth, key=self.worth.get)
            self.square = None
        self.tell("question", self.asked, self.square)

    def reply(self, value: int) -> None:
        if self.state == OVER:
            return
        if self.kind == "best" and value not in self.worth:
            self.tell("illegal", value)
            return
        right = value == self.answer
        self.tries += 1
        if not right and self.tries == 1:
            self.tell("wrong", value)
            return
        self.good += right and self.tries == 1
        self.tell("answered", right, self.answer)
        self.next()
