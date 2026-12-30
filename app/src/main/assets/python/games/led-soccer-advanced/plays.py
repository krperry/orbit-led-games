"""Keys, words and sounds of the new soccer games."""
import pygame

from fields import ARROWS, LETTERS
from game import GOALS, LINE, MIDDLE, PARTS, SAFE, Pitch
from players import ACT, LEVEL_OPTION
from shell import plural
from team import LIVE, METER, OVER, READY, far
from teamplay import TEAM_KEYS, TeamPlay

MATES, OFFSIDE, LENGTH = "Team-mates", "Offside", "Match half"
LENGTHS = {"1 minute": 60.0, "2 minutes": 120.0, "3 minutes": 180.0}
OPTIONS = {**LEVEL_OPTION, MATES: (("2", "3"), "2"),
           OFFSIDE: (("off", "on"), "off"),
           LENGTH: (tuple(LENGTHS), "1 minute")}
PART_NAMES = ("low", "middle", "high")
REASONS = {"intercepted": "The pass was intercepted.",
           "stolen": "The ball was stolen.",
           "rebound": "The defense has the loose ball.",
           "offside": "Offside!"}
SHOT_WORDS = {"goal": "Goal!", "saved": "Saved.", "over": "Over the goal.",
              "short": "Too weak.", "blocked": "Blocked."}


