"""Keys, words and sounds of the original Ski Slalom. See classic.py."""
import pygame

from classic import GEARS, LANES, LIVE, OVER, READY, ROWS, Original, Rules
from original import Base
from shell import INDICATORS, plural

GEAR_NAMES = ("the slalom class", "class 2", "class 3", "the gold class")
LAP, ONE, MANY, OTHERS = "run", "a flag", "flags", "Flags at a time"
FORWARD, BACK, TOP = "Down", "Up", "down"
RATINGS = ((30, "Gold medal skier!"), (45, "Silver medal skier."),
           (55, "Bronze medal skier."), (65, "Still learning."),
           (75, "Back to short skis."), (100, "Stay off the slopes!"))
FASTER, SLOWER = pygame.K_DOWN, pygame.K_UP
FIRST = "You start in the slalom class. Press Space first."
HIT, LOST = "You hit a flag!", "99 seconds are over."
HELP = [
    "This plays like Mattel's Ski Slalom of 1980. Ski four runs in 99 "
    "seconds or less, past the flags that come toward you.",
    "The course has 3 lanes and 7 rows. You start at the top and ski down by "
    "yourself. The flags start at the bottom and come up, one or two at a "
    "time.",
    "Press Space to start in the slalom class, the slowest. Down Arrow goes "
    "to a faster class, and Up Arrow to a slower one. There are 4, and the "
    "fastest is gold. The faster you ski, the faster the flags come.",
    "Left and Right Arrow change lanes. Each lane has its own note: low on "
    "the left, high on the right. You hear your new lane.",
    "Each flag that comes has the note of its lane, once for each row. It "
    "gets louder as it comes near. In your own lane it growls. Quick high "
    "beeps mean that it is right before you. Change lanes!",
    "If you hit a flag, it pushes you back toward the start, with a beep for "
    "each row. Change lanes quickly to get away from it.",
    "A soft falling note tells how far you have come. Three bells mean that "
    "a run is done. Then you start at the top again.",
    "To ask: S for the runs and the time, W for your lane, row and class, D "
    "for the flags, and G for everything.",
    "Under 30 seconds you win the gold medal, under 45 silver, and under 55 "
    "bronze. With 75 or more: stay off the slopes!",
    "Options changes the speed, the number of flags and the runs. Game "
    "type has the newer runs, with gates, trees and snow. "
    f"{INDICATORS}, in Settings, turns the added sounds and speech off.",
]
LAPS = f"{LAP.capitalize()}s"
OPTIONS = {OTHERS: (("2", "1"), "2"), LAPS: (("4", "2", "8"), "4")}
RECORDS = {"original": f"The original, 4 {LAP}s: {{:.0f}} seconds"}
LANE_WORDS = ("left", "middle", "right")


