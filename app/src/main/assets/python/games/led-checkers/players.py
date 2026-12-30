"""One running game, and the app around it.

This file is the same in all games that have it. Every line of the menu that
starts a game has a Play: its rules are in self.game, and the Play has the
keys, words, sounds and picture. App.now is the Play that runs now.
"""
import threading
from collections import deque
from typing import Any, Callable

import pygame

from engine import TICK, Engine, ran_out
from gamemenu import DRILLS, ORIGINAL, GameMenu
from panel import HEIGHT, WIDTH
from shell import LEARN, QUIZ, Shell, save

OVER = "over"                            # every game has this state
PACE = "Computer speed"
PACES = {"slow": 1.4, "regular": 0.8, "fast": 0.35}
PACE_OPTION = {PACE: (tuple(PACES), "regular")}
LEVEL = "Computer players"
LEVELS = ("easy", "regular", "hard")
LEVEL_OPTION = {LEVEL: (LEVELS, "regular")}
ACT = (pygame.K_RETURN, pygame.K_SPACE)


class Turns(Engine):
    """A game of turns. The computer waits a little before each of its own.
    """
    AT_ONCE = False                      # the tests set it: think in place

    def __init__(self, pace: float = 0.8) -> None:
        super().__init__()
        self.pace, self.wait, self.state = pace, 0.0, "play"
        self.thoughts: list | None = None
        self.then: Callable | None = None

    @property
    def moving(self) -> bool:
        """Is the computer doing something?"""
        return self.wait > 0 or self.thoughts is not None

    def later(self, share: float = 1.0) -> None:
        self.wait = max(TICK, self.pace * share)

    def tick(self) -> None:
        if self.thoughts:                # a thread put its answer there
            answer, self.thoughts, then = self.thoughts[0], None, self.then
            if isinstance(answer, Exception):
                raise answer
            then(answer)
        elif self.wait > 0:
            self.wait -= TICK
            if ran_out(self.wait):
                self.wait = 0.0
                self.step()

    def step(self) -> None:
        """What the computer does when its wait is over."""

    def think(self, work: Callable[[], Any], then: Callable) -> None:
        """Work that may take long goes on beside the game.

        work must use copies only. Keys and pictures go on meanwhile.
        """
        self.thoughts, self.then = thoughts, _ = [], then

        def run():
            try:
                thoughts.append(work())
            except Exception as error:   # shown by the main thread
                thoughts.append(error)
        if self.AT_ONCE:
            run()
        else:
            threading.Thread(target=run, daemon=True).start()


class Play:
    """The keys, words, sounds and picture of one kind of game."""
    HINT = ""
    COUNT_IN = False                     # do things move by themselves?
    RECORD = ""                          # the name of its high score
    LESS = False                         # is a lower number a better one?
    TOPIC = "How to play"                # its page in the Help menu
    HELP: list[str] = []
    KEYS: list[tuple[str, str]] = []     # for the table in README.md
    game: Any

    def __init__(self, app, seed: int, **how) -> None:
        self.app, self.seed, self.how = app, seed, how
        self.notes: list[str] = []       # told when the player must act
        self.log: deque[str] = deque(maxlen=60)
        self.after = 0.3                 # seconds from a sound to the words
        self.setup(**how)

    def setup(self, **how) -> None:
        raise NotImplementedError

    # ---- options ---------------------------------------------------------
    @property
    def pace(self) -> float:
        return PACES[self.app.chosen.get(PACE, "regular")]

    @property
    def level(self) -> int:
        return LEVELS.index(self.app.chosen.get(LEVEL, "regular"))

    # ---- keys ------------------------------------------------------------
    def questions(self) -> dict[int, Callable[[], str]]:
        """Keys that ask something, and what makes the answer."""
        return {}

    def press(self, key: int) -> None: ...
    def release(self, key: int) -> None: ...
    def let_go(self) -> None: ...

    def game_key(self, key: int) -> None:
        ask = {pygame.K_r: self.log_text, **self.questions()}
        if key in ask:
            self.say(ask[key]())
        elif self.game.state == OVER:
            if key in ACT:
                self.app.leave_game()
                return
        else:
            self.press(key)
        self.show_events()

    def game_key_up(self, key: int) -> None:
        self.release(key)
        self.show_events()

    # ---- words -----------------------------------------------------------
    def say(self, text: str) -> None:
        """Say it now. A result that still waits is not lost."""
        waiting = [each for _, each in self.app.pending]
        self.app.say(" ".join([*waiting, text]).strip())

    def note(self, text: str, log: bool = True, needed: bool = True,
             short: str = "") -> None:
        """Something happened. It is told when it is the player's turn.

        needed is False if nobody has to act on it. short is for players who
        want fewer words.
        """
        if self.app.brief and short:
            text = short
        if needed or self.app.chosen["Announcements"] != "off":
            self.notes.append(text)
        self.app.message = text
        if log:
            self.log.append(text)

    def log_text(self) -> str:
        return " ".join(list(self.log)[-8:]) or "Nothing has happened yet."

    def ready_text(self) -> str: return ""
    def score_line(self) -> str: return ""
    def prompt(self) -> str: return ""
    def what_to_do(self) -> str: return self.ready_text()

    def go_on_text(self) -> str:
        return ("Press Enter for the menu." if self.game.state == OVER
                else self.what_to_do())

    # ---- time ------------------------------------------------------------
    def busy(self) -> bool:
        """Does something go on that a player should not miss?"""
        return bool(self.game.moving)

    def advance(self, seconds: float) -> None:
        self.game.update(seconds)
        self.show_events()
        self.listen(seconds)

    def listen(self, seconds: float) -> None:
        """Sounds that repeat."""

    def show_events(self) -> None:
        for kind, *details in self.game.take_events():
            handler = getattr(self, "on_" + kind.replace(" ", "_"), None)
            if handler:
                handler(*details)
        if self.app.now is self or self.app.now is None:
            self.tell_notes()

    def tell_notes(self) -> None:
        if self.notes and not self.game.moving:
            text, self.notes = " ".join(self.notes), []
            self.app.announce(self.after, text, needed=True)
            self.app.message = text
            self.after = 0.3

    # ---- high scores -----------------------------------------------------
    def keep(self, value: float, name: str = "") -> str:
        name = name or self.RECORD
        if not name:
            return ""
        return self.app.keep_best(name, value, self.LESS)

    # ---- lessons, picture and self-test ----------------------------------
    @classmethod
    def learn_items(cls) -> list[tuple]: return []

    def board_view(self) -> tuple:
        """The picture is drawn again when this changes."""
        return (self.game.state, self.game.ticks // 6 if self.busy() else 0,
                len(self.log), self.app.message)

    def draw(self, panel, surface: pygame.Surface) -> None: ...

    def try_out(self) -> None:
        """Get something going, for the self-test."""


