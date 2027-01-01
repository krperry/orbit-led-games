"""Runs one of the games on the Orbit Speak.

The games are the PC games, unchanged. This finds a game, gives it the parts
in stubs/ in place of pygame, takes away the menu lines that are about a
picture, and runs its clock.
"""
import importlib
import importlib.util
import os
import queue
import sys
import time
import traceback
import types
from pathlib import Path

from orbit import seats

sys.modules.setdefault(                  # seat.py of Card Table names it, and
    "multiprocessing.connection",        # never uses it here
    types.SimpleNamespace(Client=None, Listener=None))
collecting = False             # tools/update_games.py sets this
# Lines about a picture, or that the app decides for itself.
HIDDEN = ("Sounds for blind players", "Display", "Full help page",
          "Try the sound device again", "Opening announcement", "Speakers",
          "Full screen", "Game controller")
# Functions in the games' sounds.py that do not return a sound.
NOT_SOUNDS = ("note", "is_curving", "ball_pan", "runner_pan", "runner_note",
              "defender_pitch", "to_pcm", "zone")
TABLE = "led-card-table"
SITTING = 0.7                  # seconds for the table to say which game
STEP = 0.004                   # seconds to wait for a key


def modules_of(code: str) -> dict:
    """The modules that belong to one game: its own, and the stubs."""
    return {name: module for name, module in list(sys.modules.items())
            if (getattr(module, "__file__", None) or "").startswith(code)
            or name == "orbit.keys"}


def load(name: str, file: Path):
    """Import one file that is not found by its name alone."""
    spec = importlib.util.spec_from_file_location(name, file)
    sys.modules[name] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


def import_game(folder: str, code: str):
    """The game's main module. The games all use the same module names.

    code is the folder with games/ and stubs/ in it.
    """
    stubs, games = str(Path(code) / "stubs"), Path(code) / "games"
    sys.path[:] = [stubs, str(games / folder), *(
        path for path in sys.path if not path.startswith(code))]
    for name in modules_of(code):
        del sys.modules[name]
    importlib.invalidate_caches()
    own = games / folder / "picture.py"
    if own.is_file():                    # it has words that are spoken
        load("picture", own)
    waves = importlib.import_module("waves")
    if not collecting:
        waves.open_sounds(games / folder / "sounds.json")
    waves.wanted = set() if collecting else None
    sounds = importlib.import_module("sounds")
    for name in list(vars(sounds)):
        if name in waves.made or name in waves.ROWS or (waves.wanted is not None and callable(
                getattr(sounds, name)) and is_sound(folder, name)):
            setattr(sounds, name, getattr(waves, name))
    if hasattr(sounds, "to_pcm"):
        sounds.to_pcm = waves.to_pcm
    return importlib.import_module("main")


def is_sound(folder: str, name: str) -> bool:
    return name not in NOT_SOUNDS or (folder, name) == ("led-merlin", "note")