class Handheld(Base):
    """The part of the app that plays the original game."""
    HINT = ("Left, Right: lanes   Up, Down: speed   D: ahead   S: time   "
            "F1: help   Esc: menu")
    BUSY, LESS, PLAIN = (LIVE,), True, Rules()

    def __init__(self, app, seed: int) -> None:
        super().__init__(app, Original(Rules(
            int(app.chosen[LAPS]), int(app.chosen[OTHERS])), seed))
        self.alarm = 0.0
        self.motor = None                # the gear that is heard now

    # ---- keys ------------------------------------------------------------
    def questions(self) -> dict:
        return {pygame.K_s: self.score_text, pygame.K_w: self.place_text,
                pygame.K_l: self.place_text,
                pygame.K_d: self.others_text, pygame.K_g: lambda: " ".join((
                    self.score_text(), self.place_text(),
                    self.others_text()))}

    def press(self, key: int) -> None:
        g = self.game
        if key in (pygame.K_LEFT, pygame.K_RIGHT):
            g.steer(1 if key == pygame.K_RIGHT else -1)
        elif key in (FASTER, SLOWER):
            g.shift(1 if key == FASTER else -1)
        elif key in (pygame.K_SPACE, pygame.K_RETURN) and g.state == READY:
            self.app.be_quiet()
            g.begin()

    def let_go(self) -> None:
        self.motor = None

    # ---- time ------------------------------------------------------------
    def listen(self, seconds: float) -> None:
        g, app = self.game, self.app
        now = g.gear if g.state == LIVE else None
        if now != self.motor:
            self.motor = now
            if now is None:
                app.channels["motor"].stop()
            else:
                app.play("motor", "running", now, loops=-1)
        self.alarm -= seconds
        if g.state == LIVE and self.alarm <= 0 and any(
                lane == g.lane and away <= 2 for lane, away in g.ahead()):
            self.alarm = 0.18
            app.play("danger", "watch_out")

    def across(self, group: str, name: str, lane: int, *details) -> None:
        self.app.play(group, name, lane, *details,
                      side=0 if self.app.mono else lane - 1, reach=1)

    # ---- what happened ---------------------------------------------------
    def on_start(self):
        self.app.play("arcade", "beep_once")

    def on_first_gear(self):
        self.app.say(FIRST)

    def on_gear(self, gear):
        self.app.play("steer", "gear_step", gear)
        self.app.message = f"{GEAR_NAMES[gear - 1].capitalize()}."

    def on_no_gear(self, way):
        self.app.play("steer", "no_way")

    def on_edge(self, way):
        self.app.play("steer", "no_way")

    def on_lane(self, lane):
        self.across("steer", "your_lane", lane)

    def on_row(self, row):
        self.app.play("steer row", "your_row", row)

    def on_coming(self, lane, number):
        self.across(f"other {number}", "comes", lane, ROWS - 1, False)

    def on_other(self, number, lane, row):
        g = self.game
        away = row - g.row
        if g.pusher is None and away >= 0:
            self.across(f"other {number}", "comes", lane, away,
                        lane == g.lane)

    def on_crash(self, row):
        self.app.play("arcade", "beep_once")
        self.app.message = HIT

    def on_pushed(self, row):
        self.app.play("arcade", "beep_once")

    def on_lap(self, lap):
        self.app.play("steer", "lap_done")
        left = self.game.rules.laps - lap
        self.app.announce(0.3, f"{plural(left, LAP)} left.")

    def on_game_over(self, won):
        g = self.game
        self.app.channels["motor"].stop()
        self.motor = None
        self.app.play("arcade", "victory_siren" if won else "defeat")
        if won:
            text = f"{plural(g.seconds, 'second')}! "
            if g.rules.laps == 4:
                text += next(words for limit, words in RATINGS
                             if g.seconds < limit)
            text += self.keep("original", g.seconds)
        else:
            text = f"{LOST} {self.laps_text()}"
        self.app.announce(1.5, f"{text} Press Enter for the menu.",
                          needed=True)

    # ---- words -----------------------------------------------------------
    def ready_text(self) -> str:
        if self.game.state == LIVE:
            return f"{self.score_text()} {self.place_text()}"
        return (f"{plural(self.game.rules.laps, LAP)} in 99 seconds. You are "
                "in the middle lane. Press Space to start.")

    def laps_text(self) -> str:
        g = self.game
        return f"{g.lap} of {plural(g.rules.laps, LAP)} done."

    def score_text(self) -> str:
        return f"{self.laps_text()} {plural(self.game.seconds, 'second')}."

    def place_text(self) -> str:
        g = self.game
        return (f"The {LANE_WORDS[g.lane]} lane, row {g.row + 1} of {ROWS}, "
                f"{GEAR_NAMES[g.gear - 1]}.")

    def others_text(self) -> str:
        found = [f"{ONE} in the {LANE_WORDS[lane]} lane"
                 + (", yours," if lane == self.game.lane else "")
                 + f" {away} ahead" for lane, away in self.game.ahead()]
        text = "; ".join(found) or f"no {MANY} ahead"
        return text[0].upper() + text[1:] + "."

    def prompt(self) -> str:
        g = self.game
        return {READY: "Space: start", OVER: "Enter: menu"}.get(
            g.state, "Change lanes!" if g.pusher else "")

    def what_to_do(self) -> str:
        if self.game.state != LIVE:
            return self.go_on_text()
        return (f"You move by yourself. When {ONE} growls in your lane, "
                "change lanes with Left or Right Arrow. "
                f"{FORWARD} Arrow is faster.")

    # ---- lessons and picture ---------------------------------------------
    @staticmethod
    def learn_items() -> list[tuple]:
        items = [(f"You change to the {word} lane", "steer", "your_lane",
                  (n,), (n - 1, 1)) for n, word in enumerate(LANE_WORDS)]
        items += [(f"{ONE.capitalize()} in the {word} lane, {away} ahead",
                   "other 0", "comes", (n, away, False), (n - 1, 1))
                  for n, word in enumerate(LANE_WORDS) for away in (6, 1)]
        return items + [
            (f"{ONE.capitalize()} in your own lane, the middle one",
             "other 0", "comes", (1, 3, True), 0),
            (f"{ONE.capitalize()} is right before you", "danger",
             "watch_out", (), 0),
            ("You hit it, or it pushes you back", "arcade", "beep_once", (),
             0),
            ("You come to row 2", "steer row", "your_row", (1,), 0),
            (f"You come to row {ROWS}", "steer row", "your_row",
             (ROWS - 1,), 0),
            ("You go faster", "steer", "gear_step", (GEARS,), 0),
            ("You go slower", "steer", "gear_step", (1,), 0),
            ("No lane there, or no other speed", "steer", "no_way", (), 0),
            (f"A {LAP} is done", "steer", "lap_done", (), 0),
            ("You win", "arcade", "victory_siren", (), 0),
            ("The time is over", "arcade", "defeat", (), 0)]

    def board_view(self) -> tuple:
        g = self.game
        return (g.state, g.lane, g.row, g.gear, g.lap, g.seconds,
                g.pusher is None,
                tuple((one["lane"], one["row"]) for one in g.others))

    def try_out(self) -> None:
        self.game.begin()
