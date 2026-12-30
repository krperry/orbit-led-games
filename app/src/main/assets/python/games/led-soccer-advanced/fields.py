"""What the games on a field share: held arrows, sides, and the guide.

This file is the same in all games that have it. The guide is a round of
short sounds, one after the other, that tells a blind player what the lights
show. A Play lists them in scene().
"""
import pygame

from players import OVER, Play

PEOPLE = "Players"
ONE, TWO = "1, against the computer", "2, taking turns"
PEOPLE_OPTION = {PEOPLE: ((ONE, TWO), ONE)}
ARROWS = {
    pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_UP: (0, 1),
    pygame.K_DOWN: (0, -1), pygame.K_HOME: (-1, 1), pygame.K_PAGEUP: (1, 1),
    pygame.K_END: (-1, -1), pygame.K_PAGEDOWN: (1, -1),
    pygame.K_KP4: (-1, 0), pygame.K_KP6: (1, 0), pygame.K_KP8: (0, 1),
    pygame.K_KP2: (0, -1), pygame.K_KP7: (-1, 1), pygame.K_KP9: (1, 1),
    pygame.K_KP1: (-1, -1), pygame.K_KP3: (1, -1)}
LETTERS = {pygame.K_a: (-1, 0), pygame.K_d: (1, 0), pygame.K_w: (0, 1),
           pygame.K_s: (0, -1)}
TOGETHER = 0.045                         # two arrows this close are one step
WAY_WORDS = {(-1, 0): "left", (1, 0): "right", (0, 1): "up",
             (0, -1): "down", (-1, 1): "up and left", (1, 1): "up and right",
             (-1, -1): "down and left", (1, -1): "down and right"}


def add(ways) -> tuple[int, int]:
    """Several arrows at once make one direction."""
    x, y = sum(w[0] for w in ways), sum(w[1] for w in ways)
    return (x > 0) - (x < 0), (y > 0) - (y < 0)


def and_list(words: list[str]) -> str:
    return words[0] if len(words) == 1 else \
        ", ".join(words[:-1]) + " and " + words[-1]


class FieldPlay(Play):
    COUNT_IN = True
    BEAT = 0.17                          # from one sound of the guide on

    def __init__(self, app, seed, **how):
        self.held: dict[int, tuple] = {}     # arrows that are down
        self.fresh: list[tuple] = []         # pressed, not yet a step
        self.fresh_wait = self.beat = 0.0
        self.round: list[tuple] = []         # what the guide still plays
        super().__init__(app, seed, **how)

    # ---- who plays -------------------------------------------------------
    @property
    def alone(self) -> bool:
        return self.app.chosen[PEOPLE] == ONE

    @property
    def robots(self) -> tuple[int, ...]:
        return (1,) if self.alone else ()

    @property
    def mine(self) -> bool:
        """Does a person have the ball?"""
        return self.game.team not in self.robots

    def name(self, team: int) -> str:
        return (("you", "the computer") if self.alone
                else ("Home", "Visitor"))[team]

    def owner(self, team: int) -> str:
        return (("your", "the computer's") if self.alone
                else ("Home's", "Visitor's"))[team]

    def scores_text(self) -> str:
        a, b = self.game.scores
        names = ("You", "the computer") if self.alone else (
            "Home", "Visitor")
        return f"{names[0]} {a}, {names[1]} {b}."

    def result_text(self) -> str:
        a, b = self.game.scores
        if a == b:
            return f"A tie, {a} to {b}."
        won = int(b > a)
        who = ("You win", "The computer wins") if self.alone else (
            "Home wins", "Visitor wins")
        return f"{who[won]}, {max(a, b)} to {min(a, b)}."

    def keep_win(self) -> str:
        """The high score is the lead, when a person beats the computer."""
        a, b = self.game.scores
        return self.keep(a - b) if self.alone and a > b else ""

    # ---- arrows ----------------------------------------------------------
    def arrow(self, key: int) -> bool:
        """For games with diagonal steps: collect the arrows of a step."""
        if key not in ARROWS:
            return False
        self.held[key] = ARROWS[key]
        if not self.fresh:
            self.fresh_wait = TOGETHER
        self.fresh.append(ARROWS[key])
        return True

    def release(self, key):
        self.held.pop(key, None)

    def let_go(self):
        self.held.clear()
        self.fresh.clear()

    def step_arrows(self, seconds: float) -> None:
        """Make one step of the arrows that were pressed together."""
        if self.fresh:
            self.fresh_wait -= seconds
            if self.fresh_wait <= 0:
                way = add([*self.fresh, *(w for w in self.held.values()
                                          if w not in self.fresh)])
                self.fresh.clear()
                if way != (0, 0):
                    self.step(way)
                    self.show_events()

    def step(self, way: tuple[int, int]) -> None:
        """One press of the arrows, for games that use step_arrows()."""

    # ---- the guide -------------------------------------------------------
    def scene(self) -> list[tuple]:
        """(channel, sound, details, side) for each thing on the field."""
        return []

    def guide(self, seconds: float) -> None:
        self.beat -= seconds
        if self.beat > 0:
            return
        if not self.round:
            self.round = list(self.scene())
        self.beat = self.BEAT
        if self.round:
            group, name, details, side = self.round.pop(0)
            if name:
                self.app.play(group, name, *details, side=side)

    def listen(self, seconds):
        self.step_arrows(seconds)
        if self.game.moving:
            self.guide(seconds)

    # ---- the rest --------------------------------------------------------
    def note(self, text, *more, **how):
        super().note(" ".join(text.split()), *more, **how)

    def quiet_note(self, text: str) -> None:
        """Something in the middle of play: shown and kept, not spoken."""
        self.log.append(text)
        self.app.message = text

    def prompt(self): return self.what_to_do()

    def board_view(self):
        return (*super().board_view(), self.game.state)

    def over_text(self):
        return "Press Enter for the menu." if self.game.state == OVER else ""