class Runner:
    """One game. With a seat, it is a game that Card Table started."""

    def __init__(self, host, folder: str, code: str, data: str,
                 announce: bool, seat=None):
        os.environ["APPDATA"] = data
        self.code, self.data, self.seat = code, data, seat
        self.guest: Runner | None = None     # the game at the table that runs
        self.sitting = SITTING
        self.host, self.folder = host, folder
        self.events: queue.SimpleQueue = queue.SimpleQueue()
        self.active = True
        self.spoke = ["", 0.0, 0.0, 0]   # text, when, how long, repeats
        self.again = 0.0                 # when to say it again
        self.main = import_game(folder, code)
        self.pg = sys.modules["pygame"]
        self.pg.host = host
        self.pg.Channel.made.clear()
        self.keys = importlib.import_module("orbit.keys")
        self.presses = self.keys.Presses(folder)
        self.presses.active = self.still_on
        self.presses.state = self.state
        # The last question of F4, and seconds since then.
        self.asked, self.since = -1, 0.0
        self.button = 5                  # of Merlin, where the arrows are
        self.phrases = importlib.import_module("orbit.phrases").Phrases(
            folder)
        sys.modules["webbrowser"].open = self.show_manual
        self.app = self.make_app(announce)
        self.modules, self.path = modules_of(code), list(sys.path)

    # ---- making the game fit ---------------------------------------------
    def make_app(self, announce: bool):
        main = self.main
        football = self.folder == "led-football"
        app_class = main.App
        pages = {"": main.HELP, "About": main.ABOUT} if football else getattr(
            main, "TEXTS", getattr(main.App, "TEXTS", {}))
        texts = {id(parts): parts for parts in pages.values()}
        for parts in texts.values():     # some pages share one list
            parts[:] = [text for text in map(self.phrases, parts) if text]
        self.phrases.add_notes(pages)
        if self.seat:
            app_class = seats.seated(
                load("seat", Path(self.code) / "games" / TABLE / "seat.py"),
                app_class, self.seat)
        elif self.folder == TABLE:
            app_class.PLACE = Path(self.code) / "games"
        elif self.folder == "led-brick-bounce":
            # The game has this itself: a press starts the paddle, and the
            # next one stops it.
            values, _ = app_class.OPTIONS["Paddle keys"]
            app_class.OPTIONS["Paddle keys"] = values, "go until stopped"
        options = dict(speak=self.speak, reader=lambda: True)
        if not football:
            options["hush"] = self.hush
        app = app_class(**options)
        pages = getattr(app, "pages", None) or main.PAGES
        for lines in pages.values():
            if isinstance(lines, list):
                lines[:] = [line for line in lines if line not in HIDDEN]
        if football:
            app.indicators = True
        else:
            app.chosen["Sounds for blind players"] = "on"
        app.welcoming = announce
        app.pending.clear()
        if not announce and not getattr(app, "first", 0):
            app.greet(1.0)
        self.wide = bool(self.host.stereo())
        self.set_speakers(app)
        return app

    def set_speakers(self, app) -> None:
        """Stereo with headphones. The device's own speaker needs ticks."""
        if self.folder != "led-football":
            app.chosen["Speakers"] = "stereo" if self.wide else "mono"

    def show_manual(self, address: str = "") -> bool:
        """The second press of F1 opens How to play, not a web page."""
        app = self.app
        if self.folder == "led-football":
            if app.page == "game":
                app.speak(" ".join(self.main.HELP))
                return True
        elif app.page == "game":
            app.open_game_menu(silent=True)
        page = self.manual_page()
        if page and (self.folder == "led-football" or app.page != page):
            app.open_page(page)
        return True

    def manual_page(self) -> str:
        """How to play the type of game that is chosen."""
        app = self.app
        if self.folder == TABLE:
            return "How to use the table"
        if hasattr(app, "PLAYS"):        # each kind of game has its page
            lines = app.GAMES[app.game_type]
            line = app.line if app.game else app.chosen.get(
                sys.modules["gamemenu"].game_line(app.game_type, app.GAMES),
                lines[0])
            topic = app.PLAYS[line][0].TOPIC
            return topic if topic in app.TEXTS else next(iter(app.TEXTS))
        pages = [page for page in getattr(self.app, "TEXTS", ())
                 if page.startswith("How to play")]
        if len(pages) < 2:
            return "How to play"
        original = self.app.game_type == "original"
        return next(page for page in pages
                    if ("extended" in page) != original)

    # ---- speech ----------------------------------------------------------
    def speak(self, text: str, interrupt: bool = True) -> None:
        text = self.phrases(text)
        repeats = self.spoke[3] if text == self.spoke[0] else 0
        self.spoke = [text, time.monotonic(), 0.4 + len(text) * 0.05, repeats]
        self.again = 0.0
        self.host.say(text)

    def hush(self) -> None:
        self.spoke, self.again = ["", 0.0, 0.0, 0], 0.0
        self.host.hush()

    def cut_off(self, spoken_before: list) -> None:
        """The device stops speech at every key press.

        If a result in a game was cut off by a key that had nothing to say,
        say it once more when the keys are quiet.
        """
        text, when, length, repeats = self.spoke
        now = time.monotonic()
        if (self.spoke is spoken_before and text and repeats < 2
                and self.app.page == "game" and now - when < length):
            self.again = now + 0.6

    # ---- keys. The app calls these from other threads ----------------------
    def key(self, code: int, action: int, shift=False, ctrl=False) -> None:
        self.events.put((code, action, (3 if shift else 0) | (
            192 if ctrl else 0)))

    def leave(self) -> None:
        self.events.put("leave")

    def pause(self) -> None:
        self.events.put("pause")

    def speakers(self) -> None:
        """Headphones came or went."""
        self.events.put("speakers")

    def resume(self) -> None:
        self.events.put("resume")

    def close(self) -> None:
        self.events.put("close")

    def handle(self, event) -> None:
        app = self.app
        if self.guest:
            self.active = event != "pause" and (
                self.active or event == "resume")
            self.guest.handle(event)
            if event == "close":
                app.running = False
            return
        if event == "close":
            app.running = False
        elif event == "pause":
            self.active = False
            self.lose_focus()
            self.pg.mixer.stop()
        elif event == "resume":
            self.active = True
            self.wide = bool(self.host.stereo())
            self.set_speakers(app)
            app.say(app.message if app.page == "game"
                    else app.page_items()[app.choice])
        elif event == "speakers":
            self.wide = bool(self.host.stereo())
            self.set_speakers(app)
        elif event == "leave":
            self.press(self.pg.K_ESCAPE, 0, True)
        else:
            code, action, mods = event
            playing = self.playing()
            for press in self.presses.event(code, action, playing, mods):
                self.press(*press)

    def playing(self):
        """Which keys count now. False is a menu. See keys.py."""
        app = self.app
        if app.page != "game":
            return False
        original = getattr(app, "original", None)
        two = self.folder in self.keys.TWO_AT_ONCE and not getattr(
            getattr(app, "now", None), "alone", True)
        if not original:
            return self.keys.TWO_EXTENDED if two else self.keys.EXTENDED
        return (self.keys.TWO if two or getattr(original, "two", False)
                else self.keys.ORIGINAL)

    def state(self) -> str:
        """What goes on in the game, for the keys that change with it."""
        now = getattr(self.app, "now", None)
        if "advanced" in self.folder and not getattr(now, "mine", True):
            return "theirs"
        return getattr(getattr(now, "game", None) or self.app.game,
                       "state", "")

    def question(self, key: int) -> int:
        """The letter for F3 or F4, or 0 if there is nothing to ask.

        After a while, F4 begins again with the score.
        """
        found = self.keys.asks(self.folder, self.playing())
        if not found:
            return 0
        letters = found[key == self.keys.NEXT]
        now = getattr(self.app, "now", None)
        if now and hasattr(now, "questions"):    # not all of them always
            known = now.questions()
            letters = [each for each in letters if ord(each) in known] or [
                chr(each) for each in known if 0 < each < 128][:1]
        if not letters:
            return 0
        if key != self.keys.NEXT:
            return ord(letters[0])
        if self.since > 10:
            self.asked = -1
        self.since = 0.0
        self.asked = (self.asked + 1) % len(letters)
        return ord(letters[self.asked])

    def walk(self, key: int) -> None:
        """Merlin has eleven buttons: 0, three rows of three, and 10. The
        arrows go from one to the next."""
        pg, at = self.pg, self.button
        if key in (pg.K_LEFT, pg.K_RIGHT):
            step = 1 if key == pg.K_RIGHT else -1
            if 1 <= at <= 9 and (at - 1) // 3 == (at - 1 + step) // 3:
                at += step
        elif key == pg.K_UP:
            at = (at - 3 if 4 <= at <= 9 else 8 if at == 10 else 0)
        else:
            at = (at + 3 if 1 <= at <= 6 else 2 if at == 0 else 10)
        self.button = at
        self.app.say(str(at))

    def still_on(self, key: int) -> bool:
        """Is the game still doing what this held key started?

        Space also starts games, and a guard or a run may end by itself.
        """
        app, pg = self.app, self.pg
        game, playing = app.game, self.playing()
        if not playing or game is None:
            return False
        if self.folder == "led-lantern":
            hold = self.main.HOLD.get(key)
            return game.state == "live" and hold in game.held
        if "advanced" in self.folder and key != pg.K_SPACE:     # running
            return (key in app.now.held and game.moving
                    and game.state != "meter"        # an arrow aims now
                    and not getattr(game, "alone_shot", False))
        if self.folder == "led-boxing" and playing == self.keys.TWO:
            return game.boxers[key == pg.K_g].wants_block
        if key == pg.K_x:
            if playing == self.keys.ORIGINAL:
                return game.boxers[0].wants_block
            you = getattr(game, "you", None) or game.fighters[0]
            return you.phase == "guard"
        if self.folder == "led-baseball":
            return (game.run_held and not game.run_blocked
                    and game.state not in ("ready", "half", "over"))
        if self.folder == "led-sub-chase":
            return game.aim is not None
        if key == pg.K_SPACE:
            return game.state in ("power", "charge", "meter", "shooting")
        return key in app.held           # faster and slower

    def lose_focus(self) -> None:
        app = self.app
        self.presses.forget()
        app.pending.clear()
        if self.folder == "led-football":
            if app.game and app.game.state == self.main.LIVE:
                app.pause(True)
            return
        event = self.pg.Nothing()
        event.type = self.pg.WINDOWFOCUSLOST
        app.handle(event)

    def press(self, key: int, mods: int, down: bool) -> None:
        app, football = self.app, self.folder == "led-football"
        if key == self.keys.LEAVE:
            key = self.pg.K_ESCAPE
        if key < 0:
            if not down:
                return
            if key == self.keys.BUTTON:
                key = self.pg.K_t if self.button == 10 else ord(
                    str(self.button))
            else:
                key = self.question(key)
                if not key:
                    return
        self.pg.key.mods = mods
        before = self.spoke
        if not down:
            if not football:
                app.key_up(key)
        elif app.page != "game" and self.jump(key, mods):
            pass
        elif self.folder == "led-boxing" and \
                self.playing() == self.keys.TWO and key == self.pg.K_PERIOD \
                and app.game.state in ("ready", "over"):
            app.key(self.pg.K_RETURN)
        elif self.fires(key, mods):
            for each in (self.pg.K_SPACE, key):
                app.key(each)
            app.key_up(self.pg.K_SPACE)
        elif (self.folder == "led-merlin" and app.page == "game"
              and self.playing() == self.keys.ORIGINAL and key in (
                  self.pg.K_LEFT, self.pg.K_RIGHT, self.pg.K_UP,
                  self.pg.K_DOWN)):
            self.walk(key)
        elif football:
            if key == self.pg.K_s and app.page == "game" and app.game \
                    and app.game.state == self.main.OVER:
                key = self.pg.K_RETURN
            app.key(key, bool(mods & self.pg.KMOD_SHIFT))
        else:
            app.key(key)
        if down:
            self.set_speakers(app)       # the defaults may be back
            self.cut_off(before)

    def fires(self, key: int, mods: int) -> bool:
        """The original tank fires with Space and an arrow together. Here one
        dot does it, because Space with a dot is a chord."""
        return (self.folder == "led-tank-battle"
                and self.playing() in (self.keys.ORIGINAL, self.keys.TWO)
                and bool(mods & self.pg.KMOD_SHIFT)
                and key in (self.pg.K_UP, self.pg.K_DOWN, self.pg.K_LEFT,
                            self.pg.K_RIGHT)
                and self.app.game.state == "live")

    def jump(self, key: int, mods: int) -> bool:
        """In a menu, a letter goes to the next line that starts with it."""
        app = self.app
        if (app.deaf > 0 or app.welcoming or mods & self.pg.KMOD_CTRL
                or not ord("a") <= key <= ord("z")):
            return False
        items = app.page_items()
        for step in range(1, len(items) + 1):
            line = (app.choice + step) % len(items)
            if items[line].lower().startswith(chr(key)):
                app.choice = line
                app.say(items[line])
                return True
        return True

    # ---- the clock -------------------------------------------------------
    def step(self, seconds: float) -> None:
        if self.folder == TABLE and not collecting and self.app.playing:
            self.step_guest(seconds)
        self.since += seconds
        for press in self.presses.update(seconds):
            self.press(*press)
        self.app.update(seconds)
        if self.again and time.monotonic() >= self.again:
            self.again = 0.0
            self.spoke[3] += 1
            self.speak(self.spoke[0])

    def flush(self) -> None:
        """Start the sounds of this step."""
        (self.guest or self).pg.flush()

    # ---- games at the table ----------------------------------------------
    def enter(self) -> None:
        """Take the turn: from now on, imports and sounds are of this game."""
        for name in modules_of(self.code):
            del sys.modules[name]
        sys.modules.update(self.modules)
        sys.modules["orbit"].keys = self.keys
        sys.modules["webbrowser"].open = self.show_manual
        sys.path[:] = self.path
        self.host.bank(self.folder)

    def step_guest(self, seconds: float) -> None:
        """Give time to the game that the table started."""
        seat = self.app.playing
        if not self.guest:
            self.sitting -= seconds      # the table says its name first
            if self.sitting > 0:
                return
            self.sitting = SITTING
            self.pg.mixer.stop()
            try:
                self.sit_down(seat)
            except Exception as error:
                self.guest_failed(seat, error)
                return
        guest = self.guest
        try:
            guest.step(seconds)
        except Exception as error:
            self.guest_failed(seat, error)
            return
        if not guest.app.running or guest.app.aside:
            guest.pg.mixer.stop()
            guest.presses.forget()
            guest.modules = modules_of(self.code)    # some came later
            if not guest.app.running:
                seat.close()
            self.guest = None
            self.enter()

    def sit_down(self, seat) -> None:
        guest = seat.runner
        if guest is None:                # it starts
            guest = seat.runner = Runner(
                self.host, seat.folder, self.code, self.data, False, seat)
            self.host.bank(seat.folder)
        else:                            # it was set aside
            guest.enter()
            guest.app.come_back(seat.settings)
        guest.wide = bool(self.host.stereo())
        guest.set_speakers(guest.app)
        self.guest = guest

    def guest_failed(self, seat, error: Exception) -> None:
        """The table says it, and the player can go on there."""
        seat.runner, seat.result, seat.error = None, 1, error
        traceback.print_exception(error)
        self.guest = None
        self.enter()

    def run(self) -> None:
        before = time.perf_counter()
        while self.app.running:
            try:
                self.handle(self.events.get(
                    timeout=STEP if self.active else 5))
                while not self.events.empty():
                    self.handle(self.events.get())
            except queue.Empty:
                pass
            now = time.perf_counter()
            if self.active:
                self.step(min(now - before, 0.1))
                self.flush()
            before = now
        self.pg.mixer.stop()


def start(host, folder: str, code: str, data: str,
          announce: bool) -> Runner:
    return Runner(host, folder, code, data, announce)
