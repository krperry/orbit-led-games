"""Runs one of the games on the Orbit Speak.

The games are the PC games, unchanged. This finds a game, gives it the parts
in stubs/ in place of pygame, takes away the menu lines that are about a
picture, and runs its clock.
"""
import importlib
import os
import queue
import sys
import time
from pathlib import Path

collecting = False             # tools/update_games.py sets this
# Lines about a picture, or that the app decides for itself.
HIDDEN = ("Sounds for blind players", "Display", "Full help page",
          "Try the sound device again", "Opening announcement", "Speakers",
          "Full screen")
# Functions in the games' sounds.py that do not return a sound.
NOT_SOUNDS = ("note", "is_curving", "ball_pan", "runner_pan", "runner_note",
              "defender_pitch", "to_pcm", "zone")
STEP = 0.004                   # seconds to wait for a key


def import_game(folder: str, code: str):
    """The game's main module. The games all use the same module names.

    code is the folder with games/ and stubs/ in it.
    """
    stubs, games = str(Path(code) / "stubs"), Path(code) / "games"
    sys.path[:] = [stubs, str(games / folder), *(
        path for path in sys.path if not path.startswith(code))]
    for name, module in list(sys.modules.items()):
        where = getattr(module, "__file__", None) or ""
        if where.startswith(code) or name in (
                "orbit.keys",):
            del sys.modules[name]
    importlib.invalidate_caches()
    waves = importlib.import_module("waves")
    if not collecting:
        waves.open_sounds(games / folder / "sounds.json")
    waves.wanted = set() if collecting else None
    sounds = importlib.import_module("sounds")
    for name in list(vars(sounds)):
        if name in waves.made or (waves.wanted is not None and callable(
                getattr(sounds, name)) and name not in NOT_SOUNDS):
            setattr(sounds, name, getattr(waves, name))
    if hasattr(sounds, "to_pcm"):
        sounds.to_pcm = waves.to_pcm
    return importlib.import_module("main")


class Runner:
    def __init__(self, host, folder: str, code: str, data: str,
                 announce: bool):
        os.environ["APPDATA"] = data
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
        self.phrases = importlib.import_module("orbit.phrases").Phrases(
            folder)
        sys.modules["webbrowser"].open = self.show_manual
        self.app = self.make_app(announce)

    # ---- making the game fit ---------------------------------------------
    def make_app(self, announce: bool):
        main = self.main
        football = self.folder == "led-football"
        texts = [main.HELP, main.ABOUT] if football else list(
            getattr(main, "TEXTS", getattr(main.App, "TEXTS", {})).values())
        for parts in texts:
            parts[:] = [text for text in map(self.phrases, parts) if text]
        options = dict(speak=self.speak, reader=lambda: True)
        if not football:
            options["hush"] = self.hush
        app = main.App(**options)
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
        if not announce:
            app.greet(1.0)
        self.wide = bool(self.host.stereo())
        self.set_speakers(app)
        if hasattr(app, "on_judged"):
            self.judge_early_guards(app)
        return app

    @staticmethod
    def judge_early_guards(app) -> None:
        """In practice, a guard that was up before the windup has no time in
        Boxing, Fencing and Karate, and saying how early it was would stop
        the game. How long the guard has been up is the answer."""
        judged = app.on_judged

        def on_judged(how, early, *more):
            if early is None and how == "blocked":
                early = app.game.fighters[0].risen
            judged(how, early, *more)
        app.on_judged = on_judged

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
        if self.folder == "led-football" or app.page != page:
            app.open_page(page)
        return True

    def manual_page(self) -> str:
        """How to play the type of game that is chosen."""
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
        if not original:
            return self.keys.EXTENDED
        return (self.keys.TWO if getattr(original, "two", False)
                else self.keys.ORIGINAL)

    def still_on(self, key: int) -> bool:
        """Is the game still doing what this held key started?

        Space also starts games, and a guard or a run may end by itself.
        """
        app, pg = self.app, self.pg
        game, playing = app.game, self.playing()
        if not playing or game is None:
            return False
        if playing == self.keys.TWO:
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
            return game.state in ("power", "charge", "meter")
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
        self.pg.key.mods = mods
        before = self.spoke
        if not down:
            if not football:
                app.key_up(key)
        elif app.page != "game" and self.jump(key, mods):
            pass
        elif self.playing() == self.keys.TWO and key == self.pg.K_PERIOD \
                and app.game.state in ("ready", "over"):
            app.key(self.pg.K_RETURN)
        elif self.fires(key, mods):
            for each in (self.pg.K_SPACE, key):
                app.key(each)
            app.key_up(self.pg.K_SPACE)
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
                and self.playing() == self.keys.ORIGINAL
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
        for press in self.presses.update(seconds):
            self.press(*press)
        self.app.update(seconds)
        if self.again and time.monotonic() >= self.again:
            self.again = 0.0
            self.spoke[3] += 1
            self.speak(self.spoke[0])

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
                self.pg.flush()
            before = now
        self.pg.mixer.stop()


def start(host, folder: str, code: str, data: str,
          announce: bool) -> Runner:
    return Runner(host, folder, code, data, announce)