def topics(plays: dict) -> dict[str, list[str]]:
    """The pages of help: one for each kind of game."""
    return {maker.TOPIC: maker.HELP for maker, _ in plays.values()}


def pages(plays: dict, practice: tuple = (), settings: tuple = (),
          game: tuple = ()) -> dict[str, list[str]]:
    """The menu pages that all these games have."""
    return {DRILLS: [*practice],
            "Settings": [*settings],
            "Help": [LEARN, QUIZ, *topics(plays), "Full help page", "About"],
            "Game menu": ["Go on with the game", PlayApp.AGAIN, *game,
                          "Settings", "Help", "Leave the game"]}


class PlayApp(GameMenu, Shell):
    """An App whose menu lines each start a Play."""
    PLAYS: dict[str, tuple[type[Play], dict]] = {}
    TRIES: tuple[str, ...] = ()          # started by the self-test; the
    now: Play | None = None              # last one must have time in it
    PICTURE: type = None                 # the Panel that draws the game
    AGAIN = "Start again"

    def __init__(self, **more):
        self.line = ""
        super().__init__(panel=self.PICTURE, **more)
        self.panel.hot = []

    # ---- starting --------------------------------------------------------
    @property
    def original(self) -> Play | None:
        return self.now if self.game_type == ORIGINAL else None

    def actions(self) -> dict[str, Callable]:
        found = {line: (lambda line=line: self.start_play(line))
                 for line in self.PLAYS}
        found["Play"] = self.play_chosen
        found[self.AGAIN] = lambda: self.start_play(self.line)
        return found

    def start_play(self, line: str, seed: int | None = None) -> None:
        maker, how = self.PLAYS[line]
        self.line = line
        self.now = None
        self.now = maker(self, self.rng.randrange(10 ** 9)
                         if seed is None else seed, **how)
        self.game, self.HINT = self.now.game, self.now.HINT
        self.begin(self.now.ready_text())
        self.now.show_events()

    def leave_game(self) -> None:
        super().leave_game()
        self.now = None

    def try_out(self) -> None:
        for line in self.TRIES or tuple(self.PLAYS)[:1]:
            self.start_play(line, 1)
            self.now.try_out()
            self.now.show_events()
            self.draw()
        self.duck = 0.0

    def keep_best(self, name: str, value: float, less: bool) -> str:
        if not less:
            return self.keep_record(name, value)
        if value >= self.records.get(name, float("inf")):
            return ""
        self.records[name] = value
        save(self.folder / "scores.json", self.records)
        return " A new best result!"

    # ---- everything else is the Play's work ------------------------------
    def game_key(self, key): self.now.game_key(key)
    def game_key_up(self, key): self.now.game_key_up(key)
    def advance(self, seconds): self.now.advance(seconds)
    def score_line(self): return self.now.score_line()
    def prompt(self): return self.now.prompt()
    def what_to_do(self): return self.now.what_to_do()
    def go_on_text(self): return self.now.go_on_text()
    def board_view(self): return self.now.board_view()

    def busy(self):
        return bool(self.now and self.now.busy())

    def let_go(self):
        if self.now:
            self.now.let_go()

    def draw_board(self, surface):
        self.panel.hot = []
        self.now.draw(self.panel, surface)

    def go_on(self):
        super().go_on()
        if self.count_in > 0 and not self.now.COUNT_IN:
            self.count_in = 0.0          # the player has all the time
            self.stop_sounds()
            self.say(f"Go on. {self.go_on_text()}")

    def learn_items(self):
        """The sounds of the kinds of game of the chosen type."""
        found, names = [], set()
        for line in self.GAMES[self.game_type]:
            if line not in self.PLAYS:   # it starts one of the others
                continue
            for item in self.PLAYS[line][0].learn_items():
                if item[0] not in names:
                    names.add(item[0])
                    found.append(item)
        return found

    def click(self, position):
        """The mouse can press the keys that the picture shows."""
        if self.page != "game" or self.tip or self.deaf > 0:
            super().click(position)
            return
        area = self.picture_area()
        x = (position[0] - area.x) * WIDTH // area.w
        y = (position[1] - area.y) * HEIGHT // area.h
        for box, key in reversed(self.panel.hot):
            if box.collidepoint(x, y):
                self.key(key)
                self.key_up(key)
                return
