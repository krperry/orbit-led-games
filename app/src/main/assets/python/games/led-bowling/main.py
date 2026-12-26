"""LED Bowling, for blind and sighted players. Run: uv run main.py"""
import pygame

import handheld
import shell
from game import (AIM, AIM_WIDTH, AIMS, FALL, OVER, POWER, READY,
                  RIGHT_POWER, ROLL, SHOW, STAND, STANDS, SWEEPS, Game,
                  Rules, pin_aim)
from gamemenu import (DRILLS, EXTENDED, HOW_EXTENDED, ORIGINAL,
                      THE_ORIGINAL, choices)
from original import OriginalFirst, lessons, newer, or_original
from picture import Lane
from pins import PINS, RACK
from shell import LEARN, ON_OFF, QUIZ, VOLUMES, Shell, plural

ARROWS_AIM = "you move it with the arrows"
DELAYS = ("none", "20", "40", "60", "80", "100", "150", "200")
# Pins to practice: the names in the menu, and which pins they are.
LEAVES = {
    "all common spares": (), "pin 10": (10,), "pin 7": (7,), "pin 5": (5,),
    "pins 6 and 10": (6, 10), "pins 4 and 7": (4, 7),
    "pins 3 and 10": (3, 10), "pins 2 and 7": (2, 7),
    "pins 3, 6 and 10": (3, 6, 10), "pins 2, 4 and 5": (2, 4, 5),
    "pins 2, 4, 5 and 8": (2, 4, 5, 8), "pins 1, 2 and 4": (1, 2, 4),
    "pins 7 and 10, very hard": (7, 10)}
COMMON = tuple(pins for name, pins in LEAVES.items()
               if pins and "hard" not in name)

HELP = [
    "Knock down ten pins with two balls. First choose where to stand, with "
    "Left and Right Arrow. There are 7 places. Then press the Space bar.",
    "Now the aim moves across the lane and back. You hear it as notes: low "
    "is left and high is right. The note with a bell in it points at pin 1. "
    "Press the Space bar to stop the aim.",
    "Then hold the Space bar for the power. Notes climb, and one has a bell "
    "in it. Let go on the bell. A ball with the wrong power goes less "
    "straight. Down Arrow takes you back to choose again before you throw.",
    "The ball rumbles down the lane, and its note tells where it is. If it "
    "falls into the gutter, it hits nothing. Each pin that falls clacks, low "
    "on the left and high on the right.",
    "The best place to hit is just beside pin 1, on either side: one aim to "
    "the left or right of the bell. Straight at pin 1 often leaves pins far "
    "apart.",
    "All ten pins with the first ball is a strike. The rest with the second "
    "is a spare. A strike counts 10 and the next two balls. A spare counts "
    "10 and the next ball. The tenth frame gives up to three balls. The most "
    "you can get is 300.",
    "Hooks can be turned on in a custom game. Press A or D up to three times "
    "early in the roll to bend the ball to the left or right.",
    "To ask: P for the pins that stand, with their notes. S for the score, F "
    "for every frame, G for everything, and K for numbers. Backspace says "
    "the last message again. Escape stops the game. F1 tells you what to do "
    "now.",
]
PIN_MAP = [
    "The pins stand in a triangle that points at you. Pin 1 is in front, in "
    "the middle. Its aim is 0, the one with the bell.",
    "The second row has pin 2 on the left and pin 3 on the right. Their aims "
    "are 2 left and 2 right.",
    "The third row has pins 4, 5 and 6. Pin 5 is in the middle, right behind "
    "pin 1. Pin 4 is at 3 left and pin 6 at 3 right.",
    "The back row has pins 7, 8, 9 and 10. Pin 7 is in the far left corner, "
    "at 5 left. Pin 8 is behind pin 2, and pin 9 behind pin 3. Pin 10 is in "
    "the far right corner, at 5 right.",
    "Press P in a game to hear each standing pin as a note. Then stop the "
    "aim on the same note.",
]
GUIDE = [
    "Start with Learn the sounds. Then read Where the pins are.",
    "In Full rack, you get ten new pins for every ball. Work on one thing at "
    "a time. First let go of the power on the bell every time. Then stop the "
    "aim one note after the bell.",
    "In Spares, choose the pins you want to practice, or all the common "
    "ones. Press P to hear them, and match the note.",
    "To slow the aim down, or to move it yourself, change The aim in "
    "Options. Practice uses it too.",
    "If you always seem late, your headphones may add a delay. Wireless ones "
    "often do. Set it under Sound delay in Settings.",
]


