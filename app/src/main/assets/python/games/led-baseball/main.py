"""Accessible 1978-style LED baseball. Run with: uv run main.py"""
import json
import os
import random
import sys
import time
import webbrowser                        # noqa: F401 (tests replace it)
from pathlib import Path

import pygame

import dialog
import gamepad
import sounds
import speech
import together
from game import (BASES, FIELDERS, HALF, LIVE, OVER, PITCH, PITCHES,
                  READY, RUNNING, TEAMS, TROT, WALK, WINDUP, Game, Rules)
from opponent import Opponent
from picture import HEIGHT, KEYS, WIDTH, Picture

NAME = "LED Baseball"
VERSION = "1.4.0"                # keep the same as pyproject.toml
# PyInstaller unpacks our files to the folder named by sys._MEIPASS.
ASSETS = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "assets"
SETTINGS = Path(os.environ.get("APPDATA", Path.home())) / NAME \
    / "settings.json"

# ---- the menus -----------------------------------------------------------
ON_OFF = ("on", "off")
VOLUMES = ("100", "80", "60", "40", "20", "off")
PRO = ("PRO 1", "PRO 2")
# Every choice the player can make: its values, then the one it starts on.
OPTIONS = {
    # enhanced games
    "Innings": (("1", "3", "5", "7", "9"), "9"),
    "Tied games": (("extra innings", "end in a tie"), "extra innings"),
    "Kinds of pitches": (("original", "extra"), "original"),
    "Speed of pitches": (("half", "three quarters", "regular",
                          "one and a half"), "regular"),
    "Swing timing": (("original", "wide"), "original"),
    "Level": (PRO, "PRO 1"),
    "Opponent": (("second player", "rookie", "veteran", "all star"),
                 "second player"),
    # practice
    "Practice pitch": (("any", "fast ball", "slow ball", "curve ball"),
                       "any"),
    "Practice speed": (("half", "three quarters", "regular"), "half"),
    "Practice level": (PRO, "PRO 1"),
    "Practice hit": (("single", "double", "triple"), "double"),
    # settings
    "Sounds for blind players": (ON_OFF, "on"),
    "Game sounds": (ON_OFF, "on"),
    "Announcements": (("full", "short", "off"), "full"),
    "Opening announcement": (ON_OFF, "on"),
    "Speakers": (("stereo", "mono"), "stereo"),
    "Pitch of the ball sounds": (("low", "regular", "high"), "regular"),
    "Sound delay": (("none", "20", "40", "60", "80", "100", "150", "200"),
                    "none"),
    "Master volume": (VOLUMES, "100"),
    "Original sounds volume": (VOLUMES, "100"),
    "Ball volume": (VOLUMES, "100"),
    "Runner volume": (VOLUMES, "80"),
    "Fielder volume": (VOLUMES, "60"),
    "Menu volume": (VOLUMES, "60"),
    "Announcer volume": (VOLUMES, "100"),
    "Light brightness": (("dim", "regular", "bright"), "regular"),
    "High contrast": (ON_OFF, "off"),
    "Full screen": (ON_OFF, "off"),
    **together.options()}                # for game controllers
SPEEDS = {"half": 0.5, "three quarters": 0.75, "regular": 1.0,
          "one and a half": 1.5}
RANGES = {"low": 0.6, "regular": 1.0, "high": 1.5}
HITS = ("single", "double", "triple")
RESTORE = "Restore the default settings"
REPLAY = "Play the opening announcement"
SWITCH = "Switch PRO level"
# Each menu page and its lines. A line that is an option or a page opens it.
PAGES = {
    "Main menu": ["Classic PRO 1", "Classic PRO 2", "Enhanced game",
                  "Practice", "Settings", "Help"],
    "Enhanced game": ["Start the enhanced game", "Innings", "Tied games",
                      "Kinds of pitches", "Speed of pitches", "Swing timing",
                      "Level", "Opponent"],
    "Practice": ["Batting practice", "Practice pitch", "Practice speed",
                 "Practice level", "Base running practice", "Practice hit",
                 "Learn the sounds", "Sound quiz", "Practice guide"],
    "Settings": ["Sounds for blind players", "Game sounds", "Announcements",
                 "Speakers", "Volumes", "Pitch of the ball sounds",
                 "Sound delay", *together.options(), "Display",
                 "Opening announcement", REPLAY, RESTORE],
    "Volumes": ["Master volume", "Original sounds volume", "Ball volume",
                "Runner volume", "Fielder volume", "Menu volume",
                "Announcer volume"],
    "Display": ["Light brightness", "High contrast", "Full screen"],
    "Help": ["Learn the sounds", "How to play", "Full help page", "About"],
    "Game menu": ["Go on with the game", SWITCH, "Start this game again",
                  "Settings", "Help", "Leave the game"]}
READING = ("How to play", "Practice guide", "About")   # pages of text
HOW = {"Learn the sounds": " Press Enter to hear each one.",
       "Sound quiz": " Listen, then choose what you heard. Space plays it "
                     "again.",
       "How to play": " Press Down Arrow for the next part.",
       "Practice guide": " Press Down Arrow for the next part."}

# ---- the keys ------------------------------------------------------------
# Keys that screen reader users press for the screen reader, not the game.
CONTROL_KEYS = (pygame.K_LCTRL, pygame.K_RCTRL)
# While the announcer talks these only skip it: nobody has heard the menu.
CHOOSE_KEYS = (pygame.K_RETURN, pygame.K_SPACE, pygame.K_RIGHT,
               pygame.K_ESCAPE)
READER_KEYS = CONTROL_KEYS + (
    pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_LALT, pygame.K_RALT,
    pygame.K_LGUI, pygame.K_RGUI, pygame.K_CAPSLOCK, pygame.K_NUMLOCKCLEAR,
    pygame.K_INSERT, pygame.K_KP0)
