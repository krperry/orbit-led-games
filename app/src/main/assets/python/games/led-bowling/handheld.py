"""Keys, words and sounds of the original Bowling. See classic.py."""
import pygame

from classic import (EDGE, FALL, LAST, OVER, PINS, RACK, READY, ROLL, SHOW,
                     Original, Rules)
from original import Base
from shell import INDICATORS, plural

BOWLERS, SPEED = "Bowlers", "Ball speed"
OPTIONS = {SPEED: (tuple("1234567"), "1"), BOWLERS: (("1", "2"), "1")}
RECORDS = {"original": "The original: {} points"}
TILTS = {pygame.K_a: -1, pygame.K_d: 1}
SIDES = "Left and right of the pins"      # a line in Settings
HELP = [
    "This plays like Mattel's Bowling of 1980. You put the ball in its "
    "place, let it roll, and then tilt the game to make it curve.",
    "Left and Right Arrow are the two side buttons. They move the ball to "
    "one of 7 columns. Each has a note, low on the left and high on the "
    "right. The one in the middle has a bell in it. Press Space to let the "
    "ball roll.",
    "Hold A to tilt the game to the left, or D to the right. A short press "
    "moves the ball one column. If you hold the key too long, the ball "
    "falls into the gutter.",
    "Don't touch Left or Right Arrow while the ball rolls. That is a foul, "
    "and the ball is wasted.",
    "The best way to a strike is to curve into the pocket: the column just "
    "left or right of the middle, from the outside. For example, start 2 to "
    "the right and press A once.",
    "You hear a short beep for each pin that falls, and rising tones for a "
    "strike. P plays the pins that stand and tells them.",
    "The score is that of real bowling. A strike counts 10 and the next two "
    "balls, and a spare 10 and the next ball. As on the handheld, the points "
    "of a strike or spare come when those balls are rolled. The bonus balls "
    "after the tenth frame are called frames 11 and 12.",
    "To ask: S for the score, F for every frame, W for the ball, P for the "
    "pins, and G for everything.",
    "Options has the 7 speeds of the handheld, and one or two bowlers. Game "
    f"type has the newer games. {INDICATORS}, in Settings, turns the added "
    "sounds and speech off.",
]


def pins_words(app, standing, where) -> str:
    """The pins that stand. where(pin) tells the place of one pin. The
    player may turn that off and hear only the numbers."""
    pins = sorted(standing)
    if len(pins) == 10:
        return "All ten pins stand."
    if not pins:
        return "No pins stand."
    if len(pins) > 3 or not app.is_on(SIDES):
        verb = "stands" if len(pins) == 1 else "stand"
        return (f"{plural(len(pins), 'pin')} {verb}: "
                f"{', '.join(map(str, pins))}.")
    return " ".join(f"Pin {pin}, {where(pin)}." for pin in pins)


def column_text(column: int) -> str:
    if not column:
        return "the middle"
    return f"{abs(column)} to the {'right' if column > 0 else 'left'}"


