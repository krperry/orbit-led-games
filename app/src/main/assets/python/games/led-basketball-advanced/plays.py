"""Keys, words and sounds of the new half-court games."""
import pygame

from game import HOOP, TARGET, HalfCourt
from players import LEVEL_OPTION
from shell import plural
from team import OVER, READY, SHOT, far
from teamplay import TEAM_KEYS, TeamPlay

COUNT, LENGTH = "Defenders", "Quarter"
LENGTHS = {"30 seconds": 30.0, "1 minute": 60.0, "2 minutes": 120.0}
OPTIONS = {**LEVEL_OPTION, COUNT: (("2", "3"), "2"),
           LENGTH: (tuple(LENGTHS), "1 minute")}
REASONS = {"intercepted": "The pass was intercepted.",
           "stolen": "The ball was stolen.",
           "rebound": "The defense has the rebound.",
           "24 seconds": "24 seconds without a shot.",
           "missed": "Missed.", "basket": "It goes in."}


class PlayAdvanced(TeamPlay):
    TOPIC = "The new games"
    TWO_PLAYERS = ("game", "race")
    HINT = ("Arrows: run   T: pass   Hold Space: shoot   C: screen   "
            "Tab: team-mate   S: score   F1: help")
    HELP = [
        "In these games you play with a team-mate on half a court of nine "
        "columns and seven rows. The basket is in the middle of the top "
        "row. Two or three defenders are against you. Hold the arrows to "
        "run.",
        "Your team-mate runs to a free place. A bell tells where: its height "
        "is the row, and its side is left or right of you. When a second, "
        "high note rings with it, the pass is open. T passes. Then you are "
        "the one who has the ball.",
        "To shoot, hold Space. Notes rise. Let go at the note with a bell "
        "in it: it is right for your distance. Two quick bells tell you "
        "that a shot from here has a good chance. Each defender beside you "
        "makes it worse. From four steps or more a basket is worth 3, or "
        "else 2.",
        "A buzz is a defender: high when above you, low when below. Two "
        "quick buzzes are right beside you. When you hear three rising "
        "chirps, the ball is about to be stolen: step away or pass.",
        "C calls a screen: your team-mate stands in the way of the nearest "
        "defender. Go past him on that side.",
        "After a miss the ball falls near the basket. Run to its bells: "
        "the first one there has it. You have 24 seconds for a shot, and "
        "the last five tick.",
        "When the computer has the ball you are a defender. The ball "
        "sounds from its side, and bends up or down to its row. Twice "
        "means that you are beside it: press Space to reach for it. Half "
        "of these work, and after a miss you are off balance. Tab takes "
        "another defender.",
        "Full game has four quarters, and overtime after a tie. In First "
        "to 21 there is no game clock. The practice has shots from "
        "anywhere, passes until one is stolen, and team play with screens.",
        "Two players: the one with the ball has the arrows, Space and T. The "
        "other one defends with W, A, S and D, reaches with F, and takes "
        "another defender with Q."]
    KEYS = [*TEAM_KEYS[:3], ("C", "Call a screen"), *TEAM_KEYS[3:],
            ("G", "Where the basket is, and the chance of a shot")]

    def setup(self, kind="game"):
        chosen = self.app.chosen
        self.RECORD = {"game": "game", "race": "race",
                       "passing": "passing"}.get(kind, "")
        self.game = HalfCourt(kind, LENGTHS[chosen[LENGTH]],
                              int(chosen[COUNT]), self.level, self.robots,
                              self.seed)

    def questions(self):
        return {**super().questions(), pygame.K_g: self.basket_text}

    def other_key(self, key):
        if key == pygame.K_c:
            self.game.call_screen()

    # ---- sounds ------------------------------------------------------------
    def good_place(self):
        return far(self.game.at, HOOP) <= 3

    def good_shot(self):
        g = self.game
        return g.kind != "passing" and g.chance(g.right_light()) >= 0.6

    def good_light(self, light):
        return light == self.game.right_light()

    def on_shot(self, steps, error):
        self.app.play("arcade", "shot")
        self.beat = 0.14
        self.arcs = 0

    def scene(self):
        g = self.game
        if g.state == SHOT:
            self.arcs = getattr(self, "arcs", 0) + 1
            return [("me", "arc", (min(self.arcs, 5), 4), 0)]
        return super().scene()

    def on_basket(self, team, points):
        self.app.play("arcade", "fanfare", points)
        self.after = 1.4 if points == 2 else 2.8
        self.note(f"{points} points for {self.name(team)}. "
                  f"{self.scores_text()} {self.turn_words()}")

    def on_missed(self, error, guarded):
        self.app.play("arcade", "rim")
        why = "a little long" if error > 0 else "a little short" \
            if error < 0 else "a hand was in the way" if guarded \
            else "bad luck"
        self.quiet_note(f"Missed: {why}.")

    def on_turnover(self, why):
        if why == "24 seconds":
            self.app.play("arcade", "whistle", 2)
        self.after = 0.5
        self.note(f"{REASONS[why]} {self.turn_words()}")

    def on_quarter_over(self, quarter):
        self.after = 1.0
        words = "Half time." if quarter == 2 else \
            f"The end of quarter {quarter}." if quarter < 4 else \
            "A tie. Overtime!"
        self.note(f"{words} {self.scores_text()} {self.turn_words()}")

    def on_try(self, good, why):
        g = self.game
        if why == "basket":
            self.app.play("arcade", "swish")
        self.after = 0.5
        self.note(f"{REASONS[why]} {g.good} of {g.tried}.")

    def on_practice_over(self):
        g = self.game
        self.app.play("me", "win")
        self.after = 1.0
        self.note(f"{plural(g.good, 'pass')[:-1]}es in a row."
                  .replace("1 passes", "1 pass") + self.keep(g.good)
                  if g.kind == "passing" and g.good != 1
                  else "1 pass." if g.kind == "passing"
                  else f"The practice is over: {g.good} of {g.tried}.")

    # ---- words -------------------------------------------------------------
    def score_text(self):
        g = self.game
        return plural(g.good, "good pass").replace("passs", "passes") + "." \
            if g.kind == "passing" else super().score_text()

    def time_text(self):
        g = self.game
        if g.practice:
            return ""
        shot = f"{plural(int(g.shot_clock + 0.999), 'second')} to shoot."
        if g.kind == "race":
            return f"The first with {TARGET} wins. {shot}"
        name = f"Quarter {g.quarter}" if g.quarter < 5 else "Overtime"
        return f"{name}, {plural(int(g.clock + 0.999), 'second')} left. " \
               f"{shot}"

    def basket_text(self):
        g = self.game
        if not self.mine:
            return f"The basket is {self.from_words(self.me(), HOOP)}."
        percent = round(g.chance(g.right_light()) * 100)
        return f"The basket is {self.from_words(g.at, HOOP)}. " \
               f"Light {g.right_light()} is right, and a clean shot goes " \
               f"in {percent} times of 100, for {g.pts(g.at)} points."

    def what_to_do(self):
        g = self.game
        if g.kind == "passing" and g.state not in (OVER, READY):
            return "Pass with T, before they steal the ball."
        return super().what_to_do()

    def draw(self, panel, surface):
        panel.court(surface, self.game, self.names_shown(), self.mine)

    @classmethod
    def learn_items(cls):
        return [*super().learn_items(),
                ("Your step near the basket", "me", "step", (5, True), 0),
                ("A shot", "arcade", "shot", (), 0),
                ("It goes in", "arcade", "swish", (), 0),
                ("Two points", "arcade", "fanfare", (2,), 0),
                ("Three points", "arcade", "fanfare", (3,), 0),
                ("Missed", "arcade", "rim", (), 0),
                ("Hurry: under five seconds", "arcade", "hurry", (), 0),
                ("The end of a quarter", "arcade", "buzzer", (), 0)]