# Many laptops need Fn for the F keys, so H does the same as F1.
SAME_KEYS = {pygame.K_h: pygame.K_F1, pygame.K_KP_ENTER: pygame.K_RETURN}
RUN_KEYS = (pygame.K_r, pygame.K_RIGHT)
PITCH_KEYS = pygame.K_t, pygame.K_p
BUTTONS = {pygame.K_t: "pitch", pygame.K_p: "pitch",
           pygame.K_SPACE: "hit", pygame.K_r: "run",
           pygame.K_RIGHT: "run", pygame.K_s: "score",
           pygame.K_RETURN: "score"}

HELP = [
    "You bat and run the bases. The computer pitches and plays the field. "
    "Visitor bats first, then Home. Two people can take turns, or one can "
    "play both teams.",
    "Press T to pitch, or throw. After about 2 seconds the ball comes. You "
    "hear a quick run of rising notes. The first five are the ball on its "
    "way. Then the notes jump up. The next three are the strike zone. A low "
    "thud is the catcher's glove.",
    "Press the Space bar to swing when the ball is in the strike zone. Too "
    "soon or too late is a strike. If you do not swing, the computer calls a "
    "ball or a strike.",
    "A curve ball has two notes at once in the middle of its way, and is on "
    "the right in stereo. Slow balls and curves slow down just before the "
    "strike zone. Fast balls do not.",
    "One, two or three beeps mean a hit good for about that many bases. A "
    "falling sound, called a plop, means the ball was caught and you are "
    "out.",
    "After a hit, hold R, or Right Arrow, to run. Let go to stop. Each step "
    "is a short note, and a double note means a base. The notes go up from "
    "home to first, second, third and home again.",
    "While the ball is loose you hear a steady low beat. When it stops, the "
    "ball is in. Be standing on a base by then. Your runner can be fast, "
    "medium or slow, so listen to the steps and decide how far to go.",
    "If you are caught before first base, the batter is out. If you are "
    "caught farther on, the runner in front is out. All the runners move "
    "together.",
    "After four balls or a home run nobody can put you out, but you must "
    "still hold R to run.",
    "Three outs end your turn. Press Enter to start the next half inning. "
    "Enter is the SCORE key of the handheld. A classic game has five innings "
    "and can end in a tie.",
    "To ask about the game at any time: S for the score and the inning, C for "
    "the count, B for the bases, G for everything, and K for batting numbers. "
    "Grave, the key above Tab, says the last message again.",
    "Escape stops the game and opens the game menu. F1 or H tells you what "
    "to do now. Press it again for the full help in your web browser.",
]
GUIDE = [
    "Start with Learn the sounds. Play the slow ball for PRO 1 until you can "
    "tell where the strike zone begins.",
    "Then open Batting practice. It starts at half speed and never ends. "
    "After each swing you hear whether you were early, late or on time, and "
    "by how much.",
    "Let some pitches go by. Count the notes: five on the way, three in the "
    "strike zone, then the glove. Aim for the second high note, which is "
    "home plate.",
    "A swing at the front of the zone sends the ball left, and at the back "
    "it goes to deep first base. Over the plate is best. A fast ball met "
    "there can be a triple or a home run.",
    "When half speed is easy, choose three quarters, then regular. Use "
    "Practice pitch to work on one kind of pitch.",
    "In Base running practice every pitch is a hit. Press T, then hold R. "
    "Listen to how fast the steps come, and stop on a base before the low "
    "beat ends.",
    "The Sound quiz plays a sound and gives you four answers.",
    "If your swings always seem late, your headphones or speakers may add a "
    "delay. Wireless ones often do. Set it under Sound delay in Settings.",
]
ABOUT = [
    f"{NAME}, version {VERSION}. An accessible version of the handheld "
    "baseball game that Mattel Electronics made in 1978. This is a fan-made "
    "game and is not connected with Mattel. The source code is at "
    "github.com/krperry/led-baseball."]
TEXTS = {"How to play": HELP, "Practice guide": GUIDE, "About": ABOUT}


def plural(count, word):
    return f"{count} {word}{'' if count == 1 else 's'}"


def base_name(place):
    return "home" if BASES[place] == "home" else f"{BASES[place]} base"


def fill_menus():
    """Alone, the game has lines for updates and reports. In the pack, the
    pack has them."""
    alone = together.alone()
    lines = together.CHECK, together.REPORT, together.FOLDER, together.LOOK
    for page in ("Main menu", "Help", "Settings"):
        PAGES[page] = [line for line in PAGES[page] if line not in lines]
    OPTIONS.pop(together.LOOK, None)
    if alone:
        PAGES["Main menu"] += [together.CHECK]
        PAGES["Help"] += [together.REPORT, together.FOLDER]
        OPTIONS.update(together.look_option())
        PAGES["Settings"].insert(-1, together.LOOK)


def load_saved():
    try:
        saved = json.loads(SETTINGS.read_text())
    except (OSError, ValueError):
        saved = {}
    return saved if isinstance(saved, dict) else {}


def load_options():
    """The saved choices. Anything missing or senseless gets its default."""
    saved = load_saved()
    follow, _ = together.open_choices(saved)
    found = {name: saved[name] if saved.get(name) in values else default
             for name, (values, default) in OPTIONS.items()}
    return {**found, **{name: value for name, value in follow.items()
                        if name in found}}


def save_options(chosen):
    together.save_file(SETTINGS, chosen)


