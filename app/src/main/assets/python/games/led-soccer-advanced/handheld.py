"""Keys, words and sounds of the Soccer 2 handheld."""
import pygame

from classic import (CORNER, FLY, GOAL_KICK, HALVES, KICKOFF, LIVE, LOOSE,
                     OVER, PRO, READY, ROOKIE, SPEEDS, THROW_IN, TURNOVER,
                     Soccer)
from fields import FieldPlay
from players import ACT
from shell import plural

# The left hand is free for the first key of each.
THROW, HIGH = (pygame.K_t, pygame.K_p), (pygame.K_v, pygame.K_h)
GAME, SPEED, HALF = "Skill", "Speed", "Half"
OPTIONS = {GAME: ((ROOKIE, PRO), ROOKIE), SPEED: (tuple(SPEEDS), "1"),
           HALF: (tuple(HALVES), "45 minutes")}
WHY = {"taken": "A defender has the ball.",
       "keeper": "The goalkeeper has the ball.",
       "carried out": "The ball must be kicked into the goal.",
       "out": "The ball is out.", "wide": "The ball goes past the goal.",
       "behind": "The ball is behind your own goal line."}


class PlayOriginal(FieldPlay):
    TOPIC, RECORD = "The original game", "original"
    HINT = ("Arrows: one step   T: pass   Space: shoot   V: high kick   "
            "S: score   C: time   D: defenders   F1: help")
    HELP = [
        "This plays like Mattel's Soccer 2 of 1979. The field has nine "
        "sections. The lights show one of them, with seven columns and "
        "five rows. When you run off its end, the next one comes. Visitor "
        "attacks to the right, and Home to the left.",
        "You have one team-mate, and five defenders are against you. The "
        "goal is in section 1, where a goalkeeper waits in the middle row. "
        "Two short beeps tell you that you are there.",
        "T starts the game with a pass. One press of an arrow is one step. "
        "Press two arrows together for a diagonal step, or use Home, End, "
        "Page Up and Page Down.",
        "T passes to your team-mate, straight or diagonally. Then the arrows "
        "move the one who gets the ball. While a low ball rolls, nobody else "
        "moves.",
        "Space shoots, in section 1. The ball must cross the goal line in "
        "the middle row, on the ground. You can shoot from anywhere in the "
        "middle row, or diagonally through its last light. Your step has a "
        "second, high note at such a place. Two quick bells mean that "
        "nobody is in the way.",
        "The goalkeeper follows the ball up and down. Lure him away from "
        "the middle, then shoot. Don't carry the ball over the goal line: "
        "it must be kicked.",
        "In the rookie game a defender who touches the ball only sends it "
        "back to you, or now and then takes it. In the pro game he kicks "
        "it away, and it lies free. Pro kicks have a length by chance, and "
        "you can shoot from anywhere.",
        "V changes between a low and a high kick. A high one flies over "
        "everybody between its first and last light, but may go over the "
        "goal. In the pro game Tab lets the arrows move your team-mate "
        "instead of you.",
        "A ball over the side line is a throw-in for the other side, and "
        "one over the goal line a goal kick. There are two halves of 45 "
        "minutes, and each minute takes ten seconds. At speed 2 the "
        "defenders move twice as fast.",
        "For blind players: the defenders buzz one after the other from "
        "left to right. A higher buzz is nearer the top than you. The slow "
        "wobble is the goalkeeper. A bell is your team-mate, and when a "
        "second note rings with it, a low pass will get there."]
    KEYS = [("Arrows", "One step; two together for a diagonal"),
            ("Home, End, Page Up and Page Down", "One diagonal step"),
            ("T", "Pass"), ("Space or Enter", "Shoot, or start with a pass"),
            ("V", "A high or a low kick"),
            ("Tab", "Move your team-mate, or yourself again (pro)"),
            ("S", "Score"), ("C", "Time"),
            ("D", "Where the defenders and the goalkeeper are"),
            ("W", "Where you are, and the section"),
            ("B", "Where your team-mate is")]
    BEAT = 0.16
    open_said = False

    def setup(self):
        chosen = self.app.chosen
        self.game = Soccer(chosen[GAME], chosen[SPEED],
                           HALVES[chosen[HALF]], self.robots, self.seed)

    # ---- Home runs to the left -------------------------------------------
    @property
    def turn(self) -> int:
        return 1 if self.game.team == 1 else -1

    def side(self, place): return (place[0] - 3) * self.turn

    # ---- keys ------------------------------------------------------------
    def questions(self):
        return {pygame.K_s: self.scores_text, pygame.K_c: self.time_text,
                pygame.K_d: self.where_text, pygame.K_l: self.my_text,
                pygame.K_w: self.my_text,
                pygame.K_b: self.mate_text}

    def press(self, key):
        g = self.game
        if not self.mine:
            if key in ACT:
                self.app.play("menu", "not_now")
            return
        if g.state == READY and key not in HIGH:
            self.app.be_quiet()
        if self.arrow(key):
            return
        if key in THROW or key in ACT and g.state == READY:
            g.throw()
        elif key in ACT:
            g.shoot()
        elif key in HIGH:
            g.change_kick()
        elif key == pygame.K_TAB:
            g.change_man()

    def step(self, way):
        if self.mine:
            self.game.step((way[0] * self.turn, way[1]))

    # ---- the guide -------------------------------------------------------
    def scene(self):
        g = self.game
        if not self.mine or g.state not in (LIVE, LOOSE):
            return []
        if g.state == LOOSE:
            return [("guide", "loose", (g.ball[1],), self.side(g.ball)),
                    ("", "", (), 0)]
        me = g.mate if g.with_mate else g.at
        found = [("guide", "mate", (1, g.mate[1], g.open_pass),
                  self.side(g.mate))]
        found += [("guide", "defender", (d[1] - me[1],), self.side(d))
                  for d in sorted(g.defense, key=self.side)]
        if g.keeper:
            found.append(("guide", "keeper", (g.keeper[1],),
                          self.side(g.keeper)))
        return found

    def listen(self, seconds):
        super().listen(seconds)
        now = self.mine and self.game.open_shot
        if now and not self.open_said:
            self.app.play("me", "shot_open")
        self.open_said = now

    # ---- what happened ---------------------------------------------------
    def on_ready(self, kind):
        g = self.game
        what = {KICKOFF: "Kickoff", GOAL_KICK: "A goal kick",
                CORNER: "A corner kick", THROW_IN: "A throw-in"}.get(kind)
        for_whom = f" for {self.name(g.team)}" if what else ""
        text = f"{what}{for_whom}." if what else self.ball_words()
        if self.mine:
            text += f" {self.way_words()} {self.what_to_do()}"
        self.note(text)

    def ball_words(self):
        who = self.name(self.game.team)
        return "Your ball." if who == "you" else \
            f"{who[0].upper()}{who[1:]} has the ball."

    def way_words(self):
        """Told only when the side with the ball has changed."""
        new = self.game.team != self.told
        self.told = self.game.team
        if not new or self.app.brief:
            return ""
        return f"Attack to the {'right' if self.turn > 0 else 'left'}."

    told = -1

    def on_step(self, x, y):
        self.app.play("me", "step", y, self.game.shot_place,
                      side=self.side((x, y)))

    def on_mate_step(self, x, y):
        self.app.play("me", "own_step", y, side=self.side((x, y)))

    def on_edge(self): self.app.play("me", "edge")
    def on_bump(self): self.app.play("me", "bump")
    def on_second(self): self.app.play("clock", "tick")

    def on_section(self, number):
        if number in (1, 9):
            self.app.play("arcade", "section")
        self.quiet_note(f"Section {number}.")

    def on_kick(self, passing, loft):
        self.app.play("arcade", f"{loft}_kick")
        self.quiet_note("A pass." if passing else "A shot.")

    def on_kick_kind(self, high):
        self.app.play("me", "high_kick" if high else "low_kick")
        self.quiet_note(f"The next kick is {'high' if high else 'low'}.")

    def on_man(self, mate):
        self.app.play("me", "own_step", 4 if mate else 0)
        self.quiet_note("The arrows move your team-mate." if mate
                        else "The arrows move you.")

    def on_ball(self, x, y):
        self.app.play("me", "flying", y, side=self.side((x, y)))

    def on_loose(self, x, y):
        self.app.play("arcade", "buzz")
        self.quiet_note("The ball is loose.")

    def on_caught(self, x, y):
        self.app.play("arcade", "catch")
        self.quiet_note("You have the ball." if self.mine
                        else "The pass is caught.")

    def on_rebound(self, x, y):
        self.app.play("me", "bump")
        self.quiet_note("The ball comes back to you.")

    def on_kicked_away(self): self.app.play("me", "blocked")

    def on_pass_first(self):
        self.app.play("me", "edge")
        self.say("Start with a pass: press T.")

    def on_no_shot(self):
        self.app.play("me", "edge")
        self.quiet_note("In the rookie game you shoot in section 1.")

    def on_lost(self, why):
        self.app.play("arcade", "whistle", 1)
        self.after = 0.5
        self.note(WHY[why])

    def on_goal(self, team):
        self.app.play("arcade", "goal")
        self.after = 1.3
        self.note(f"Goal for {self.name(team)}! {self.scores_text()}")

    def on_half_time(self):
        self.app.play("arcade", "whistle", 2)
        self.after = 1.0
        self.note(f"Half time. {self.scores_text()}")

    def on_game_over(self):
        self.app.play("arcade", "whistle", 3)
        self.after = 1.4
        self.note(f"The game is over. {self.result_text()}"
                  + self.keep_win())

    # ---- words -----------------------------------------------------------
    def ready_text(self): return f"{self.app.line}."

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return self.over_text()
        if not self.mine:
            return "The computer has the ball."
        who = "" if self.alone else f"{self.name(g.team)}: "
        text = {READY: "start with an arrow." if g.kind == TURNOVER
                else "press T to pass.",
                LIVE: "T passes, and Space shoots."
                      if g.pro or g.section == 1
                      else "run on, or pass with T.",
                FLY: "go on with the arrows when you have the ball.",
                LOOSE: "run to the ball!"}[g.state]
        return who + (text if who else text[0].upper() + text[1:])

    def time_text(self):
        g = self.game
        played = int(g.minutes - g.clock)
        return f"{('First', 'Second')[g.half - 1]} half, " \
               f"{plural(played, 'minute')} of {int(g.minutes)} played."

    def spot(self, place):
        x = place[0] + 1 if self.turn > 0 else 7 - place[0]
        return f"column {x}, row {place[1] + 1}"

    def my_text(self):
        g = self.game
        where = "the goal is here" if g.section == 1 else \
            f"{plural(g.section - 1, 'section')} from the goal"
        return f"{'You are' if self.mine else 'The ball is'} in " \
               f"{self.spot(g.at)}, section {g.section}: {where}."

    def mate_text(self):
        g = self.game
        return f"Your team-mate is in {self.spot(g.mate)}, and a low pass " \
               f"is {'open' if g.open_pass else 'not open'}."

    def where_text(self):
        g = self.game
        text = "Defenders: " + "; ".join(
            self.spot(d) for d in sorted(g.defense, key=self.side)) + "."
        if g.keeper:
            text += f" The goalkeeper is in row {g.keeper[1] + 1}."
        return text

    def score_line(self):
        g = self.game
        return f"{self.scores_text()}   {self.time_text()}   " \
               f"Section {g.section}"

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.at, g.mate, g.taken, g.ball,
                g.high, g.with_mate, g.section, g.team)

    def names_shown(self):
        return ("YOU", "COMPUTER") if self.alone else ("HOME", "VISITOR")

    def draw(self, panel, surface):
        panel.handheld(surface, self.game, self.names_shown())

    @classmethod
    def learn_items(cls):
        return [
            ("Your step in row 1", "me", "step", (0, False), 0),
            ("Your step in row 3", "me", "step", (2, False), 0),
            ("Your step in row 5", "me", "step", (4, False), 0),
            ("A place to shoot from, in row 3", "me", "step", (2, True), 0),
            ("Your team-mate in row 1", "guide", "mate", (1, 0, False), 0),
            ("Your team-mate in row 5", "guide", "mate", (1, 4, False), 0),
            ("Your team-mate in row 5, and the pass is open", "guide",
             "mate", (1, 4, True), 0),
            ("A defender in your row", "guide", "defender", (0,), 0),
            ("A defender 3 rows above you", "guide", "defender", (3,), 0),
            ("A defender 3 rows below you", "guide", "defender", (-3,), 0),
            ("The goalkeeper in the middle", "guide", "keeper", (2,), 0),
            ("The way to the goal is clear: shoot", "me", "shot_open", (),
             0),
            ("The ball lies free in row 4", "guide", "loose", (3,), 0),
            ("The edge of the field", "me", "edge", (), 0),
            ("Somebody is in the way", "me", "bump", (), 0),
            ("A low kick", "arcade", "low_kick", (), 0),
            ("A high kick", "arcade", "high_kick", (), 0),
            ("You have the ball", "arcade", "catch", (), 0),
            ("The ball is loose", "arcade", "buzz", (), 0),
            ("The section with a goal", "arcade", "section", (), 0),
            ("One whistle: the other side has the ball", "arcade",
             "whistle", (1,), 0),
            ("Goal!", "arcade", "goal", (), 0),
            ("Two whistles: half time", "arcade", "whistle", (2,), 0),
            ("Three whistles: the end", "arcade", "whistle", (3,), 0)]

    def try_out(self):
        g = self.game
        g.robots = ()
        g.throw()
