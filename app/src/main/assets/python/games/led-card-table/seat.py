"""One game at the table, in a process of its own.

The game is used as it is. A small class on top of its App gives it the
settings of the table and the folder of the player, and can put it aside.
The table gets only the messages in WORDS: never cards, hands or seeds.
"""
import importlib.util
import json
import os
import sys
import tempfile
from multiprocessing.connection import Client
from pathlib import Path
from typing import Any

GAMES = Path(__file__).parent / "games"
ADDRESS, KEY = "LED_TABLE_ADDRESS", "LED_TABLE_KEY"
ASIDE = "Put the game aside"
OPENING = "Opening announcement"
WORDS = ("here", "playing", "ended", "setting", "aside")


class OnlyThisGame:
    """Finds the modules of the game before those of the table.

    Both have a shell.py, a picture.py and so on.
    """
    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def find_spec(self, name, path=None, target=None):
        file = self.folder / f"{name}.py"
        if path is None and "." not in name and file.is_file():
            return importlib.util.spec_from_file_location(name, file)
        return None


def load_game(folder: str) -> type:
    """The App of the game in this folder."""
    path = GAMES / folder
    if folder not in os.listdir(GAMES) or not (path / "main.py").is_file():
        raise SystemExit(f"There is no game {folder}")
    sys.meta_path.insert(0, OnlyThisGame(path))
    import main
    return main.App


def give_way(process: int) -> None:
    """Let another of our programs bring its window to the front."""
    if sys.platform == "win32" and process:
        import ctypes
        ctypes.windll.user32.AllowSetForegroundWindow(process)


class NoTable:
    """What a game has that was started without the table."""
    def send(self, word: tuple) -> None: ...
    def poll(self, seconds: float = 0) -> bool: return False
    def recv(self) -> Any: raise EOFError


def seated(app_class: type, table: Any, wishes: dict) -> type:
    """The game's App, as it plays at the table."""
    import pygame

    import players
    import shell
    import together
    shared = dict(wishes.get("settings", {}))    # the table's settings
    ours = {OPENING: "off"}              # only for now, and never saved
    own: dict[str, str] = {}             # what the game itself had saved
    really_save = shell.save

    def save(path: Path, data: dict) -> None:
        if path.name == "settings.json":
            data = {name: own.get(name, value)
                    if name in shared or name in ours else value
                    for name, value in data.items()}
        really_save(path, data)
    shell.save = players.save = save

    class Seated(app_class):
        if wishes.get("folder"):
            FOLDER = Path(wishes["folder"])

        def __init__(self, **more):
            self.told_end = True
            super().__init__(**more)
            if wishes.get("aside"):
                lines = self.pages["Game menu"]
                self.pages["Game menu"] = [*lines[:-1], ASIDE, lines[-1]]
            self.first = 0.0             # seconds until the wished start
            if wishes.get("start"):
                self.pending.clear()
                self.first = self.deaf = 1.0     # after the window title
            self.tell("here", os.getpid())

        def tell(self, *word) -> None:
            try:
                table.send(word)
            except (OSError, ValueError):
                pass                     # the table is gone; play on

        # ---- settings ----------------------------------------------------
        def put_on(self) -> None:
            for name, value in {**shared, **ours}.items():
                if name in self.options and value in self.options[name][0]:
                    self.chosen[name] = value

        def load_options(self):
            chosen = super().load_options()
            own.update(chosen)
            self.put_on()
            return chosen

        def set_option(self, name, value):
            ours.pop(name, None)
            if name in shared:
                shared[name] = value
                self.tell("setting", name, value)
            super().set_option(name, value)

        def keep_own(self, name):
            if name not in shared:       # or else it is the table's
                super().keep_own(name)

        def restore(self):
            ours.clear()
            own.clear()
            values = together.start_values()
            for name in shared:
                if name in self.options:
                    shared[name] = values.get(name, self.options[name][1])
                    self.tell("setting", name, shared[name])
            super().restore()

        # ---- what the table is told --------------------------------------
        def actions(self):
            return {**super().actions(), ASIDE: self.put_aside}

        def start_play(self, line, seed=None):
            super().start_play(line, seed)
            self.told_end = False
            self.tell("playing", line)

        def update(self, seconds):
            if self.first > 0:
                self.first -= seconds
                if self.first <= 0:
                    self.start_wish(**wishes["start"])
            super().update(seconds)
            if not self.told_end and self.now and \
                    self.now.game.state == players.OVER:
                self.told_end = True
                self.tell("ended")

        def start_wish(self, line="", kind="", practice=False, learn=False):
            """What the player chose at the table."""
            self.deaf = 0.0
            if learn:
                self.open_page(shell.LEARN)
                return
            import gamemenu
            choices = [(gamemenu.TYPE, kind)]
            if practice:                 # does not change what is saved
                ours.update(choices)
                self.put_on()
                self.match_menus()
            else:
                choices.append((gamemenu.game_line(kind, self.GAMES), line))
                for name, value in choices:
                    if name in self.options:
                        self.set_option(name, value)
            self.start_play(line)

        # ---- aside -------------------------------------------------------
        def put_aside(self) -> None:
            """Hide the window until the table says go on.

            The game menu is open, so no card shows when it comes back.
            """
            from pygame.window import Window
            self.stop_sounds()
            self.pending.clear()
            self.hush()
            window = Window.from_display_module()
            give_way(wishes.get("process", 0))
            window.hide()
            self.tell("aside")
            word = self.wait_for_word()
            if word[0] != "go on":
                self.running = False
                return
            full = self.chosen["Full screen"]
            if shared:
                shared.update(word[1])
                self.put_on()
            if self.chosen["Full screen"] != full:
                self.open_window()
                window = Window.from_display_module()
            window.show()
            window.focus()
            pygame.event.clear()
            self.drawn, self.choice, self.deaf = None, 0, 0.6
            self.message = "The game is stopped."
            self.say_later(0.7, f"{self.NAME}. The game is stopped. "
                           f"{self.page_items()[0]}")

        def wait_for_word(self) -> tuple:
            while True:
                pygame.event.pump()      # also tells the log we are alive
                if pygame.event.peek(pygame.QUIT):
                    return ("close",)
                try:
                    if table.poll(0.05):
                        return table.recv()
                except (EOFError, OSError):
                    return ("close",)    # the table is gone

        def run(self):
            try:
                super().run()
            finally:
                give_way(wishes.get("process", 0))
    return Seated