class App:
    def __init__(self, speak=None, reader=lambda: True, hush=lambda: None,
                 rng=None):
        self.sound_ok = together.open_sound(sounds.RATE, -16, 2, 256)
        pygame.display.init()            # not pygame.init(), which would
        pygame.font.init()               # look for game controllers
        fill_menus()
        self.extras = together.Extras(
            self, NAME, VERSION, "led-baseball") if together.alone() else None
        self.chosen = load_options()
        self.own = together.open_choices(load_saved())[1]
        self.rng = rng or random.Random()
        self.open_window()
        self.screen = pygame.Surface((WIDTH, HEIGHT))
        pygame.display.set_caption(NAME)
        pygame.key.set_repeat()          # a held key counts as one press
        self.picture = Picture()
        self.drawn = None                # what the window shows now
        self.pressed = {}                # keys to light up, and how long
        self.speaker, self.reader_running, self.hush = (
            (speak, reader, hush) if speak else speech.make_speaker())
        self.waves = {}
        pygame.mixer.set_num_channels(8)
        pygame.mixer.set_reserved(8)
        names = ("original", "ball", "runner", "leader", "fielder", "menu",
                 "announcer")
        self.channels = {name: pygame.mixer.Channel(i)
                         for i, name in enumerate(names)}

        self.game = None
        self.opponent = None
        self.practice = ""               # "", "batting" or "running"
        self.page = "Main menu"          # a menu page, or "game"
        self.choice = 0
        self.back = []                   # the pages behind this one
        self.quiz = None                 # (right answer, four choices)
        self.show_score = 0.0            # seconds left to show the score
        self.message = ""
        self.tip = ""                    # the "what to do now" box
        self.held_text = ""              # joined to the next message
        self.deaf = 0.6                  # see key()
        self.pending = []                # [seconds left, text]
        self.running = True
        # The announcer waits a moment, so the screen reader can say the
        # window title first. The menu speaks when the announcer is done.
        self.welcome = pygame.mixer.Sound(str(ASSETS / "welcome.wav"))
        self.welcome_wait = 1.5
        self.welcoming = self.is_on("Opening announcement") \
            and self.sound_ok
        if not self.welcoming:
            self.greet(1.0)              # after the window title

    def open_window(self):
        if self.is_on("Full screen"):
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            return
        desktop = together.screen_size()
        height = min(HEIGHT, int(desktop[1] * 0.86))
        self.window = pygame.display.set_mode(
            (height * WIDTH // HEIGHT, height), pygame.RESIZABLE)

    # ---- the opening announcement ----------------------------------------
    def greet(self, wait):
        trouble = "" if self.sound_ok else together.NO_SOUND
        self.say_later(wait, f"{NAME}. {trouble}Use Up and Down Arrow, "
                       "then Enter. " + self.page_items()[0])

    def stop_welcome(self):
        self.welcoming = False
        self.channels["announcer"].stop()

    def update_welcome(self, seconds):
        if self.welcome_wait > 0:
            self.welcome_wait -= seconds
            if self.welcome_wait <= 0:
                self.welcome.set_volume(self.volume("announcer"))
                self.channels["announcer"].play(self.welcome)
        elif not self.channels["announcer"].get_busy():
            self.welcoming = False
            self.greet(0)

    # ---- choices ---------------------------------------------------------
    def is_on(self, name):
        return self.chosen[name] == "on"

    def extras_on(self, name):
        """The same, for together.py and gamepad.py."""
        value = self.chosen.get(name) or together.plain_values()[name]
        return value == "on"

    def keep_options(self):
        save_options(together.to_save(self.chosen, self.own, load_saved()))

    @property
    def indicators(self):
        return self.is_on("Sounds for blind players")

    def option_text(self, name):
        value = self.chosen[name]
        if name == "Sound delay" and value != "none":
            value += " milliseconds"
        return f"{name}: {value}"

    def set_option(self, name, value):
        self.chosen[name] = value
        if name in together.plain_values():
            self.own.add(name)           # it stops following the pack
        self.keep_options()
        if name == "Full screen":
            self.open_window()
        self.drawn = None

    # ---- speech ----------------------------------------------------------
    def say(self, text, always=False, reader=False):
        """Show a message, and speak it if this player wants speech.

        With the sounds for blind players off, a game is silent. Menus and
        help (reader=True) still go to a screen reader if one is running.
        """
        self.pending.clear()
        self.message = text
        self.speak(text, always, reader)

    def speak(self, text, always=False, reader=False):
        reader = reader or self.page != "game"
        if (self.indicators or always
                or (reader and self.reader_running())):
            self.speaker(text, interrupt=True)

    def say_later(self, seconds, text):
        self.pending.append([seconds, text])

    def be_quiet(self):
        """Nothing may talk over the next pitch."""
        self.pending.clear()
        if self.indicators:
            self.hush()

    # ---- sound -----------------------------------------------------------
    def volume(self, group):
        name = {"original": "Original sounds volume", "leader":
                "Runner volume"}.get(group, f"{group.capitalize()} volume")
        level = 1.0
        for each in ("Master volume", name):
            value = self.chosen[each]
            level *= 0 if value == "off" else int(value) / 100
        return level

    def sound(self, name, *details, pan=0.0):
        """A sound made by sounds.py, kept for the next time."""
        if self.chosen["Speakers"] == "mono":
            pan = 0.0
        key = (name, details, pan)
        if key not in self.waves:
            self.waves[key] = pygame.sndarray.make_sound(
                sounds.to_pcm(getattr(sounds, name)(*details), pan))
        return self.waves[key]

    def play(self, group, name, *details, pan=0.0, loops=0):
        """Play now, in place of whatever this group was playing.

        Nothing is ever queued, so a sound cannot come late. Game sounds and
        sounds for blind players each have a switch of their own.
        """
        if not self.is_on("Game sounds" if group == "original"
                          else "Sounds for blind players"):
            return
        sound = self.sound(name, *details, pan=pan)
        sound.set_volume(self.volume(group))
        self.channels[group].play(sound, loops)

    def stop_sounds(self):
        for channel in self.channels.values():
            channel.stop()

    @property
    def wide(self):
        return self.chosen["Speakers"] == "stereo"

    # ---- what happened, in sounds ----------------------------------------
    def handle_events(self):
        events, self.game.events = self.game.events, []
        kinds = [event[0] for event in events]
        for event in events:
            kind, details = event[0], event[1:]
            if kind == "pitch":
                self.play("ball", "wind_up")
            elif kind == "ball":
                spot, index, seconds = details
                self.play("ball", "ball", index, round(seconds, 4),
                          sounds.is_curving(spot),
                          RANGES[self.chosen["Pitch of the ball sounds"]],
                          pan=sounds.ball_pan(spot))
            elif kind == "swing":
                met = not any(e[0] == "call" for e in events)
                self.play("ball", "crack" if met else "swing")
            elif kind == "call":
                self.play("original", "squeak")
            elif kind in ("plop", "beep", "tune"):
                self.play("original", kind)
            elif kind == "in play":
                self.play("fielder", "loose_ball", details[0],
                          pan=sounds.FIELD_PANS[details[0]], loops=-1)
            elif kind == "fielded":
                self.play("fielder", "fielded")
            elif kind == "step":
                runners = details[0]
                self.play("runner", "runner", runners[-1],
                          pan=sounds.runner_pan(runners[-1]))
                if len(runners) > 1:
                    self.play("leader", "runner", runners[0], True,
                              pan=sounds.runner_pan(runners[0]))
            elif kind == "half over":
                self.play("original", "horn")
            elif kind == "game over":
                self.play("original", "final_horn")
        if kinds:
            self.tell(events)

    # ---- what happened, in words -----------------------------------------
    def tell(self, events):
        """Turn a play's result into one message, spoken after its sounds."""
        g, texts, wait = self.game, [], 0.15
        short = self.chosen["Announcements"] == "short"
        # A few messages say that the player must act, so they always come.
        needed = False
        swing = g.swing if any(e[0] == "swing" for e in events) else None
        for event in events:
            kind, details = event[0], event[1:]
            if kind == "call":
                texts.append(self.call_text(details[0], swing, short))
            elif kind == "walk":
                needed = True
                texts.append("Ball four. Hold R to walk."
                             if self.human_bats else "Ball four, a walk.")
            elif kind == "homer":
                needed, wait = True, 4.1
                texts.append("Home run! Hold R to run the bases."
                             if self.human_bats else "Home run!")
            elif kind == "out":
                how, outs = details
                wait = 0.85
                if how == "fly out":
                    how = f"Caught by {self.fielder_text(g.fielder)}"
                texts.append(f"{how.capitalize()}. {plural(outs, 'out')}.")
            elif kind in ("safe", "caught", "walked", "home run"):
                runs = details[-1]
                wait = (0.85 if kind == "caught" else 0.1) + 0.83 * runs
                if kind == "safe" and details[0] < 12:
                    texts.append(f"Safe at {base_name(details[0])}.")
                if not short:
                    texts.append(self.bases_text())
                if runs:
                    texts.append(f"{plural(runs, 'run')} in. "
                                 f"{self.score_text()}")
            elif kind == "half over":
                needed, wait = True, 0.65
                texts.append(f"{TEAMS[g.team]} is done in inning "
                             f"{g.inning}. {self.score_text()} "
                             f"Press Enter for {TEAMS[1 - g.team]} to bat.")
            elif kind == "half starts":
                needed, wait = True, 0.0
                texts.append(self.half_text())
            elif kind == "game over":
                needed, wait = True, 0.8
                away, home = g.scores
                winner = ("Tie game" if away == home else
                          f"{TEAMS[home > away]} wins")
                texts.append(f"Game over. {winner}. {self.score_text()} "
                             "Press Enter for the menu.")
        if swing and self.practice == "batting":
            texts.insert(0, self.swing_text(swing))
        if not texts:
            return
        if self.held_text:
            texts.insert(0, self.held_text)
            self.held_text = ""
        text = " ".join(texts)
        if any(e[0] == "out" and e[2] == 3 for e in events) \
                and not g.rules.endless:
            self.held_text = text        # said with the end of the half
            self.message = text
        elif needed or self.practice or self.chosen["Announcements"] != "off":
            self.pending.clear()
            self.say_later(wait, text)
        else:
            self.message = text          # still on the screen

    def call_text(self, kind, swing, short):
        g = self.game
        if kind == "ball":
            text = "Ball."
        elif kind == "called strike":
            text = "Called strike."
        elif swing and not self.practice and swing.early:
            text = "Strike, swung too soon."
        elif swing and not self.practice and swing.late:
            text = "Strike, swung too late."
        else:
            text = "Strike, swung and missed."
        if short:
            text = "Ball." if kind == "ball" else "Strike."
        if g.strikes < 3 and g.balls < 4:
            text += " " + self.count_text()
        return text

    @staticmethod
    def swing_text(swing):
        for how, seconds in (("early", swing.early), ("late", swing.late)):
            if seconds:
                return f"{round(seconds * 1000)} milliseconds {how}."
        where = {"front": "at the front of the strike zone",
                 "home": "right over the plate",
                 "back": "at the back of the strike zone"}[swing.spot]
        return f"On time, {where}."

    @staticmethod
    def fielder_text(fielder):
        return (fielder if fielder.startswith("deep")
                else f"the {fielder} fielder")

    def count_text(self):
        g = self.game
        return (f"{plural(g.balls, 'ball')}, "
                f"{plural(g.strikes, 'strike')}.")

    def bases_text(self):
        """Who is where. During a run it tells the place between bases."""
        g = self.game
        if g.state in RUNNING:
            places = []
            for place in g.runners:
                if place % 3 == 0:
                    places.append(f"at {base_name(place)}" if place
                                  else "at home plate")
                else:
                    places.append(f"between {self.near(place - place % 3)} "
                                  f"and {self.near(place - place % 3 + 3)}")
            return ("Runners " if len(places) > 1 else "Runner ") \
                + ", ".join(places) + "."
        bases = g.occupied
        if not bases:
            return "Bases empty."
        if len(bases) == 3:
            return "Bases loaded."
        return ("Runner on " if len(bases) == 1 else "Runners on ") \
            + " and ".join(bases) + "."

    @staticmethod
    def near(place):
        return "home" if place == 0 else BASES[place]

    def score_text(self):
        away, home = self.game.scores
        return f"Visitor {away}, Home {home}."

    def inning_text(self):
        g = self.game
        half = "Top" if g.team == 0 else "Bottom"
        return f"{half} of inning {g.inning}, {TEAMS[g.team]} at bat."

    def half_text(self):
        text = self.inning_text()
        if not self.human_bats:
            return f"{text} The computer bats. Listen."
        return f"{text} Press T to pitch."

    def everything_text(self):
        g = self.game
        parts = [self.inning_text(), f"{plural(g.outs, 'out')}.",
                 self.count_text(), self.bases_text(), self.score_text(),
                 f"PRO {g.pro}."]
        return " ".join(parts)

    def numbers_text(self):
        """Batting numbers for both teams, in this game only."""
        lines = []
        for team, s in zip(TEAMS, self.game.stats):
            average = f"{s.hits / s.at_bats:.3f}" if s.at_bats else "none"
            lines.append(
                f"{team}: {plural(s.hits, 'hit')} in "
                f"{plural(s.at_bats, 'time')} at bat, average {average}. "
                f"{plural(s.doubles, 'double')}, "
                f"{plural(s.triples, 'triple')}, "
                f"{plural(s.homers, 'home run')}, "
                f"{plural(s.walks, 'walk')}, "
                f"{plural(s.strikeouts, 'strikeout')}.")
        return " ".join(lines)

    # ---- help ------------------------------------------------------------
    def what_to_do(self):
        """One sentence or two about what the player can do right now."""
        g = self.game
        if self.page != "game":
            leave = {"Main menu": "Escape closes the game.",
                     "Game menu": "Escape goes on with the game."}.get(
                         self.page, "Left Arrow or Escape goes back.")
            if self.page in READING:
                return ("Press Up or Down Arrow to read the other parts. "
                        + leave)
            return ("Press Up or Down Arrow to choose, then Enter or Right "
                    "Arrow. Or click with the mouse. " + leave)
        if g.state == OVER:
            return "The game is over. Press Enter for the menu."
        if g.state == HALF:
            return (f"Three outs. Press Enter for {TEAMS[1 - g.team]} to "
                    "bat.")
        if not self.human_bats:
            return ("The computer is at bat. You can press S, C, B or G to "
                    "follow the game.")
        if g.state == READY:
            return ("Press T to pitch. Then press the Space bar when the ball "
                    "reaches the strike zone, on the high notes.")
        if g.state in (WALK, TROT):
            return ("Hold R, or Right Arrow, until your runners stop. "
                    "Nobody can put you out.")
        if g.state == LIVE:
            return ("Hold R, or Right Arrow, to run. Let go to stop on a "
                    "base before the low beat ends.")
        return ("Press the Space bar when the ball reaches the strike zone, "
                "on the high notes.")

    def prompt(self):
        """The same thing in a few words, always on the screen."""
        if self.page != "game":
            return ""
        state = self.game.state
        if state == OVER:
            return "Press Enter for the menu"
        if state == HALF:
            return "Enter: next half inning"
        if not self.human_bats:
            return "The computer is at bat"
        return {READY: "T: pitch", WINDUP: "Get ready to swing",
                PITCH: "Space: swing", LIVE: "Hold R: run",
                WALK: "Hold R: walk to first base",
                TROT: "Hold R: run the bases"}.get(state, "")

    def score_line(self):
        g = self.game
        if g is None or self.page != "game":
            count = len(self.page_items())
            if self.page in READING and count > 1:
                return f"{self.page}, part {self.choice + 1} of {count}"
            return NAME if self.page == "Main menu" else self.page
        return (f"Visitor {g.scores[0]}   Home {g.scores[1]}   Inning "
                f"{g.inning}   Outs {g.outs}   Balls {g.balls}   "
                f"Strikes {g.strikes}")

    def show_help(self):
        """First press: what to do now. Second press: the full help page."""
        if self.tip:
            self.tip = ""
            self.open_help_page()
            return
        # Read what to do before stopping a play that is going on.
        text = self.what_to_do() + " Press F1 again for the full help."
        if self.page == "game" and self.busy:
            self.open_game_menu(silent=True)
        self.pending.clear()
        self.tip = text
        self.speak(text, reader=True)

    def open_help_page(self):
        if not together.open_page((ASSETS / "help.html").as_uri()):
            self.say("Could not open the web browser. Choose Help in the "
                     "main menu.", reader=True)

    # ---- keys ------------------------------------------------------------
    @property
    def busy(self):
        """Is a pitch or a play going on?"""
        return self.game is not None and self.game.state not in (
            READY, HALF, OVER)

    @property
    def human_bats(self):
        return self.opponent is None or self.game.team == 0

    def key(self, key):
        """Handle one key press.

        A key held down while the game opens, such as the Enter that started
        it, must not count: it would skip the announcer and start a game.
        """
        if self.deaf > 0:
            return
        key = SAME_KEYS.get(key, key)
        if key in READER_KEYS:
            # Control quiets the announcer, as it quiets a screen reader.
            if (key in CONTROL_KEYS and self.welcoming
                    and self.welcome_wait <= 0):
                self.stop_welcome()
                self.greet(0.5)
            return
        if self.welcoming:
            self.stop_welcome()
            self.greet(0.5)              # unless this key says something
            if key in CHOOSE_KEYS:       # the menu has not been heard yet
                return
        if key == pygame.K_F1:
            self.show_help()
            return
        self.tip = ""
        if key == pygame.K_BACKQUOTE:
            self.say(self.message)
        elif self.page == "game":
            self.game_key(key)
        else:
            self.menu_key(key)

    def key_up(self, key):
        """Letting go of RUN stops the runners."""
        if key in RUN_KEYS and self.game:
            self.pressed.pop("run", None)
            if self.human_bats:
                self.game.run(False)

    def game_key(self, key):
        g = self.game
        if key in BUTTONS:
            self.pressed[BUTTONS[key]] = (
                float("inf") if key in RUN_KEYS else 0.15)
        if key == pygame.K_ESCAPE:
            self.open_game_menu()
        elif key == pygame.K_RETURN:
            self.press_score()
        elif key == pygame.K_s:          # only tells; never starts anything
            self.show_score = 2.0
            self.say(f"{self.score_text()} {self.inning_text()}",
                     always=False)
        elif key == pygame.K_c:
            self.say(f"{self.count_text()} {plural(g.outs, 'out')}.")
        elif key == pygame.K_b:
            self.say(self.bases_text())
        elif key == pygame.K_i:
            self.say(self.inning_text())
        elif key == pygame.K_g:
            self.say(self.everything_text())
        elif key == pygame.K_k:
            self.say(self.numbers_text())
        elif key in (*PITCH_KEYS, pygame.K_SPACE, *RUN_KEYS):
            if not self.human_bats or g.state in (HALF, OVER):
                self.play("menu", "not_now")
            elif key in PITCH_KEYS:
                if g.state == READY:
                    self.be_quiet()
                    g.pitch()
            elif key == pygame.K_SPACE:
                delay = self.chosen["Sound delay"]
                g.hit(0 if delay == "none" else int(delay) / 1000)
            else:
                g.run(True)
            self.handle_events()

    def press_score(self):
        """The handheld's SCORE key: the score, or the next half inning."""
        g = self.game
        if g.state == OVER:
            self.leave_game()
        elif g.state == HALF:
            g.score()
            self.handle_events()
        elif not self.busy:
            self.show_score = 2.0
            self.say(self.score_text())

    # ---- menus -----------------------------------------------------------
    def open_page(self, page, line=None):
        """Go to a menu page, starting on the given line or the first."""
        self.back.append((self.page, self.choice))
        self.show_page(page, line)

    def show_page(self, page, line=None, note=""):
        self.page = page
        if page == "Sound quiz":
            self.new_question()
        items = self.page_items()
        self.choice = items.index(line) if line in items else 0
        self.say(f"{note}{page}.{HOW.get(page, '')} {items[self.choice]}",
                 always=bool(note))
        if page == "Sound quiz":
            self.play_question()

    def go_back(self, note=""):
        """To the page before this one. From the game menu, to the game."""
        if self.page == "Game menu":
            self.go_on()
            return
        self.channels["menu"].stop()
        page, choice = self.back.pop()
        self.show_page(page, note=note)
        self.choice = choice
        self.say(f"{note}{page}. {self.page_items()[choice]}",
                 always=bool(note))

    def open_game_menu(self, silent=False):
        """Stop the game where it is."""
        self.stop_sounds()
        self.game.run(False)
        self.pressed.clear()
        self.page, self.choice, self.back = "Game menu", 0, []
        self.message = "The game is stopped."
        if not silent:
            self.say(f"Game menu. {self.page_items()[0]}")

    def go_on(self):
        """Back into the game, with the sound of a loose ball if needed."""
        self.page = "game"
        g = self.game
        if g.state == LIVE:
            self.play("fielder", "loose_ball", g.fielder,
                      pan=sounds.FIELD_PANS[g.fielder], loops=-1)
            self.message = "Go on."
        elif self.busy:
            self.message = "Go on."
        else:
            self.say("Go on. " + self.everything_text())

    def leave_game(self):
        self.stop_sounds()
        self.game = self.opponent = None
        self.practice, self.held_text, self.back = "", "", []
        self.show_page("Main menu")

    def page_items(self):
        if self.page in TEXTS:
            return TEXTS[self.page]
        if self.page == "Learn the sounds":
            return [text for text, *_ in self.learn_items()]
        if self.page == "Sound quiz":
            return [text for text, *_ in self.quiz[1]]
        if self.page in OPTIONS:
            now = self.chosen[self.page]
            return [value[0].upper() + value[1:] + ", selected"
                    * (value == now) for value in OPTIONS[self.page][0]]
        items = []
        for line in PAGES.get(self.page, []):
            if line in OPTIONS:
                line = self.option_text(line)
            elif line == SWITCH:
                line = f"Switch to PRO {3 - self.game.pro}"
            elif self.extras:
                line = self.extras.words(line)
            items.append(line)
        return items

    def menu_key(self, key):
        items = self.page_items()
        if key == pygame.K_ESCAPE:
            if self.page == "Main menu":
                self.running = False
            else:
                self.go_back()
        elif key == pygame.K_LEFT:       # back, but never out of the game
            if self.page not in ("Main menu", "Game menu"):
                self.go_back()
        elif key in (pygame.K_UP, pygame.K_DOWN, pygame.K_HOME,
                     pygame.K_END):
            last = len(items) - 1
            self.choice = {
                pygame.K_UP: (self.choice - 1) % len(items),
                pygame.K_DOWN: (self.choice + 1) % len(items),
                pygame.K_HOME: 0, pygame.K_END: last}[key]
            if self.page not in ("Learn the sounds", "Sound quiz"):
                self.play("menu", "move")
            self.say(items[self.choice])
        elif key == pygame.K_SPACE and self.page == "Sound quiz":
            self.play_question()
        elif key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_RIGHT):
            self.choose()

    def choose(self):
        if self.page == "Learn the sounds":
            self.play_item(self.learn_items()[self.choice])
            return
        if self.page == "Sound quiz":
            self.answer()
            return
        if self.page in READING:
            return
        self.play("menu", "choose")
        if self.page in OPTIONS:
            self.set_option(self.page, OPTIONS[self.page][0][self.choice])
            self.go_back()
            return
        line = PAGES[self.page][self.choice]
        starts = {
            "Classic PRO 1": lambda: self.start(Rules(pro=1)),
            "Classic PRO 2": lambda: self.start(Rules(pro=2)),
            "Start the enhanced game": self.start_enhanced,
            "Batting practice": self.start_batting,
            "Base running practice": self.start_running,
            "Go on with the game": self.go_on,
            SWITCH: self.switch_level,
            "Start this game again": self.start_again,
            "Leave the game": self.leave_game,
            "Full help page": self.open_help_page,
            REPLAY: self.replay_welcome,
            RESTORE: self.restore,
            **(self.extras.actions() if self.extras else {})}
        if line in starts:
            starts[line]()
        elif line in OPTIONS and OPTIONS[line][0] == ON_OFF:
            self.set_option(line, "off" if self.is_on(line) else "on")
            self.say(self.option_text(line), always=True)
        elif line in OPTIONS:
            values = OPTIONS[line][0]
            self.open_page(line)
            self.choice = values.index(self.chosen[line])
            self.say(f"{line}. {self.page_items()[self.choice]}")
        else:
            self.open_page(line)

    def replay_welcome(self):
        self.welcome.set_volume(self.volume("announcer"))
        self.channels["announcer"].play(self.welcome)

    def restore(self):
        self.chosen = {name: default
                       for name, (_, default) in OPTIONS.items()}
        self.own.clear()
        self.chosen.update({name: value for name, value in
                            together.start_values().items()
                            if name in OPTIONS})
        self.keep_options()
        self.open_window()
        self.drawn = None
        self.say("All settings are back to their defaults.", always=True)

    def switch_level(self):
        """The original's switch worked between plays, not during one."""
        if self.busy:
            self.say("You can switch between plays only.")
            return
        self.game.set_pro(3 - self.game.pro)
        self.say(f"PRO {self.game.pro}. {self.page_items()[self.choice]}")

    # ---- the sound lessons -----------------------------------------------
    def learn_items(self):
        """Every sound: its name, its group, and how to make it."""
        high = RANGES[self.chosen["Pitch of the ball sounds"]]
        items = []
        for pro in (1, 2):
            for name in ("slow ball", "fast ball", "curve ball"):
                items.append((f"{name.capitalize()}, PRO {pro}", "ball",
                              "whole_pitch", (name, pro, high, self.wide), 0))
        for name in ("heater", "knuckleball"):
            items.append((f"{name.capitalize()}, enhanced games only",
                          "ball", "whole_pitch", (name, 1, high, self.wide),
                          0))
        for index, words in ((5, "Ball at the front of the strike zone"),
                             (6, "Ball over home plate"),
                             (7, "Ball at the back of the strike zone"),
                             (8, "Ball in the catcher's glove")):
            items.append((words, "ball", "ball", (index, 0.12, False, high),
                          0))
        items += [("You swing and miss", "ball", "swing", (), 0),
                  ("The bat hits the ball", "ball", "crack", (), 0),
                  ("Ball or strike", "original", "squeak", (), 0),
                  ("Out", "original", "plop", (), 0)]
        items += [(f"Hit, good for {plural(n, 'base')}", "original", "beeps",
                   (n,), 0) for n in (1, 2, 3)]
        items += [(f"Loose ball, {self.fielder_text(fielder)}", "fielder",
                   "loose_ball", (fielder,), sounds.FIELD_PANS[fielder])
                  for fielder in FIELDERS]
        items += [("The ball is fielded", "fielder", "fielded", (), 0)]
        items += [(f"Runner at {base_name(place)}", "runner", "runner",
                   (place,), sounds.runner_pan(place)) for place in BASES]
        items += [(f"A {words} runner, home to second base", "runner",
                   "trip", (6, seconds, self.wide), 0)
                  for words, seconds in (("fast", 0.284), ("medium", 0.342),
                                         ("slow", 0.514))]
        return items + [
            ("A run scores", "original", "tune", (), 0),
            ("End of a half inning", "original", "horn", (), 0),
            ("End of the game", "original", "final_horn", (), 0)]

    def play_item(self, item):
        """Play a lesson sound even if the indicators are off."""
        _, group, name, details, pan = item
        sound = self.sound(name, *details, pan=pan)
        sound.set_volume(self.volume(group))
        loops = 5 if name == "loose_ball" else 0
        self.channels["menu"].play(sound, loops)

    def new_question(self):
        choices = self.rng.sample(self.learn_items(), 4)
        self.quiz = (self.rng.choice(choices), choices)
        self.choice = 0

    def play_question(self):
        self.play_item(self.quiz[0])

    def answer(self):
        right, choices = self.quiz
        if choices[self.choice] == right:
            self.new_question()
            self.say(f"Right! Next sound. {self.page_items()[0]}")
        else:
            self.say("No, try again.")
        self.play_question()

    # ---- starting games --------------------------------------------------
    def start(self, rules, opponent=None, practice="", words=""):
        self.game = Game(rules, self.rng)
        self.opponent = (Opponent(opponent, self.rng) if opponent else None)
        self.practice, self.held_text = practice, ""
        self.restart = (rules, opponent, practice, words)
        self.page, self.back = "game", []
        self.show_score = 0.0
        self.pressed.clear()
        self.say(f"{words or f'Classic PRO {rules.pro}.'} "
                 f"{self.half_text()}")

    def start_again(self):
        self.stop_sounds()
        self.start(*self.restart)

    def start_enhanced(self):
        chosen = self.chosen
        opponent = chosen["Opponent"]
        rules = Rules(
            pro=PRO.index(chosen["Level"]) + 1,
            innings=int(chosen["Innings"]),
            extra_innings=chosen["Tied games"] == "extra innings",
            pitches=chosen["Kinds of pitches"],
            speed=SPEEDS[chosen["Speed of pitches"]],
            wide_swing=chosen["Swing timing"] == "wide")
        self.start(rules, None if opponent == "second player" else opponent,
                   words=f"Enhanced game, {plural(rules.innings, 'inning')}.")

    def start_batting(self):
        chosen = self.chosen
        kind = chosen["Practice pitch"]
        self.start(Rules(pro=PRO.index(chosen["Practice level"]) + 1,
                         speed=SPEEDS[chosen["Practice speed"]],
                         only_pitch=kind if kind in PITCHES else "",
                         endless=True), practice="batting",
                   words="Batting practice.")

    def start_running(self):
        hit = self.chosen["Practice hit"]
        self.start(Rules(only_hit=HITS.index(hit) + 1, endless=True),
                   practice="running",
                   words=f"Base running practice. Every pitch is a {hit}. "
                         "Hold R to run.")

    # ---- the mouse -------------------------------------------------------
    def click(self, position):
        """Let the mouse press the drawn keys and choose menu lines."""
        area = self.picture_area()
        if not area.collidepoint(position):
            return
        x = (position[0] - area.x) * WIDTH // area.w
        y = (position[1] - area.y) * HEIGHT // area.h
        if self.tip:
            self.tip = ""
            return
        if self.page != "game":
            row = self.picture.item_at(x, y, len(self.page_items()),
                                       self.choice)
            if row is not None and self.page not in READING:
                if self.welcoming:       # a click does choose
                    self.stop_welcome()
                self.choice = row
                self.key(pygame.K_RETURN)
            return
        for name, (rect, _, _) in KEYS.items():
            if rect.collidepoint(x, y):
                self.key({"score": pygame.K_RETURN, "pitch": pygame.K_t,
                          "hit": pygame.K_SPACE, "run": pygame.K_r}[name])

    # ---- time ------------------------------------------------------------
    def update(self, seconds):
        self.deaf = max(0.0, self.deaf - seconds)
        if self.welcoming:
            self.update_welcome(seconds)
        for item in list(self.pending):
            item[0] -= seconds
            if item[0] <= 0 and item in self.pending:
                self.say(item[1])
        self.show_score = max(0.0, self.show_score - seconds)
        for name in list(self.pressed):
            self.pressed[name] -= seconds
            if self.pressed[name] <= 0:
                del self.pressed[name]
        if self.page != "game":
            return
        if self.opponent and self.game.team == 1:
            self.opponent.update(self.game, seconds)
        self.game.update(seconds)
        self.handle_events()

    # ---- picture ---------------------------------------------------------
    def picture_area(self):
        """Where the handheld sits in the window, whatever its size."""
        w, h = self.window.get_size()
        scale = min(w / WIDTH, h / HEIGHT)
        area = pygame.Rect(0, 0, max(1, int(WIDTH * scale)),
                           max(1, int(HEIGHT * scale)))
        area.center = w // 2, h // 2
        return area

    def view(self):
        """Everything the picture depends on. It is drawn when this changes."""
        common = (self.window.get_size(), self.page, self.tip, self.message)
        if self.page != "game":
            return (*common, self.choice, tuple(self.page_items()))
        g = self.game
        return (*common, frozenset(g.lights()),
                g.display(self.show_score > 0), g.pro, tuple(self.pressed),
                self.prompt(), self.score_line())

    def draw(self):
        view = self.view()
        if view == self.drawn:
            return
        self.drawn = view
        contrast = self.is_on("High contrast")
        if self.page == "game":
            g = self.game
            self.picture.draw_game(
                self.screen, g.lights(), g.display(self.show_score > 0),
                g.pro, tuple(self.pressed), self.chosen["Light brightness"],
                contrast)
            hint = "S: score   G: game   F1 or H: help   Esc: game menu"
        else:
            self.picture.draw_list(self.screen, self.page_items(),
                                   self.choice, self.page in READING,
                                   contrast)
            hint = ("Up and Down: move   Enter or Right: choose   "
                    "F1 or H: help   "
                    + ("Esc: quit" if self.page == "Main menu"
                       else "Left or Esc: back"))
        if self.tip:
            self.picture.draw_tip(self.screen, self.tip)
        words = "" if self.page in READING else self.message
        self.picture.draw_caption(self.screen, self.score_line(), words,
                                  self.prompt(), hint, contrast)
        area = self.picture_area()
        self.window.fill((0, 0, 0))
        self.window.blit(
            pygame.transform.smoothscale(self.screen, area.size), area)
        pygame.display.flip()

    # ---- the main loop ---------------------------------------------------
    def handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            if not event.mod & pygame.KMOD_ALT:   # Alt+F4, Alt+Tab
                self.key(dialog.key_of(event))
        elif event.type == pygame.KEYUP:
            self.key_up(event.key)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                self.click(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP:
            self.key_up(pygame.K_r)
        elif event.type == pygame.WINDOWFOCUSLOST:
            if self.game:
                self.key_up(pygame.K_r)
                if self.page == "game" and self.busy:
                    self.open_game_menu()

    def run(self):
        """Run the clock much faster than the picture.

        On PRO 2 a light lasts 25 thousandths of a second, so a swing must
        not wait for the next picture.
        """
        before = time.perf_counter()
        next_picture = 0.0
        while self.running:
            now = time.perf_counter()
            self.update(min(now - before, 0.1))
            before = now
            for event in pygame.event.get():
                self.handle(event)
            if now >= next_picture:
                next_picture = now + 1 / 60
                self.draw()
            pygame.time.wait(1)
        pygame.quit()


def self_test(path):
    """Write a report proving that a packaged copy has all it needs.

    Makes no sound and speaks nothing. Run: LEDBaseball --self-test FILE
    """
    lines = [f"version {VERSION}"]

    def check(name, action):
        try:
            lines.append(f"ok {name}: {action()}")
        except Exception as error:
            lines.append(f"FAILED {name}: {error!r}")

    def check_app():
        app = App(speak=lambda text, interrupt=True: None)
        app.draw()
        app.start(Rules())
        app.draw()
        items = app.learn_items()
        for _, _, name, details, pan in items:
            app.sound(name, *details, pan=pan)
        return f"{len(items)} sounds"

    check("game", check_app)
    check("help page", (ASSETS / "help.html").stat)
    check("announcement", lambda: pygame.mixer.Sound(
        str(ASSETS / "welcome.wav")).get_length())
    check("sound device", lambda: pygame.mixer.get_init() or 1 / 0)
    check("game controllers", lambda: gamepad.READY or 1 / 0)
    try:
        import accessible_output2
        from accessible_output2 import outputs
        for name in ("nvda", "jaws", "sapi5"):
            check(name, getattr(outputs, name).output_class)
        check("speaking through", lambda: type(
            outputs.auto.Auto().get_first_available_output()).__name__)
        for dll in ("nvdaControllerClient64.dll",):
            check(dll, lambda: accessible_output2.load_library(dll))
    except Exception as error:
        lines.append(f"FAILED speech: {error!r}")
    with open(path, "w", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")
    pygame.quit()
    return any(line.startswith("FAILED") for line in lines)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        sys.exit(self_test(sys.argv[2]))
    together.run(App, NAME, VERSION, "led-baseball")
