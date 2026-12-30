"""The handheld of 1980: six lights, and one of them stays on.

Darts and Safari are the same game with another card in front of it.
"""
import random

from engine import TICK
from players import OVER, Turns

TRIES, GOAL = 5, 90
SHORTEST = 1.0                           # the light runs at least so long
STEP = 0.05                              # seconds on each light
# (name, points) of the six lights. The box tells all of Safari, and the 50
# for the bull. The other numbers of the dart card are guesses.
CARDS = {
    "darts": (("bullseye", 50), ("twenty", 20), ("fifteen", 15),
              ("ten", 10), ("five", 5), ("miss", 0)),
    "safari": (("lion", 20), ("giraffe", 10), ("zebra", 10),
               ("elephant", 0), ("evil spirit", -10), ("quicksand", -20))}


class Lights(Turns):
    """Up to four players, or you and the computer, take turns."""

    def __init__(self, card="darts", seed=0, players=2, computer=True,
                 pace=0.8) -> None:
        super().__init__(pace)
        self.dice = random.Random(seed)
        self.card, self.lights = card, CARDS[card]
        self.scores = [0] * players
        self.tries = [0] * players
        self.computer = 1 if computer else -1
        self.now = 0                     # the player whose turn it is
        self.light = -1                  # the light that is on
        self.running = 0.0               # how long it runs already
        self.held = False
        self.tell("start")

    @property
    def moving(self) -> bool:
        return self.running > 0 or super().moving

    def press(self) -> bool:
        """PLAY is pressed. The light runs until you let go."""
        if self.state == OVER or self.moving:
            return False
        self.running, self.held = TICK, True
        self.tell("runs", self.now)
        return True

    def let_go(self) -> None:
        self.held = False

    def step(self) -> None:
        """The computer presses the button, and lets go."""
        self.press()
        self.held = False

    def tick(self) -> None:
        if not self.running:
            super().tick()
            return
        self.running += TICK
        if int(self.running / STEP) != int((self.running - TICK) / STEP):
            others = [i for i in range(6) if i != self.light]
            self.light = self.dice.choice(others)
            self.tell("light", self.light)
        if self.running >= SHORTEST and not self.held:
            self.stop()

    def stop(self) -> None:
        self.running = 0.0
        # every light has the same chance, whenever you let go
        self.light = self.dice.randrange(6)
        name, points = self.lights[self.light]
        who = self.now
        self.scores[who] += points
        self.tries[who] += 1
        self.tell("stops", who, name, points, self.scores[who],
                  self.tries[who])
        if self.card == "darts" and self.scores[who] > GOAL:
            self.end([who])
        elif min(self.tries) == TRIES:
            best = max(self.scores)
            self.end([i for i, score in enumerate(self.scores)
                      if score == best])
        else:
            self.now = (who + 1) % len(self.scores)
            if self.now == self.computer:
                self.later(1.5)

    def end(self, winners: list[int]) -> None:
        self.state = OVER
        self.tell("game over", tuple(winners))