def side_text(aim):
    if not aim:
        return "the middle"
    return f"{abs(aim)} {'right' if aim > 0 else 'left'}"


class App(OriginalFirst, Shell):
    NAME = "LED Bowling"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    CHANNELS = {
        "aim": "Aim and power volume", "ball": "Ball volume",
        "pins 0": "Pin volume", "pins 1": "Pin volume",
        "pins 2": "Pin volume", "arcade": "Score volume"}
    ALWAYS = ("arcade",)       # what the original sounds like
    VOLUME_LINES = ("Aim and power volume", "Ball volume", "Pin volume",
                    "Score volume")
    HANDHELD = handheld.Handheld
    GAMES = {
        ORIGINAL: (THE_ORIGINAL,),
        EXTENDED: ("Bowl a game", "Simple game", "Two players",
                   "Custom game")}
    GAME_OPTIONS = {
        ORIGINAL: [*handheld.OPTIONS],
        EXTENDED: ["Players", "The aim", "Hooks",
                   "Bumpers instead of gutters", DRILLS]}
    AGAIN = ("Start this game again",)
    OPTIONS = {
        **choices(GAMES),
        **handheld.OPTIONS,
        "Players": (("1", "2", "3", "4"), "1"),
        "The aim": (("moves slowly", "moves", "moves fast", ARROWS_AIM),
                    "moves"),
        "Hooks": (ON_OFF, "on"),
        "Bumpers instead of gutters": (ON_OFF, "off"),
        "Pins to practice": (tuple(LEAVES), "all common spares"),
        "Sound delay": (DELAYS, "none"),
        "Aim and power volume": (VOLUMES, "80"),
        "Ball volume": (VOLUMES, "80"),
        "Pin volume": (VOLUMES, "100"),
        "Score volume": (VOLUMES, "80")}
    PAGES = {
        DRILLS: [
            "Full rack", "Spares", "Pins to practice", "Practice guide"],
        "Settings": ["Sound delay"],
        "Help": [
            LEARN, QUIZ, "How to play", HOW_EXTENDED,
            "Where the pins are", "Full help page", "About"],
        "Game menu": ["Go on with the game", "Start this game again",
                      "Settings", "Help", "Leave the game"]}
    TEXTS = {
        "How to play": handheld.HELP, HOW_EXTENDED: HELP,
        "Practice guide": GUIDE,
        "Where the pins are": PIN_MAP,
        "About": [f"{NAME}, version {VERSION}. It plays like Mattel "
                  "Electronics Bowling of 1980, made again from its "
                  "manual and a video, and has newer games too. It is "
                  "fan-made and is not connected with its makers. The "
                  "source code is at github.com/krperry/led-bowling."]}
    RECORDS = {**handheld.RECORDS,
               "standard": "Best game: {} points",
               "simple": "Best simple game: {} points"}
    HINT = ("Arrows: place   Space: go on, hold for power   Down: back   "
            "P: pins   S: score   F1: help")
    game: Game | None

    def __init__(self, **more):
        self.later: list[list] = []      # [seconds left, how to play]
        self.result = ""                 # joined to the next message
        self.record = ""
        self.pin_channel = 0
        self.restart = (Rules(), "", "")
        super().__init__(panel=Lane, **more)

    # ---- starting --------------------------------------------------------
    @property
    def sweep(self):
        return {"moves slowly": SWEEPS["slow"], "moves": SWEEPS["regular"],
                "moves fast": SWEEPS["fast"]}.get(self.chosen["The aim"],
                                                  0.0)

    def newer_actions(self):
        c = self.chosen
        leaves = LEAVES[c["Pins to practice"]]
        return {
            "Bowl a game": lambda: self.start(Rules(), "", "standard"),
            "Simple game": lambda: self.start(
                Rules(sweep=0.0, bumpers=True),
                "Simple game. You move the aim, and there are no gutters. ",
                "simple"),
            "Two players": lambda: self.start(Rules(2), "Two players. "),
            "Custom game": lambda: self.start(Rules(
                int(c["Players"]), self.sweep, c["Hooks"] == "on",
                c["Bumpers instead of gutters"] == "on"), "Custom game. "),
            "Full rack": lambda: self.start(
                Rules(sweep=self.sweep, leaves=(tuple(RACK),)),
                "Full rack practice. "),
            "Spares": lambda: self.start(
                Rules(sweep=self.sweep,
                      leaves=(leaves,) if leaves else COMMON),
                "Spare practice. "),
            "Start this game again": lambda: self.start(*self.restart)}

    @newer
    def start(self, rules, words="", record="", seed=None):
        self.restart = (rules, words, record)
        self.record, self.result, self.later = record, "", []
        self.game = Game(rules, self.rng.randrange(10 ** 9) if seed is None
                         else seed)
        self.begin(f"{words}{self.turn_text()} Choose your place with the "
                   "arrows, then press Space.")

    def try_newer(self):
        self.start(Rules(), seed=1)
        self.game.confirm()

    # ---- sounds across the lane ------------------------------------------
    def across(self, group, name, x, *details):
        """Left and right are pan in stereo, and always the note itself.

        So mono needs no ticks here, which would be too slow for the aim.
        """
        side = 0 if self.mono else x
        before = (x,) if name != "roll" else ()
        after = (x,) if name == "roll" else ()
        self.play(group, name, *before, *details, *after, side=side,
                  reach=4)

    # ---- keys ------------------------------------------------------------
    @or_original
    def game_key(self, key):
        g = self.game
        ask = {pygame.K_s: self.score_text, pygame.K_f: self.frames_text,
               pygame.K_g: self.everything_text,
               pygame.K_k: self.numbers_text}
        if key in ask:
            self.say(ask[key]())
        elif key == pygame.K_p:
            self.show_pins()
        elif g.state == OVER:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.leave_game()
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            way = 1 if key == pygame.K_RIGHT else -1
            if g.state == ROLL:
                g.bend(way)
            else:
                g.move(way)
        elif key in (pygame.K_a, pygame.K_d):
            g.bend(1 if key == pygame.K_d else -1)
        elif key == pygame.K_DOWN:
            g.back()
        elif key in (pygame.K_SPACE, pygame.K_RETURN):
            if g.state in (STAND, AIM):
                self.be_quiet()
                self.later = []
                g.confirm(self.delay)
            elif g.state == READY and key == pygame.K_SPACE:
                g.press()
        self.show_events()

    @or_original
    def game_key_up(self, key):
        if key == pygame.K_SPACE:
            self.game.release(self.delay)
        self.show_events()

    @or_original
    def let_go(self):
        """A ball that was being held stays in the hand."""
        self.later = []
        if self.game and self.game.state == POWER:
            self.game.state = READY

    # ---- time ------------------------------------------------------------
    @or_original
    def busy(self):
        g = self.game
        return g is not None and (
            g.state in (POWER, ROLL, FALL, SHOW)
            or (g.state == AIM and g.rules.sweep > 0))

    @or_original
    def advance(self, seconds):
        for item in list(self.later):
            item[0] -= seconds
            if item[0] <= 0:
                self.later.remove(item)
                self.across(*item[1])
        self.game.update(seconds)
        self.show_events()

    # ---- what happened ---------------------------------------------------
    @or_original
    def show_events(self):
        for kind, *details in self.game.take_events() if self.game else ():
            getattr(self, "on_" + kind.replace(" ", "_"))(*details)

    def on_stand(self, place):
        self.across("aim", "stand", place)
        self.message = f"You stand at {side_text(place)}."

    def on_edge(self):
        self.play("aim", "edge")

    def on_aim(self, aim):
        self.across("aim", "aim", round(aim * AIM_WIDTH, 1))

    def on_aimed(self, aim):
        self.across("aim", "aimed", round(aim * AIM_WIDTH, 1))
        self.message = f"Aim: {side_text(aim)}. Hold Space for the power."

    def on_meter(self, level):
        self.play("aim", "meter", level, level == RIGHT_POWER)

    def on_throw(self, power):
        off = power - RIGHT_POWER
        self.message = "Just the right power." if not off else (
            f"{plural(abs(off), 'light')} too "
            f"{'strong' if off > 0 else 'weak'}.")
        self.result = f"{self.message} " if self.game.practice else ""
        self.play("ball", "throw")

    def on_roll(self, beat, x):
        self.across("ball", "roll", round(x, 1), beat)

    def on_hook(self, hook, way):
        self.play("aim", "hook", way)

    def on_no_hook(self):
        self.play("aim", "edge")

    def on_gutter(self, side):
        if self.mono:
            self.play("ball", "gutter")
        else:
            self.play("ball", "gutter", side=side, reach=1)

    def on_pin(self, pin):
        # Three channels take turns, so pins that fall together all sound.
        self.pin_channel = (self.pin_channel + 1) % 3
        self.across(f"pins {self.pin_channel}", "pin", PINS[pin][0])

    def on_ball(self, down, strike, spare, gutter):
        self.play("arcade", "strike" if strike else "spare" if spare
                  else "next_ball" if down else "no_pins")
        self.tell_ball(down, "Strike!" if strike else "Spare!" if spare
                       else "", gutter)

    def on_tried(self, down, cleared, gutter):
        self.play("arcade", ("strike" if down == 10 else "spare")
                  if cleared else "next_ball" if down else "no_pins")
        self.tell_ball(down, "All of them!" if cleared else "", gutter)

    def tell_ball(self, down, good, gutter):
        if good:
            text = good
        elif gutter:
            text = "Gutter ball."
        else:
            text = f"{plural(down, 'pin')} down."
            left = sorted(self.game.standing)
            if self.game.practice and not self.brief:
                text += f" Left: {', '.join(map(str, left))}."
        self.result += text + " "

    def on_next(self):
        self.announce(0.1, self.result + self.turn_text(), needed=True)
        self.result = ""

    def on_game_over(self):
        self.play("arcade", "over")
        scores = [player.sheet.score for player in self.game.players]
        if len(scores) == 1:
            text = f"Your score is {scores[0]}."
        else:
            best = [i + 1 for i, s in enumerate(scores) if s == max(scores)]
            text = (f"Player {best[0]} wins!" if len(best) == 1 else
                    f"A tie between players {' and '.join(map(str, best))}.")
            text += " " + " ".join(f"Player {i + 1}: {score}."
                                   for i, score in enumerate(scores))
        extra = (self.keep_record(self.record, scores[0]) if self.record
                 else "")
        self.announce(1.0, f"{self.result}Game over. {text}{extra} Press "
                      "Enter for the menu.", needed=True)

    def show_pins(self):
        """Each standing pin as a note, front row first, then in words."""
        g, wait = self.game, 0.0
        text = self.pins_text()
        if self.busy() or not self.indicators:
            self.say(text)
            return
        self.later = []
        for pin in sorted(g.standing):
            x, back = PINS[pin]
            self.later.append([wait, ("aim", "pin_there", x,
                                      round(back / 1.75))])
            wait += 0.24
        self.pending.clear()
        self.say_later(wait + 0.1, text)

    # ---- words -----------------------------------------------------------
    def pins_text(self):
        left = sorted(self.game.standing)
        if len(left) == 10:
            return "All ten pins stand."
        if not left:
            return "No pins stand."
        if len(left) > 3:
            return f"{len(left)} pins stand: {', '.join(map(str, left))}."
        return " ".join(f"Pin {pin}, at {side_text(pin_aim(pin))}."
                        for pin in left)

    def turn_text(self):
        g = self.game
        if g.practice:
            return self.pins_text()
        who = f"Player {g.turn + 1}. " if len(g.players) > 1 else ""
        if len(g.standing) == 10 and g.first_ball:
            again = (" Another ball." if g.frame == g.rules.frames
                     and len(g.player.sheet.frames) == g.rules.frames
                     and g.player.sheet.frames[-1] else "")
            return f"{who}Frame {g.frame}.{again}"
        return who + "Second ball. " + self.pins_text() if len(
            g.player.sheet.frames[-1]) == 1 else \
            who + "Last ball. " + self.pins_text()

    def score_text(self):
        g = self.game
        if g.practice:
            return f"Cleared {g.cleared} of {plural(g.tried, 'time')}."
        if len(g.players) == 1:
            return f"{g.player.sheet.score} points, frame {g.frame}."
        return " ".join(f"Player {i + 1}: {p.sheet.score}."
                        for i, p in enumerate(g.players)) \
            + f" Frame {g.frame}."

    def frames_text(self):
        """The score sheet of the player whose turn it is, in words."""
        g = self.game
        if g.practice:
            return "There is no score sheet in practice."
        sheet, texts = g.player.sheet, []
        words = {"X": "strike", "/": "spare", "-": "0"}
        for number, total in enumerate(sheet.totals()):
            marks = ", ".join(words.get(m, m) for m in sheet.marks(number))
            if marks:
                texts.append(f"Frame {number + 1}: {marks}"
                             + (f", total {total}." if total is not None
                                else "."))
        who = (f"Player {g.turn + 1}. " if len(g.players) > 1 else "")
        return who + (" ".join(texts) or "No balls yet.")

    def numbers_text(self):
        g = self.game
        return " ".join(
            (f"Player {i + 1}: " if len(g.players) > 1 else "")
            + f"{plural(p.count.balls, 'ball')}, "
            f"{plural(p.count.strikes, 'strike')}, "
            f"{plural(p.count.spares, 'spare')}, "
            f"{plural(p.count.gutters, 'gutter ball')}."
            for i, p in enumerate(g.players))

    def everything_text(self):
        g = self.game
        texts = [self.score_text(), self.pins_text(),
                 f"You stand at {side_text(g.player.stand)}."]
        if g.state in (READY, POWER):
            texts.append(f"Aim: {side_text(g.aim)}.")
        if g.state != OVER:
            texts.append(self.what_to_do())
        return " ".join(texts)

    @or_original
    def go_on_text(self):
        return ("Press Enter for the menu." if self.game.state == OVER
                else f"{self.turn_text()} {self.what_to_do()}")

    @or_original
    def score_line(self):
        g = self.game
        who = f"Player {g.turn + 1}   " if len(g.players) > 1 else ""
        return who + self.score_text()

    @or_original
    def prompt(self):
        g = self.game
        return {
            STAND: "Left and Right: your place   Space: aim",
            AIM: ("Space: stop the aim" if g.rules.sweep else
                  "Left and Right: aim   Space: go on"),
            READY: "Hold Space for the power",
            POWER: "Let go on the marked light",
            ROLL: "A or D: hook" if g.rules.hook else "",
            OVER: "Enter: menu"}.get(g.state, "")

    @or_original
    def what_to_do(self):
        g = self.game
        hook = (" You can press A or D to bend the ball."
                if g.rules.hook else "")
        return {
            STAND: "Choose your place with Left and Right Arrow. Then press "
                   "Space.",
            AIM: ("Press Space to stop the aim. The bell is at pin 1."
                  if g.rules.sweep else "Move the aim with Left and Right "
                  "Arrow. Then press Space."),
            READY: "Hold Space, and let go on the note with a bell in it. "
                   "Down Arrow goes back.",
            POWER: "Let go of Space on the note with a bell in it.",
            OVER: "The game is over. Press Enter for the menu.",
        }.get(g.state, "The ball is rolling." + hook)

    # ---- the sound lessons -----------------------------------------------
    @lessons
    def learn_items(self):
        """Every sound: its name, channel, maker, details and side."""
        def pan(x):
            return (0 if self.mono else x, 4)
        items = [(f"Aim at {side_text(aim)}"
                  + (", at pin 1" if not aim else ""), "aim", "aim",
                  (round(aim * AIM_WIDTH, 1),), pan(aim * AIM_WIDTH))
                 for aim in range(-AIMS, AIMS + 1, 2)]
        items += [(f"You stand at {side_text(x)}", "aim", "stand", (x,),
                   pan(x)) for x in (-STANDS, 0, STANDS)]
        items += [
            ("The aim stands still", "aim", "aimed", (0.0,), 0),
            ("Not enough power", "aim", "meter", (4, False), 0),
            ("The right power", "aim", "meter", (RIGHT_POWER, True), 0),
            ("Too much power", "aim", "meter", (9, False), 0),
            ("You cannot go farther", "aim", "edge", (), 0),
            ("The ball lands on the lane", "ball", "throw", (), 0),
            ("The ball rolls on the left, near you", "ball", "roll",
             (1, -2.0), pan(-2.0)),
            ("The ball rolls on the right, near the pins", "ball", "roll",
             (11, 2.0), pan(2.0)),
            ("A hook to the left", "aim", "hook", (-1,), 0),
            ("A hook to the right", "aim", "hook", (1,), 0),
            ("Gutter ball", "ball", "gutter", (), 0)]
        items += [(f"Pin {pin} falls", "pins 0", "pin", (PINS[pin][0],),
                   pan(PINS[pin][0])) for pin in (7, 1, 10)]
        items += [(f"Pin {pin} stands, when you press P", "aim", "pin_there",
                   (PINS[pin][0], round(PINS[pin][1] / 1.75)),
                   pan(PINS[pin][0])) for pin in sorted(RACK)]
        return items + [
            ("All ten pins fall", "pins 0", "crash", (), 0),
            ("Strike", "arcade", "strike", (), 0),
            ("Spare", "arcade", "spare", (), 0),
            ("No pins fell", "arcade", "no_pins", (), 0),
            ("The pins are set", "arcade", "next_ball", (), 0),
            ("The game is over", "arcade", "over", (), 0)]

    # ---- picture ---------------------------------------------------------
    @or_original
    def board_view(self):
        g = self.game
        roll = g.roll and g.state == ROLL and (
            int(g.roll.done * 40), g.roll.hook, g.roll.gutter)
        return (g.state, g.turn, g.frame, g.player.stand, g.aim, g.power,
                g.standing, roll, g.tried,
                tuple(p.sheet.score for p in g.players),
                len(g.player.sheet.frames[-1]))

    @or_original
    def draw_board(self, surface):
        self.panel.draw(surface, self.game)


if __name__ == "__main__":
    shell.main(App)