class Handheld(Base):
    """The part of the app that plays the original game."""
    HINT = ("Arrows: place   Space: roll   A, D: tilt   P: pins   S: score   "
            "F1: help")
    BUSY = (ROLL, FALL, SHOW)

    def __init__(self, app, seed: int) -> None:
        super().__init__(app, Original(Rules(
            int(app.chosen[BOWLERS]), int(app.chosen[SPEED])), seed))
        self.result = ""

    @property
    def counts(self) -> bool:
        return self.game.rules.players == 1      # every speed is original

    # ---- keys ------------------------------------------------------------
    def questions(self) -> dict:
        return {pygame.K_s: self.score_text, pygame.K_f: self.frames_text,
                pygame.K_w: self.place_text,
                pygame.K_l: self.place_text, pygame.K_g: lambda: " ".join((
                    self.score_text(), self.place_text(),
                    self.app_pins()))}

    def press(self, key: int) -> None:
        g = self.game
        if key in (pygame.K_LEFT, pygame.K_RIGHT):
            g.move(1 if key == pygame.K_RIGHT else -1)
        elif key in TILTS:
            g.lean(TILTS[key])
        elif key == pygame.K_p:
            self.show_pins()
        elif key == pygame.K_SPACE and g.state == READY:
            self.app.be_quiet()
            self.app.later = []
            g.roll()

    def release(self, key: int) -> None:
        if TILTS.get(key) == self.game.tilt:
            self.game.lean(0)

    def let_go(self) -> None:
        self.game.lean(0)
        self.app.later = []

    # ---- time ------------------------------------------------------------
    def listen(self, seconds: float) -> None:
        for item in list(self.app.later):
            item[0] -= seconds
            if item[0] <= 0:
                self.app.later.remove(item)
                self.across(*item[1])

    def across(self, group: str, name: str, x: int, *details) -> None:
        self.app.play(group, name, x, *details,
                      side=0 if self.app.mono else x, reach=EDGE)

    def busy(self) -> bool:
        return super().busy() or bool(self.app.later)

    def show_pins(self) -> None:
        """Each standing pin as a note, front row first, then in words."""
        app, wait = self.app, 0.0
        if self.game.state != READY or not app.indicators:
            app.say(self.app_pins())
            return
        app.later = []
        for pin in sorted(self.game.standing):
            app.later.append([wait, ("aim", "pin_there", *PINS[pin])])
            wait += 0.24
        app.pending.clear()
        app.say_later(wait + 0.1, self.app_pins())

    # ---- what happened ---------------------------------------------------
    def on_placed(self, column):
        self.across("aim", "stand", column)
        self.app.message = f"The ball is at {column_text(column)}."

    def on_edge(self, column):
        self.app.play("aim", "edge")

    def on_rolls(self, seconds):
        self.app.message = ""
        self.app.play("arcade", "rising_tone", round(seconds, 2))

    def on_ball(self, column, row):
        self.across("ball", "ball_at", column, row)

    def on_foul(self):
        self.app.play("arcade", "foul_tone")
        self.app.message = "Foul!"

    def on_gutter(self, way):
        self.app.play("ball", "gutter", side=0 if self.app.mono else way,
                      reach=1)

    def on_pin(self, pin):
        self.app.play("arcade", "pin_beep")

    def on_counted(self, count, strike, spare):
        g = self.game
        if strike:
            self.app.play("arcade", "fanfare")
        self.result = ("Strike! " if strike else "Spare! " if spare else
                       "Foul! No pins. " if g.foul else
                       "Gutter ball. " if g.in_gutter else
                       f"{plural(count, 'pin')} down. ")
        self.app.message = self.result.strip()

    def on_next(self):
        self.app.announce(0.1, self.result + self.turn_text(), needed=True)
        self.result = ""

    def on_game_over(self):
        app, scores = self.app, [
            self.game.total(n) for n in range(len(self.game.sheets))]
        app.play("arcade", "over")
        if len(scores) == 1:
            text = f"Your score is {scores[0]}."
            text += self.keep("original", scores[0])
        else:
            text = f"Player 1: {scores[0]}. Player 2: {scores[1]}. "
            text += ("It is a tie." if scores[0] == scores[1] else
                     f"Player {1 + (scores[1] > scores[0])} wins!")
        app.announce(1.0, f"{self.result}{text} Press Enter for the menu.",
                     needed=True)

    # ---- words -----------------------------------------------------------
    def who(self) -> str:
        g = self.game
        return f"Player {g.turn + 1}. " if len(g.sheets) > 1 else ""

    def turn_text(self) -> str:
        g = self.game
        if len(g.standing) == 10:
            return f"{self.who()}Frame {g.frame}."
        return f"{self.who()}{self.app_pins()}"

    def ready_text(self) -> str:
        return (f"{self.turn_text()} The ball is at "
                f"{column_text(self.game.start)}. Press Space to roll.")

    def app_pins(self) -> str:
        return pins_words(self.app, self.game.standing,
                          lambda pin: column_text(PINS[pin][0]))

    def score_text(self) -> str:
        g = self.game
        if len(g.sheets) == 1:
            mark = "" if g.mark == "no mark" else f", after a {g.mark}"
            return f"{plural(g.total(0), 'point')}, frame {g.frame}{mark}."
        return (f"Player 1: {g.total(0)}. Player 2: {g.total(1)}. "
                f"Player {g.turn + 1}, frame {g.frame}.")

    def frames_text(self) -> str:
        sheet, texts = self.game.sheet, []
        words = {"X": "strike", "/": "spare", "-": "0"}
        for number, total in enumerate(sheet.totals()):
            marks = ", ".join(words.get(m, m) for m in sheet.marks(number))
            if marks:
                texts.append(f"Frame {number + 1}: {marks}" + (
                    f", total {total}." if total is not None else "."))
        return self.who() + (" ".join(texts) or "No balls yet.")

    def place_text(self) -> str:
        g = self.game
        return (f"The ball is at {column_text(g.column)}. The speed is "
                f"{g.rules.speed} of 7.")

    def score_line(self) -> str:
        return self.score_text()

    def prompt(self) -> str:
        return {READY: "Left and Right: place   Space: roll",
                ROLL: "A or D: tilt", OVER: "Enter: menu"}.get(
                    self.game.state, "")

    def what_to_do(self) -> str:
        g = self.game
        if g.state == OVER:
            return "The game is over. Press Enter for the menu."
        if g.state == READY:
            return ("Move the ball with Left and Right Arrow. Press Space to "
                    "roll it. Then press A or D to curve it. Right: 2 to the "
                    "right, then A once.")
        return "The ball rolls. Press A or D to curve it."

    # ---- lessons and picture ---------------------------------------------
    @staticmethod
    def learn_items() -> list[tuple]:
        items = [(f"The ball is at {column_text(x)}", "aim", "stand", (x,),
                  (x, EDGE)) for x in range(-EDGE, EDGE + 1)]
        items += [
            ("The ball rolls in the middle, near you", "ball", "ball_at",
             (0, 1), 0),
            ("The ball rolls on the left, near the pins", "ball", "ball_at",
             (-2, LAST - 1), (-2, EDGE)),
            ("The ball rolls on the right, near the pins", "ball", "ball_at",
             (2, LAST - 1), (2, EDGE)),
            ("The ball comes near the pins", "arcade", "rising_tone",
             (1.68,), 0),
            ("The last column", "aim", "edge", (), 0),
            ("Gutter ball", "ball", "gutter", (), 0),
            ("Foul", "arcade", "foul_tone", (), 0),
            ("A pin falls", "arcade", "pin_beep", (), 0),
            ("A strike", "arcade", "fanfare", (), 0)]
        items += [(f"Pin {pin} stands, when you press P", "aim", "pin_there",
                   PINS[pin], (PINS[pin][0], EDGE)) for pin in sorted(RACK)]
        return items + [("The game is over", "arcade", "over", (), 0)]

    def board_view(self) -> tuple:
        g = self.game
        return (g.state, g.turn, g.frame, g.column, g.row, g.standing,
                g.in_gutter, g.count, tuple(
                    g.total(n) for n in range(len(g.sheets))))

    def try_out(self) -> None:
        self.game.move(1)
        self.game.move(1)
        self.game.roll()
        self.game.lean(-1)
        self.game.lean(0)
