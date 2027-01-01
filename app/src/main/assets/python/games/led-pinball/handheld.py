"""Keys, words and sounds of a pinball table, and of the original."""
import pygame

from classic import (BALLS, BUMPERS, FREE_GATE, KICKER, LANES, LEFT, LIGHTS,
                     READY, RIGHT, SHOOTING, TARGETS, Wildfire)
from players import ACT, OVER, Play


SHOOTER, HOLD_IT, TWICE = "Shooter", "hold the key", "press twice"
PEOPLE, SPEED = "Players", "Speed of the ball"
LEFTS = (pygame.K_LEFT, pygame.K_a, pygame.K_z)
RIGHTS = (pygame.K_RIGHT, pygame.K_d, pygame.K_SLASH)
SHOOTS = (*ACT, pygame.K_DOWN)


class PlayBall(Play):
    """What all tables share."""
    COUNT_IN = True
    KEYS = [("Left Arrow, A or Z", "Left flippers, or a nudge"),
            ("Right Arrow, D or Slash", "Right flippers, or a nudge"),
            ("Space, Enter or Down Arrow",
             "The shooter: hold it and let go"),
            ("F", "Stop the ball and hear the table, and go on"),
            ("S", "Score"), ("T", "What is lit"), ("W", "Where the ball is")]
    frozen = False

    def questions(self):
        return {pygame.K_s: self.score_text, pygame.K_t: self.table_text,
                pygame.K_w: self.where_text}

    # ---- keys ------------------------------------------------------------
    def press(self, key):
        g = self.game
        if key in (pygame.K_f, pygame.K_p):
            self.freeze()
        elif self.frozen:
            self.app.play("keys", "edge")
        elif key in SHOOTS:
            if g.state == READY:
                self.app.be_quiet()
                g.shoot_down()
            elif g.state == SHOOTING:    # with "press twice"
                g.shoot_up()
        elif key in LEFTS or key in RIGHTS:
            self.flip(LEFT if key in LEFTS else RIGHT)

    def flip(self, side):
        self.game.flip(side)

    def release(self, key):
        if key in SHOOTS and self.game.state == SHOOTING \
                and self.app.chosen[SHOOTER] == HOLD_IT:
            self.game.shoot_up()

    def let_go(self):
        """The window is lost: nothing is held any more."""
        self.release(pygame.K_SPACE)

    def freeze(self):
        """Stop the time and tell the table. The game counts in to go on."""
        if self.frozen:
            self.frozen = False
            self.app.be_quiet()
            if self.game.moving:
                self.app.count_in = 1.2
                self.app.play("menu", "count_in")
        else:
            self.frozen = True
            self.app.play("keys", "mark")
            self.say(f"Stopped. {self.where_text()} {self.table_text()} "
                     "F goes on.")

    def advance(self, seconds):
        if self.frozen:
            self.show_events()
        else:
            super().advance(seconds)

    def busy(self):
        return self.game.moving and not self.frozen

    # ---- what happened ---------------------------------------------------
    def on_power(self, power):
        self.app.play("arcade", "shooter", power)

    def on_shot(self, power):
        self.app.play("arcade", "shot")

    def on_flipper(self, side):
        self.app.play("arcade", "flipper")

    def shoot_text(self):
        return ("Hold Space, and let go to shoot."
                if self.app.chosen[SHOOTER] == HOLD_IT else
                "Press Space, and again to shoot.")

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == READY:
            return self.shoot_text()
        return "The ball is on the table." if g.state != SHOOTING \
            else "Let go to shoot."

    def prompt(self):
        return "Stopped. F goes on" if self.frozen else self.what_to_do()

    def ready_text(self): return f"{self.app.line}."

    def board_view(self):
        return (*super().board_view(), self.frozen,
                self.game.ticks // 3 if self.busy() else 0)

    @classmethod
    def learn_items(cls):
        return [
            ("Where the ball is: high up", "keys", "ball", (8,), 0),
            ("Where the ball is: far down", "keys", "ball", (0,), 0),
            ("Press the left flipper now", "keys", "ready", ("left", True),
             0),
            ("Press the right flipper now", "keys", "ready",
             ("right", True), 0),
            ("A flipper moves", "arcade", "flipper", (), 0),
            ("The shooter, softest", "arcade", "shooter", (0,), 0),
            ("The shooter, hardest", "arcade", "shooter", (3,), 0),
            ("The ball is shot", "arcade", "shot", (), 0),
            ("The first bumper", "arcade", "bumper", (0, False), 0),
            ("The second bumper", "arcade", "bumper", (1, False), 0),
            ("The third bumper", "arcade", "bumper", (2, False), 0),
            ("A lane", "arcade", "lane", (), 0),
            ("A target", "arcade", "target", (), 0),
            ("The ball is lost", "arcade", "drain", (), 0)]


PLACES = {**{at: name for at, name in zip(
    BUMPERS, ("the left bumper", "the lower bumper", "the right bumper"))},
    15: "the kicker target", 21: "the top arch gate",
    34: "the cave", 36: "the free ball gate", 35: "the kick-out hole",
    37: "the exit lane", 31: "the upper left flipper",
    27: "the upper right flipper", 45: "the lower left flipper",
    47: "the lower right flipper", 48: "the out hole", 9: "the top arch",
    3: "the shooter lane", 12: "the left lane", 13: "the middle lane",
    14: "the right lane"}
LANE_NAMES = {12: "left", 13: "middle", 14: "right"}


def place_text(at: int) -> str:
    """The feature that is nearest to a light."""
    x, y = LIGHTS[at]
    near = min(PLACES, key=lambda one: (LIGHTS[one][0] - x) ** 2
               + (LIGHTS[one][1] - y) ** 2)
    return ("at " if near == at else "near ") + PLACES[near]


class PlayWildfire(PlayBall):
    TOPIC, RECORD = "The original game", "original"
    HINT = ("Left, Right: flippers   Space: shooter   1 to 3: speed   "
            "F: stop   S: score   T: what is lit   F1: help")
    HELP = [
        "This plays like Parker Brothers' Wildfire of 1979. You have five "
        "balls. Hold Space and let go: the longer you hold it, the harder "
        "is the shot, and the farther to the left the ball falls into one "
        "of three lanes. All points are thousands.",
        "Left and Right Arrow are the flippers, two on each side. Press "
        "when the ball comes to one. An early press sends the ball high, "
        "and a late one low, or over to the other flipper.",
        "For blind players the ball ticks from light to light, high when it "
        "is high up. Two low beeps mean: press left now. One high beep "
        "means: press right now. Thin and quiet beeps are nudge points, "
        "where the button pushes the ball back or away from the exit lane.",
        "Three presses of one button in a second are a tilt. It costs the "
        "ball and its bonus.",
        "A lane brings 1 and lights the bumper below it for the whole game. "
        "Bumpers bring 1, or 3 when lit. The three knock-out targets and "
        "the kicker target bring 5 each. The kicker then saves balls from "
        "the exit lane. Behind the top arch gate the ball goes back to the "
        "lanes, and behind the free ball gate you shoot it again.",
        "The cave brings 1, or 10 when it is lit. The hole brings 1 for "
        "each second. After a ball you get 15 for three lit bumpers, 20 for "
        "all four targets, and 40 for the lit cave.",
        "Before a shot, 1, 2 and 3 choose the speed."]
    KEYS = [*PlayBall.KEYS, ("1, 2 or 3", "The speed, before a shot")]

    def setup(self):
        chosen = self.app.chosen
        self.game = Wildfire(int(chosen[PEOPLE]), int(chosen[SPEED]),
                             self.seed)
        if len(self.game.players) > 1:
            self.RECORD = ""

    def press(self, key):
        speeds = (pygame.K_1, pygame.K_2, pygame.K_3)
        if key in speeds:
            self.game.set_speed(speeds.index(key) + 1)
        else:
            super().press(key)

    def side(self, at):
        return (LIGHTS[at][0] - 48) / 16

    # ---- what happened ---------------------------------------------------
    def on_speed(self, speed):
        self.app.play("arcade", "beep")
        self.say(f"Speed {speed}.")

    def on_turn(self, who, ball):
        self.after = max(self.after, 0.2)
        many = len(self.game.players) > 1
        self.note((f"Player {who + 1}, ball" if many else "Ball")
                  + f" {ball}. {self.shoot_text()}", log=False)

    def on_ball(self, at):
        if self.game.point is None:      # the other signal must be heard
            self.app.play("keys", "ball",
                          round((170 - LIGHTS[at][1]) / 18),
                          side=self.side(at))

    def on_near(self, at, side, flipper):
        self.app.play("keys", "ready", side, flipper, side=self.side(at))

    def on_twang(self): self.app.play("arcade", "twang")

    def on_lane(self, at, new):
        self.app.play("arcade", "lane")
        if new:
            self.log.append(f"The {LANE_NAMES[at]} lane lights "
                            f"{PLACES[LANES[at]]}.")

    def on_bumper(self, at, lit):
        self.app.play("arcade", "bumper", BUMPERS.index(at), lit)

    def on_target(self, name):
        self.app.play("arcade", "target")
        self.log.append(f"The {name} target is out.")

    def on_cave_lit(self):
        self.app.play("arcade", "bonus")
        self.log.append("The cave is lit!")

    def on_gate(self): self.app.play("arcade", "twang")

    def on_cave(self, lit):
        self.app.play("arcade", "cave", lit)
        self.log.append("The ball was in the cave.")

    def on_hole(self, left): self.app.play("arcade", "hole")
    def on_thrown_out(self): self.app.play("arcade", "kicked")

    def on_kicked(self):
        self.app.play("arcade", "kicked")
        self.log.append("The kicker saved the ball.")

    def on_tilt(self):
        self.app.play("arcade", "tilt")
        self.note("Tilt!")

    def on_free_ball(self):
        self.app.play("arcade", "free_ball")
        self.after = 0.5
        self.note(f"Free ball! {self.shoot_text()}")

    def on_lost(self, why, who, ball, bonus, score):
        if bonus:
            self.app.play("arcade", "bonus")
        elif why != "tilt":
            self.app.play("arcade", "drain")
        self.after = 0.6
        where = {"out": "The ball is out.", "exit": "Lost in the exit lane.",
                 "tilt": "The ball is lost."}[why]
        extra = "".join(f" {worth} for {name}." for name, worth in bonus)
        self.note(f"{where}{extra} Score {score} thousand.")

    def on_game_over(self, winners):
        g = self.game
        self.app.play("keys", "win")
        self.after = 1.0
        if len(g.players) == 1:
            score = g.players[0].score
            self.note(f"The game is over with {score} thousand points."
                      + (self.keep(score) if score else ""))
        else:
            who = " and ".join(f"player {i + 1}" for i in winners)
            self.note(f"The game is over. {self.score_text()} Best: {who}.")

    # ---- words -----------------------------------------------------------
    def score_text(self):
        g = self.game
        if len(g.players) == 1:
            return f"{g.me.score} thousand points, ball {g.me.ball} of " \
                   f"{BALLS}."
        return " ".join(f"Player {i + 1}: {p.score} thousand."
                        for i, p in enumerate(g.players))

    def table_text(self):
        g = self.game
        lit = [PLACES[at] for at in BUMPERS if at in g.me.bumpers]
        left = [name for name in TARGETS if name in g.lit]
        return (f"Lit bumpers: {', '.join(lit) or 'none'}. Targets to hit: "
                f"{', '.join(left) or 'none'}."
                + (" The cave is lit." if g.cave_lit else "")
                + (" The kicker is on." if KICKER not in g.lit else "")
                + (" The free ball gate is open."
                   if FREE_GATE not in g.lit else ""))

    def where_text(self):
        g = self.game
        if g.state == READY:
            return "The ball waits in the shooter lane."
        return f"The ball is {place_text(g.at)}."

    def score_line(self):
        g = self.game
        text = f"Score {g.me.score * 1000:,}   Ball {g.me.ball} of {BALLS}   " \
               f"Speed {g.speed}"
        return (f"Player {g.who + 1}   " if len(g.players) > 1 else "") \
            + text

    def draw(self, panel, surface):
        panel.wildfire(surface, self.game)

    @classmethod
    def learn_items(cls):
        return [
            *super().learn_items(),
            ("A nudge to the right, with the left button", "keys", "ready",
             ("left", False), 0),
            ("A nudge to the left, with the right button", "keys", "ready",
             ("right", False), 0),
            ("A bumper that is lit", "arcade", "bumper", (0, True), 0),
            ("The spring gate", "arcade", "twang", (), 0),
            ("The hole holds the ball", "arcade", "hole", (), 0),
            ("The cave", "arcade", "cave", (False,), 0),
            ("The cave when it is lit", "arcade", "cave", (True,), 0),
            ("The kicker or the hole throws the ball", "arcade", "kicked",
             (), 0),
            ("A free ball", "arcade", "free_ball", (), 0),
            ("Bonus points", "arcade", "bonus", (), 0),
            ("Tilt", "arcade", "tilt", (), 0)]

    def try_out(self):
        self.game.shoot_down()
        self.game.update(0.3)
        self.game.shoot_up()