class PlayAdvanced(TeamPlay):
    TOPIC = "The new games"
    TWO_PLAYERS = ("match", "race", "penalties")
    HINT = ("Arrows: run   P: pass   Hold Space: shoot, Up, Down: aim   "
            "Tab: team-mate   S: score   F1: help")
    HELP = [
        "In these games the field has 13 columns and 9 rows, and you play "
        "with two or three team-mates. Hold the arrows to run. Home "
        "attacks to the right, and Visitor to the left.",
        "Your team-mates run ahead to free places. A bell tells where the "
        "first one is, and two short notes the second one. The height is "
        "the row, and the side is left or right of you. When a high note "
        "rings with it, the pass is open. Tab changes the team-mate, and P "
        "passes. Then you are the one who has the ball.",
        "To shoot, hold Space. Notes rise: the shot gets harder. Let go at "
        "a note with a bell in it. Too soon is too weak, and the last two "
        "lights go over the goal. While you hold it, Up and Down Arrow aim "
        "at the low, middle or high part of the goal.",
        "The goalkeeper is a slow wobble. Its height is his row. He stays "
        "in front of the ball, so aim at another part. He needs a moment "
        "before he moves, and hard shots are fast.",
        "A buzz is a defender: high when above you, low when below. Two "
        "quick buzzes are right beside you. When you hear three rising "
        "chirps, the ball is about to be stolen: step away or pass. A "
        "defender on the way of a shot blocks it.",
        "When the computer has the ball you are the defender nearest to "
        "it. The ball sounds from its side, and bends up or down to its "
        "row. Twice means that you are beside it: press Space to reach for "
        "it. Tab takes another defender.",
        "In penalties the goalkeeper is you when the computer shoots. "
        "After the kick you hear a note for the low, middle or high part. "
        "Go there with Up or Down Arrow.",
        "The match has two halves, and extra time after a tie, where one "
        "goal wins. In First to 3 goals there is no clock. In Penalties "
        "each side has five kicks. The practice has passes in triangles, "
        "shots, and goalkeeping.",
        "The option Offside adds a rule: you may not pass to a team-mate "
        "in the other half who is nearer the goal than you and all the "
        "defenders.",
        "Two players: the one with the ball has the arrows, Space and P. "
        "The other one defends with W, A, S and D, reaches with F, and "
        "takes another defender with Q."]
    KEYS = [*TEAM_KEYS[:2],
            ("Up and Down Arrow, while you hold Space", "Aim"),
            *TEAM_KEYS[2:],
            ("G", "The goal, the goalkeeper and your aim")]

    def setup(self, kind="match"):
        chosen = self.app.chosen
        self.RECORD = {"match": "match", "race": "race",
                       "triangles": "triangles"}.get(kind, "")
        self.game = Pitch(kind, LENGTHS[chosen[LENGTH]],
                          int(chosen[MATES]) + 1, chosen[OFFSIDE] == "on",
                          self.level, self.robots, self.seed)

    def questions(self):
        return {**super().questions(), pygame.K_g: self.goal_text}

    # ---- Visitor attacks to the left -------------------------------------
    def shown(self, place):
        return place if self.game.team == 0 else (12 - place[0], place[1])

    def turned(self, way):
        return way if self.game.team == 0 else (-way[0], way[1])

    # ---- keys --------------------------------------------------------------
    def press(self, key):
        g = self.game
        up = ARROWS.get(key, (0, 0))[1]
        if self.mine and up and (g.state == METER or g.alone_shot
                                 and g.state in (READY, LIVE)):
            g.aim_by(up)
            return
        if g.alone_shot and self.mine and g.state == READY and key in ACT:
            self.app.be_quiet()
            g.start()                    # and the meter starts at once
        super().press(key)

    def move(self):
        g = self.game
        if g.you_keep:
            keys = ARROWS if self.alone else LETTERS
            ways = [keys[k][1] for k in self.held if k in keys]
            way = 0, (sum(ways) > 0) - (sum(ways) < 0)
            fresh = way[1] and way != g.ways[1 - g.team]
            g.ways[1 - g.team] = way
            if fresh and g.moving:
                g.walk(1 - g.team)
        else:
            super().move()

    # ---- sounds --------------------------------------------------------------
    def scene(self):
        g = self.game
        if self.mine and g.state in (LIVE, METER) and not (
                g.kind == "triangles"):
            sound = ("guide", "keeper", (g.keeper,),
                     self.side((LINE, g.keeper), g.at))
            if g.state == METER:
                return [sound, ("", "", (), 0)]
            if far(g.at, (13, MIDDLE)) <= 8:
                return [*super().scene(), sound]
        return super().scene()

    def good_place(self):
        return far(self.game.at, (13, MIDDLE)) <= 6

    def good_shot(self):
        g = self.game
        return g.kind != "triangles" and self.good_place() and any(
            PARTS[p] != g.keeper and not g.way_blocked(p) for p in range(3))

    def good_light(self, light):
        return light <= SAFE and self.game.reaches(light)

    def on_aim(self, part):
        self.app.play("me", "aim", PARTS[part])
        self.quiet_note(f"Aim {PART_NAMES[part]}.")

    def on_windup(self): self.app.play("me", "windup")

    def on_shot(self, part):
        self.app.play("arcade", "shot", PARTS[part])
        self.quiet_note("A shot!")

    def on_keeper(self, row):
        if self.game.you_keep:
            self.app.play("me", "own_step", row)

    def on_blocked(self): self.app.play("arcade", "blocked")
    def on_whistle(self): self.app.play("arcade", "whistle", 1)

    def shot_sound(self, why):
        self.app.play("arcade", {"goal": "goal", "saved": "saved",
                                 "over": "over"}.get(why, "blocked"))
        self.after = 1.3 if why == "goal" else 0.5

    def on_shot_over(self, team, why):
        self.shot_sound(why)
        text = SHOT_WORDS[why]
        if why == "goal":
            text = f"Goal for {self.name(team)}!"
        if why == "goal" or self.game.kind == "penalties":
            text += f" {self.scores_text()}"
        self.note(f"{text} {self.next_words()}")

    def next_words(self):
        g = self.game
        if g.state == OVER:
            return ""
        if g.kind == "penalties":
            return f"Penalty for {self.name(g.team)}."
        side = "right" if g.team == 0 else "left"
        return f"{self.turn_words()}" + (
            f" Attack to the {side}." if self.mine and not self.app.brief
            and not self.alone else "")

    def on_turnover(self, why):
        if why == "offside":
            self.app.play("arcade", "whistle", 1)
        self.after = 0.5
        self.note(f"{REASONS[why]} {self.next_words()}")

    def on_half_over(self, half):
        self.app.play("arcade", "whistle", 2)
        self.after = 1.0
        words = "Half time." if half == 2 else \
            "A tie. Extra time: the next goal wins."
        self.note(f"{words} {self.scores_text()} {self.next_words()}")

    def on_try(self, why):
        g = self.game
        if why in SHOT_WORDS:
            self.shot_sound(why)
        self.note(f"{SHOT_WORDS.get(why) or REASONS[why]} "
                  f"{g.good} of {g.tried}.")

    def on_practice_over(self):
        g = self.game
        self.app.play("me", "win")
        self.after = 1.0
        passes = f"{g.good} pass{'' if g.good == 1 else 'es'} in a row."
        self.note(passes + self.keep(g.good) if g.kind == "triangles" else
                  f"The practice is over: {g.good} of {g.tried}.")

    # ---- words -----------------------------------------------------------------
    def score_text(self):
        g = self.game
        if g.kind == "triangles":
            return f"{g.good} good pass{'' if g.good == 1 else 'es'}."
        return super().score_text()

    def time_text(self):
        g = self.game
        if g.kind == "race":
            return f"The first with {GOALS} goals wins."
        if g.kind == "penalties":
            return f"{plural(sum(g.shots), 'penalty kick')} taken."
        if g.practice:
            return ""
        name = ("First half", "Second half", "Extra time")[g.half - 1]
        return f"{name}, {plural(int(g.clock + 0.999), 'second')} left."

    def goal_text(self):
        g = self.game
        steps = far(g.at, (13, MIDDLE))
        text = f"The goal is {plural(steps, 'step')} from " \
               f"{'you' if self.mine else 'the ball'}, " \
               f"{'to the right' if g.team == 0 else 'to the left'}. " \
               f"The goalkeeper is in the {PART_NAMES[g.keeper - 3]} part."
        if self.mine:
            text += f" You aim {PART_NAMES[g.aim]}."
        return text

    def ready_text(self):
        g = self.game
        turn = "" if g.practice else f" {self.next_words()}"
        return f"{self.app.line}.{turn} {self.what_to_do()}"

    def what_to_do(self):
        g = self.game
        if g.kind == "triangles" and g.state not in (OVER, READY):
            return "Pass with P, before they get the ball."
        if g.you_keep and not self.mine and g.state != OVER:
            return "You are the goalkeeper. After the shot, go to its " \
                   "height with Up or Down Arrow."
        if g.alone_shot and self.mine and g.state in (READY, LIVE):
            return "Aim with Up and Down Arrow. Hold Space, and let go to " \
                   "shoot."
        return super().what_to_do()

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.keeper, g.aim, g.team)

    def draw(self, panel, surface):
        panel.pitch(surface, self.game, self.names_shown())

    @classmethod
    def learn_items(cls):
        return [*super().learn_items(),
                ("The second team-mate, in row 6", "guide", "mate",
                 (2, 5, False), 0),
                ("The goalkeeper, low", "guide", "keeper", (3,), 0),
                ("The goalkeeper, high", "guide", "keeper", (5,), 0),
                ("You aim low", "me", "aim", (3,), 0),
                ("You aim high", "me", "aim", (5,), 0),
                ("The computer is about to shoot", "me", "windup", (), 0),
                ("A shot at the low part", "arcade", "shot", (3,), 0),
                ("A shot at the middle", "arcade", "shot", (4,), 0),
                ("A shot at the high part", "arcade", "shot", (5,), 0),
                ("Goal!", "arcade", "goal", (), 0),
                ("Saved", "arcade", "saved", (), 0),
                ("Over the goal", "arcade", "over", (), 0),
                ("Blocked, or too weak", "arcade", "blocked", (), 0),
                ("Half time", "arcade", "whistle", (2,), 0)]
