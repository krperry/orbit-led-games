"""The six games of Merlin, 1978. No sound, picture, speech or keys here.

The machine has eleven buttons with a light behind each: 0 at the top, 1 to 9
in a square, and 10 at the bottom. A light is off, steady or blinking.
RESEARCH.md says what the manual tells.
"""
import random
from collections import Counter, deque

from engine import TICK, ran_out
from players import Turns

STEADY, BLINK = "steady", "blinking"
SETUP, DONE = "setup", "done"            # choose a number first; ended
LINES = [(1, 2, 3), (4, 5, 6), (7, 8, 9), (1, 4, 7), (2, 5, 8), (3, 6, 9),
         (1, 5, 9), (3, 5, 7)]
MOST_NOTES = 48
NOTE, REST = 0.42, 0.12                  # seconds; not measured
SQUARE = (1, 2, 3, 4, 6, 7, 8, 9)
TURNS = {1: (1, 2, 4, 5), 2: (1, 2, 3), 3: (2, 3, 5, 6), 4: (1, 4, 7),
         5: (2, 4, 5, 6, 8), 6: (3, 6, 9), 7: (4, 5, 7, 8), 8: (7, 8, 9),
         9: (5, 6, 8, 9)}


class Machine(Turns):
    """The lights, and little shows of light and sound."""

    def __init__(self, seed: int = 0) -> None:
        super().__init__()
        self.dice = random.Random(seed)
        self.steady: dict[int, str] = {}
        self.show: deque = deque()       # (seconds, lights, note or None)
        self.flash: dict[int, str] | None = None
        self.left = 0.0
        self.new()

    @property
    def lights(self) -> dict[int, str]:
        return self.steady if self.flash is None else self.flash

    @property
    def moving(self) -> bool:
        return bool(self.show) or self.flash is not None

    def new(self) -> None:
        """What Same Game does."""

    def press(self, button: int) -> None: ...
    def computer_turn(self) -> None: ...

    def hit_me(self) -> None:
        self.tell("nothing")

    def add_show(self, seconds, lights, note=None) -> None:
        self.show.append((seconds, dict(lights), note))

    def tick(self) -> None:
        if self.flash is not None:
            self.left -= TICK
            if not ran_out(self.left):
                return
            self.flash = None
        if self.show:
            self.left, self.flash, note = self.show.popleft()
            if note is not None:
                self.tell("note", note)
        elif self.waiting_words:
            for event in self.waiting_words:
                self.tell(*event)
            self.waiting_words = []

    waiting_words: list = []

    def tell_after(self, *event) -> None:
        """Told when the show is over."""
        self.waiting_words = [*self.waiting_words, event]
        if not self.moving:
            self.add_show(TICK, self.steady)


class TicTacToe(Machine):
    def new(self) -> None:
        self.state, self.turn, self.winner = "play", None, None
        self.steady = {10: BLINK}

    def marks(self, kind: str) -> set[int]:
        return {n for n, light in self.steady.items()
                if light == kind and n < 10}

    def free(self) -> list[int]:
        return [n for n in range(1, 10) if n not in self.steady]

    def press(self, button: int) -> None:
        if self.state == DONE or self.turn == "merlin":
            self.tell("not your turn" if self.state != DONE else "nothing")
        elif button not in self.free():
            self.tell("taken" if 0 < button < 10 else "nothing")
        else:
            self.put(button, BLINK)

    def put(self, button: int, kind: str) -> None:
        self.steady.pop(10, None)
        self.steady[button] = kind
        self.tell("marked", button, kind)
        mine = self.marks(kind)
        self.turn = "merlin" if kind == BLINK else "you"
        if any(set(line) <= mine for line in LINES):
            self.end("you" if kind == BLINK else "merlin")
        elif not self.free():
            self.end("tie")

    def end(self, winner: str) -> None:
        self.state, self.winner = DONE, winner
        self.tell("ended", winner)

    def computer_turn(self) -> None:
        if self.state == DONE or self.turn == "you":
            self.tell("nothing")
            return
        self.put(self.best(), STEADY)

    def best(self) -> int:
        """Win, block, then the middle, a corner or a side. Not perfect."""
        for kind in (STEADY, BLINK):
            mine = self.marks(kind)
            for line in LINES:
                open_ = [n for n in line if n not in mine]
                if len(open_) == 1 and open_[0] in self.free():
                    return open_[0]
        for group in ((5,), (1, 3, 7, 9), (2, 4, 6, 8)):
            free = [n for n in group if n in self.free()]
            if free:
                return self.dice.choice(free)
        raise AssertionError("the board is full")


class MusicMachine(Machine):
    def new(self) -> None:
        self.state, self.tune, self.closed = "play", [], False
        self.steady = {}

    def press(self, button: int) -> None:
        if self.moving:
            return
        self.add_show(0.2, {button: STEADY})
        self.tell("note", button)
        if self.closed or len(self.tune) >= MOST_NOTES:
            return                       # it sounds, but is not learned
        self.tune.append(button)
        if len(self.tune) == MOST_NOTES:
            self.tell("full")

    def computer_turn(self) -> None:
        if self.moving:
            return
        if not self.tune:
            self.tell("nothing")
            return
        self.closed = True
        for button in self.tune:
            self.add_show(NOTE - 0.08, {button: STEADY}, button)
            self.add_show(0.08, {})
        self.tell_after("played")


