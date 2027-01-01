"""Keys, words and sounds of the original Space Alert. See classic.py."""
import pygame

from classic import (LANES, LIVE, MIDDLE, OVER, READY, ROWS, Original, Rules)
from original import Base
from shell import INDICATORS, ON_OFF, plural

COUNT, PAIRS = "Attackers", "Two at a time"
SHIFTS = "Attackers change lanes"
OPTIONS = {COUNT: (("20", "10", "40"), "20"), PAIRS: (ON_OFF, "on"),
           SHIFTS: (ON_OFF, "on")}
RECORDS = {"original": "The original: {} points"}
SIDES = ("left", "middle", "right")
RATINGS = ((75, "Space commander!"), (50, "Excellent."),
           (25, "That's more like it."), (0, "Return to Earth!"))
HELP = [
    "This plays like Mattel's Missile Attack of 1977, also sold as Space "
    "Alert. Twenty attackers fly toward your ship. Hit them with your "
    "missiles, as far away as you can.",
    "The field has 3 lanes and 7 rows. Your ship is at the bottom, in the "
    "middle lane. If one attacker reaches it there, the game is over. On the "
    "left and right they fly by.",
    "Press Space to start. Then Space fires a missile. Left and Right Arrow "
    "move the guidance control, and a missile that is flying follows it.",
    "Each attacker has the note of its lane: low on the left, high on the "
    "right. It sounds once for each row and gets louder as it comes near. "
    "When it is in the lane of your guidance control, it growls. Then fire!",
    "Many attackers change lanes on the way. They follow certain patterns, "
    "which you can learn. Sometimes two come close together.",
    "A hit in the farthest row is 6 points, and one less for each row "
    "nearer. After a hit you soon have a new missile. After a miss it takes "
    "longer. A click tells that the next one is ready.",
    "When all 20 have come, you hear the all clear. Under 25 points: return "
    "to Earth! With 75 or more you are a space commander, and more than 100 "
    "is possible.",
    "To ask: S for the score, W for the lane of your guidance control and "
    "your missile, D for the attackers, and G for everything.",
    "Options changes the speed and the attackers. Game type has the newer "
    f"missions. {INDICATORS}, in Settings, turns the added sounds and speech "
    "off.",
]


class Handheld(Base):
    """The part of the app that plays the original game."""
    HINT = ("Space: fire   Left, Right: guide   D: attackers   S: score   "
            "F1: help   Esc: menu")
    BUSY, PLAIN = (LIVE,), Rules()

    def __init__(self, app, seed: int) -> None:
        super().__init__(app, Original(Rules(
            int(app.chosen[COUNT]), app.is_on(PAIRS), app.is_on(SHIFTS)),
            seed))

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
            g.guide(1 if key == pygame.K_RIGHT else -1)
        elif g.state == READY and key in (pygame.K_SPACE, pygame.K_RETURN):
            self.app.be_quiet()
            g.begin()
        elif key == pygame.K_SPACE:
            g.fire()

    def across(self, group: str, name: str, lane: int, *details) -> None:
        self.app.play(group, name, lane, *details,
                      side=0 if self.app.mono else lane - 1, reach=1)

    # ---- what happened ---------------------------------------------------
    def on_start(self):
        self.app.message = ""

    def on_comes(self, slot, lane, row):
        if self.game.state == LIVE:
            self.across(f"thing{slot}", "attacker", lane, row,
                        lane == self.game.lane)

    def on_guided(self, lane):
        self.across("you", "guidance", lane)

    def on_edge(self):
        self.app.play("you", "no_way")

    def on_fired(self):
        self.app.play("arcade", "launch")

    def on_not_armed(self):
        self.app.play("pulse", "no_missile")

    def on_armed(self):
        self.app.play("pulse", "missile_ready")

    def on_missed(self):
        self.app.play("pulse", "missile_gone")
        self.app.message = "Missed."

    def on_hit(self, lane, row):
        self.app.play("arcade", "explosion")
        self.app.message = f"A hit! {plural(ROWS - 1 - row, 'point')}."

    def on_went_by(self, lane):
        self.across("cue", "flies_by", lane)

    def on_game_over(self, saved):
        g, app = self.game, self.app
        app.play("arcade", "all_clear" if saved else "taps")
        text = ("All clear! " if saved else "Your ship is hit. ")
        text += self.score_text()
        if g.rules.attackers == 20:
            text += " " + next(words for points, words in RATINGS
                               if g.score >= points)
        text += self.keep("original", g.score)
        app.announce(2.0 if saved else 3.4,
                     f"{text} Press Enter for the menu.", needed=True)

    # ---- words -----------------------------------------------------------
    def ready_text(self) -> str:
        g = self.game
        if g.state == LIVE:
            return f"{self.score_text()} {self.place_text()}"
        return (f"{g.rules.attackers} attackers. Your guidance control is in "
                "the middle. Press Space to start.")

    def score_text(self) -> str:
        g = self.game
        return (f"{plural(g.score, 'point')}, {g.stopped} stopped, "
                f"{g.rules.attackers - g.sent} to come.")

    def place_text(self) -> str:
        g = self.game
        missile = ("A missile is flying." if g.missile else
                   "A missile is ready." if g.armed else
                   "The next missile is not ready.")
        return f"Guidance: {SIDES[g.lane]}. {missile}"

    def others_text(self) -> str:
        found = [f"{SIDES[one['way'][one['row']]]}, "
                 f"{ROWS - 1 - one['row']} away" for one in self.game.others]
        return f"Attackers: {'; '.join(found) or 'none now'}."

    def prompt(self) -> str:
        g = self.game
        return {READY: "Space: start", OVER: "Enter: menu"}.get(
            g.state, "" if g.missile or g.armed else "Wait for a missile")

    def what_to_do(self) -> str:
        if self.game.state != LIVE:
            return self.go_on_text()
        return ("Listen for an attacker. Move to its lane with Left or Right "
                "Arrow. When it growls, press Space to fire.")

    # ---- lessons and picture ---------------------------------------------
    @staticmethod
    def learn_items() -> list[tuple]:
        def at(lane):
            return (lane - 1, 1)
        items = [(f"Your guidance control goes to the {side}", "you",
                  "guidance", (n,), at(n)) for n, side in enumerate(SIDES)]
        for row, words in ((0, "far away"), (ROWS - 1, "at your ship")):
            items += [(f"An attacker on the {side}, {words}", "thing0",
                       "attacker", (n, row, False), at(n))
                      for n, side in enumerate(SIDES)]
        return items + [
            ("An attacker in the lane of your guidance control", "thing0",
             "attacker", (MIDDLE, 2, True), 0),
            ("You fire", "arcade", "launch", (), 0),
            ("A hit", "arcade", "explosion", (), 0),
            ("Your missile is gone", "pulse", "missile_gone", (), 0),
            ("The next missile is ready", "pulse", "missile_ready", (), 0),
            ("There is no missile yet", "pulse", "no_missile", (), 0),
            ("No lane on that side", "you", "no_way", (), 0),
            ("An attacker flies by on the right", "cue", "flies_by",
             (LANES - 1,), at(LANES - 1)),
            ("All clear", "arcade", "all_clear", (), 0),
            ("Your ship is hit", "arcade", "taps", (), 0)]

    def board_view(self) -> tuple:
        g = self.game
        return (g.state, g.lane, g.score, g.missile, g.armed, g.sent,
                len(g.bursts),
                tuple((one["way"], one["row"]) for one in g.others))

    def try_out(self) -> None:
        self.game.begin()