def describe(app_class: type) -> dict:
    """What the table wants to know about a game. See make_games.py."""
    import gamemenu
    return {"name": app_class.NAME, "version": app_class.VERSION,
            "types": {kind: list(lines)
                      for kind, lines in app_class.GAMES.items()},
            "practice": list(app_class.PAGES[gamemenu.DRILLS]),
            "records": dict(app_class.RECORDS)}


def self_test(app_class: type) -> str:
    """Start the game, draw it and make its sounds, in silence."""
    with tempfile.TemporaryDirectory() as folder:
        app = seated(app_class, NoTable(), {"folder": folder})(
            speak=lambda text, interrupt=True: None)
        app.draw()
        app.try_out()
        app.draw()
        items = app.learn_items()
        for _, _, name, details, side in items:
            side, reach = side if isinstance(side, tuple) else (side, 3)
            app.sound(name, *details, side=side, reach=reach)
        return f"{len(items)} sounds"


def play(folder: str, arguments: list[str]) -> int:
    if arguments[:1] == ["--self-test"]:
        try:
            words, failed = f"ok {folder}: {self_test(load_game(folder))}", 0
        except Exception as error:
            words, failed = f"FAILED {folder}: {error!r}", 1
        Path(arguments[1]).write_text(words + "\n", encoding="utf-8")
        return failed
    app_class = load_game(folder)
    if arguments[:1] == ["--describe"]:
        Path(arguments[1]).write_text(
            json.dumps(describe(app_class), indent=1) + "\n",
            encoding="utf-8", newline="\n")
        return 0
    import together                      # only now, as the game may have it
    table, wishes = NoTable(), {}
    if ADDRESS in os.environ:
        table = Client(os.environ.pop(ADDRESS),
                       authkey=bytes.fromhex(os.environ.pop(KEY)))
        wishes = table.recv()
    silent = {"speak": lambda text, interrupt=True: None} \
        if wishes.get("silent") else {}  # the tests must not talk
    together.run(lambda: seated(app_class, table, wishes)(**silent),
                 app_class.NAME, app_class.VERSION, folder)
    return 0