class Echo(Machine):
    def new(self) -> None:
        self.state, self.size = SETUP, 0
        self.tune: list[int] = []
        self.at, self.errors, self.heard = 0, 0, False
        self.steady = {0: BLINK, 10: BLINK}

    def press(self, button: int) -> None:
        if self.moving:
            return
        if self.state == SETUP:
            if 1 <= button <= 9:
                self.size, self.state = button, "ready"
                self.steady = {button: STEADY}
                self.tune = [self.dice.randint(1, 10)
                             for _ in range(button)]
                self.tell("size", button)
            else:
                self.tell("nothing")
        elif self.state == "repeat":
            if button == self.tune[self.at]:
                self.add_show(0.2, {button: STEADY})
                self.tell("note", button)
            else:
                self.errors += 1
                self.tell("wrong", button)
            self.at += 1
            if self.at == self.size:
                self.state = DONE
                self.steady = ({self.errors: STEADY} if self.errors else
                               {n: BLINK for n in SQUARE})
                self.tell("ended", self.errors)
        else:
            self.tell("nothing")

    def computer_turn(self) -> None:
        if self.moving or self.state == SETUP:
            self.tell("nothing")
            return
        self.steady, self.state = {}, "repeat"
        self.at = self.errors = 0
        for button in self.tune:
            self.add_show(NOTE, {button: STEADY}, button)
            self.add_show(REST, {})
        self.tell_after("your turn")


class Blackjack13(Machine):
    """Buttons 1 to 10 are the only ten cards."""
    chips = 5

    def new(self) -> None:
        if not 0 < self.chips < 10:
            self.chips = 5
        self.state, self.winner = "play", None
        self.deck = list(range(1, 11))
        self.dice.shuffle(self.deck)
        self.you, self.merlin = [self.deck.pop()], [self.deck.pop()]
        self.look()
        self.add_show(0.5, {self.chips: STEADY})
        self.tell_after("dealt")

    def look(self) -> None:
        self.steady = {**{n: BLINK for n in self.you},
                       **{n: STEADY for n in self.merlin}}

    def hit_me(self) -> None:
        if self.state == DONE:
            self.tell("nothing")
            return
        self.you.append(self.deck.pop())
        self.look()
        self.tell("card", self.you[-1], sum(self.you))
        if sum(self.you) > 13:
            self.end("merlin", "bust")

    def press(self, button: int) -> None:
        self.tell("nothing")

    def computer_turn(self) -> None:
        if self.state == DONE:
            self.tell("nothing")
            return
        while sum(self.merlin) < 10:
            self.merlin.append(self.deck.pop())
        self.look()
        mine, his = sum(self.you), sum(self.merlin)
        if his > 13:
            self.end("you", "merlin bust")
        else:
            self.end("you" if mine > his else
                     "merlin" if his > mine else "tie", "")

    def end(self, winner: str, why: str) -> None:
        self.state, self.winner = DONE, winner
        self.chips += {"you": 1, "merlin": -1, "tie": 0}[winner]
        self.tell("ended", winner, why)


class MagicSquare(Machine):
    def new(self) -> None:
        self.state, self.presses = "play", 0
        on = set(SQUARE)
        while on == set(SQUARE):
            for button in self.dice.sample(range(1, 10),
                                           self.dice.randint(2, 7)):
                on ^= set(TURNS[button])
        self.set(on)
        self.add_show(0.8, {n: BLINK for n in SQUARE})
        self.tell_after("puzzle")

    def set(self, on: set[int]) -> None:
        self.steady = {n: BLINK for n in sorted(on)} or {10: BLINK}

    @property
    def on(self) -> set[int]:
        return {n for n in self.steady if n < 10}

    def press(self, button: int) -> None:
        if button not in TURNS or self.moving or (
                self.state == DONE and not self.free_play):
            self.tell("nothing")
            return
        self.presses += 1
        self.set(self.on ^ set(TURNS[button]))
        self.tell("turned", button)
        if self.on == set(SQUARE):
            self.state = DONE
            self.tell("ended", self.presses)

    free_play = False

    def computer_turn(self) -> None:
        self.tell("nothing")


def compare(secret: list[int], guess: list[int]) -> tuple[int, int]:
    """Digits in the right place, and digits that belong elsewhere."""
    right = sum(a == b for a, b in zip(secret, guess))
    both = sum((Counter(secret) & Counter(guess)).values())
    return right, both - right


class Mindbender(Machine):
    def new(self) -> None:
        self.state, self.size = SETUP, 0
        self.secret: list[int] = []
        self.typed: list[int] = []
        self.tries: list[tuple[list[int], int, int]] = []
        self.steady = {0: BLINK, 10: BLINK}

    def press(self, button: int) -> None:
        if not 1 <= button <= 9 or self.state == DONE:
            self.tell("nothing")
        elif self.state == SETUP:
            self.size, self.state = button, "play"
            self.secret = [self.dice.randint(1, 9) for _ in range(button)]
            self.steady = {10: BLINK}
            self.tell("size", button)
        else:
            self.typed.append(button)
            self.tell("typed", button)
            if len(self.typed) == self.size:
                self.compare()

    def compare(self) -> None:
        right, near = compare(self.secret, self.typed)
        self.tries.append((self.typed, right, near))
        self.typed = []
        self.steady = {n + 1: BLINK if n < right else STEADY
                       for n in range(right + near)} or {10: BLINK}
        if right == self.size:
            self.state = DONE
            self.tell("ended", len(self.tries))
        else:
            self.tell("clue", right, near)

    def computer_turn(self) -> None:
        self.tell("nothing")
