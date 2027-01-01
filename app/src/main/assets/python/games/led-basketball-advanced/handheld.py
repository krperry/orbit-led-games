"""Keys, words and sounds of the Basketball 2 handheld."""
import pygame

from classic import (CHOOSE, FOUL, LIVE, LOOSE, MAN, OVER,
                     PASS, PRESS, READY, SHOT, ZONE, Basketball, line)
from fields import FieldPlay
from players import ACT
from shell import plural

THROW = pygame.K_t, pygame.K_p          # the left hand is free for the first one
SPEED = "Speed"
KINDS = {pygame.K_1: MAN, pygame.K_2: ZONE, pygame.K_3: PRESS,
         pygame.K_KP1: MAN, pygame.K_KP2: ZONE, pygame.K_KP3: PRESS}
KIND_WORDS = {MAN: "Man to man", ZONE: "Zone", PRESS: "Press"}
REASONS = {"out": "The pass goes out.", "stolen": "Intercepted.",
           "24 seconds": "24 seconds without a shot.",
           "3 seconds": "Three seconds in the key.",
           "rebound": "The defense has the ball."}


class PlayOriginal(FieldPlay):
    TOPIC, RECORD = "The original game", "original"
    HINT = ("Arrows: one step   T: pass   Space: shoot   1, 2, 3: defense   "
            "S: score   C: time   D: defenders   F1: help")
    HELP = [
        "This plays like Mattel's Basketball 2 of 1979. The court has seven "
        "columns and five rows, and the basket is over the middle of the "
        "top row. You have one team-mate, and five defenders are against "
        "you.",
        "Before each attack the other side chooses its defense: 1 is man to "
        "man, 2 is a zone, and 3 is a press. The one with the ball is not "
        "told which.",
        "One press of an arrow is one step. Press two arrows together for a "
        "diagonal step, or use Home, End, Page Up and Page Down.",
        "T passes straight or diagonally toward your team-mate. If he is on "
        "that line the ball gets to him, and you go on with him. A defender "
        "on the way takes the ball, but not one right beside you.",
        "Space shoots. The ball can go in from 17 places. Your step has a "
        "second, high note there. A defender on the way blocks the shot, "
        "and the first one at the loose ball has it. Two quick bells mean "
        "that nobody is in the way: shoot!",
        "Most places are worth 2 points. The two top corners, the two "
        "places at the sides of row 2, and the middle of row 1 are worth "
        "3.",
        "A shot may be fouled, most often near the basket. Then Space "
        "throws a free throw, one after a basket and two after a miss.",
        "You have 24 seconds for a shot, and may stand only 3 seconds in "
        "the key, which is the middle three columns from row 3 up. A "
        "second of this clock is shorter than a real one. There are four "
        "quarters of 12 minutes, and overtime after a tie.",
        "For blind players: the defenders buzz one after the other from "
        "left to right. A higher buzz is nearer the top than you. A bell "
        "is your team-mate, and when a second note rings with it, a pass "
        "will get there."]
    KEYS = [("Arrows", "One step; two together for a diagonal"),
            ("Home, End, Page Up and Page Down", "One diagonal step"),
            ("T", "Pass"), ("Space or Enter", "Start, shoot, free throw"),
            ("1, 2 and 3", "Your defense: man to man, zone or press"),
            ("S", "Score"), ("C", "Time, and the 24 seconds"),
            ("D", "Where the defenders are"),
            ("W", "Where you are, and what a shot is worth"),
            ("B", "Where your team-mate is")]
    BEAT = 0.16
    open_said = False

    def setup(self):
        self.game = Basketball(self.app.chosen[SPEED], self.robots,
                               self.seed)

    # ---- keys ------------------------------------------------------------
    def questions(self):
        return {pygame.K_s: self.scores_text, pygame.K_c: self.time_text,
                pygame.K_d: self.where_text, pygame.K_l: self.my_text,
                pygame.K_w: self.my_text,
                pygame.K_b: self.mate_text}

    def press(self, key):
        g = self.game
        if g.state == CHOOSE:
            if key in KINDS:
                g.set_defense(KINDS[key])
            else:
                self.say(self.what_to_do())
            return
        if not self.mine:
            if key in ACT:
                self.app.play("menu", "not_now")
            return
        if g.state == READY:
            self.app.be_quiet()
        if self.arrow(key):
            return
        if key in THROW:
            g.throw()
        elif key in ACT:
            if g.state == READY:
                g.start()
            else:
                g.shoot()

    def step(self, way):
        if self.mine:
            if self.game.state == LOOSE:
                self.game.run_loose(way)
            else:
                self.game.step(way)

    # ---- the guide -------------------------------------------------------
    @staticmethod
    def side(place): return place[0] - 3

    def scene(self):
        g = self.game
        if not self.mine:
            return []
        if g.state == LOOSE:
            return [("guide", "loose", (g.ball[1],), self.side(g.ball)),
                    ("", "", (), 0)]
        if g.state != LIVE:
            return []
        return [("guide", "mate", (1, g.mate[1], g.open_pass),
                 self.side(g.mate)), *(
            ("guide", "defender", (d[1] - g.at[1],), self.side(d))
            for d in sorted(g.defense))]

    def listen(self, seconds):
        super().listen(seconds)
        now = self.mine and self.game.open_shot
        if now and not self.open_said:
            self.app.play("me", "shot_open")
        self.open_said = now

    # ---- what happened ---------------------------------------------------
    def on_defense_set(self):
        self.after = 0.2
        g = self.game
        if self.mine:
            self.note(f"{self.ball_words()} {self.what_to_do()}")
        else:
            self.note(f"{KIND_WORDS[g.defense_kind]}. The computer attacks.",
                      log=False)

    def ball_words(self):
        who = self.name(self.game.team)
        return "Your ball." if who == "you" else \
            f"{who[0].upper()}{who[1:]} has the ball."

    def on_step(self, x, y):
        self.app.play("me", "step", y, self.game.points > 0,
                      side=self.side((x, y)))

    def on_edge(self): self.app.play("me", "edge")
    def on_bump(self): self.app.play("me", "bump")
    def on_throw(self): self.app.play("arcade", "throw")

    def on_ball(self, x, y):
        self.app.play("me", "flying", y, side=self.side((x, y)))

    def on_loose(self, x, y):
        self.app.play("me", "loose", y, side=self.side((x, y)))

    def on_caught(self, x, y):
        self.app.play("arcade", "catch")
        self.quiet_note("The pass is caught.")

    on_rebound = on_caught

    def on_shoot(self, worth): self.app.play("arcade", "shot")

    def on_blocked(self):
        self.app.play("arcade", "blocked")
        self.quiet_note("Blocked!")

    def on_missed(self):
        self.app.play("arcade", "rim")
        self.quiet_note("Missed.")

    def on_second(self, left):
        if left <= 5:
            self.app.play("me", "hurry")

    def on_basket(self, team, worth):
        self.app.play("arcade", "fanfare", worth)
        self.after = 1.4 if worth == 2 else 2.8
        self.note(f"{worth} points for {self.name(team)}. "
                  f"{self.scores_text()}")

    def on_foul(self, throws):
        if self.after < 1:
            self.app.play("arcade", "whistle", 1)
            self.after = 0.5
        how = "one free throw" if throws == 1 else "two free throws"
        self.note(f"A foul: {how} for {self.name(self.game.team)}."
                  + (" Press Space." if self.mine else ""))

    def on_free_throw(self, good, left):
        self.app.play("arcade", "free_throw" if good else "rim")
        self.after = 0.6
        text = f"{'Good' if good else 'Missed'}. {self.scores_text()}"
        if left:
            text += " One more."
        if self.game.moving:
            self.quiet_note(text)
        else:
            self.note(text)

    def on_turnover(self, why):
        self.app.play("arcade", "whistle", 3 if why == "3 seconds" else 2)
        self.after = 1.3 if why == "3 seconds" else 0.9
        self.note(REASONS[why])

    def show_events(self):
        super().show_events()
        # The next side chooses its defense before the ball comes in.
        if self.game.state == CHOOSE and not self.asked:
            self.asked = True
            self.notes.append(self.what_to_do())
        elif self.game.state != CHOOSE:
            self.asked = False

    asked = True                         # the first words asked already

    def tell_notes(self):
        if self.game.state == CHOOSE and not self.asked:
            return                       # the question comes with them
        super().tell_notes()

    def on_quarter_over(self, quarter):
        self.app.play("arcade", "two_buzzers" if quarter >= 4 else "buzzer")
        self.after = 1.2
        words = "Half time." if quarter == 2 else "A tie. Overtime!" \
            if quarter >= 4 else f"The end of quarter {quarter}."
        self.note(f"{words} {self.scores_text()}")

    def on_game_over(self):
        self.app.play("arcade", "buzzer", 1.6)
        self.after = 1.8
        self.note(f"The game is over. {self.result_text()}"
                  + self.keep_win())

    # ---- words -----------------------------------------------------------
    def ready_text(self):
        return f"{self.app.line}. {self.what_to_do()}"

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return self.over_text()
        if g.state == CHOOSE:
            who = "" if self.alone else f"{self.name(1 - g.team)}: "
            return who + ("Choose" if not who else "choose") + \
                " your defense. 1 is man to man, 2 zone, 3 press."
        if not self.mine:
            return "The computer has the ball."
        who = "" if self.alone else f"{self.name(g.team)}: "
        text = {READY: "start with an arrow.",
                FOUL: "press Space for the free throw.",
                LIVE: "T passes, and Space shoots.",
                LOOSE: "run to the ball!",
                PASS: "the ball is in the air.",
                SHOT: "the ball is in the air."}[g.state]
        return who + (text if who else text[0].upper() + text[1:])

    def time_text(self):
        g = self.game
        name = f"Quarter {g.quarter}" if g.quarter < 5 else \
            f"Overtime {g.quarter - 4}"
        return f"{name}, {plural(int(g.clock + 0.999), 'minute')} left. " \
               f"{plural(int(g.shot_clock + 0.999), 'second')} to shoot."

    @staticmethod
    def spot(place):
        return f"column {place[0] + 1}, row {place[1] + 1}"

    def my_text(self):
        g = self.game
        worth = f"A shot is worth {g.points}." if g.points else \
            "No shot goes in from here."
        if g.open_shot:
            worth += " The way is clear."
        return f"{'You are' if self.mine else 'The ball is'} in " \
               f"{self.spot(g.at)}. {worth}"

    def mate_text(self):
        g = self.game
        way = line(g.at, g.mate)
        text = f"Your team-mate is in {self.spot(g.mate)}, "
        return text + ("and a pass is open." if g.open_pass else
                       "but a defender is on the way." if way
                       else "but not on a straight line with you.")

    def where_text(self):
        spots = "; ".join(self.spot(d) for d in sorted(self.game.defense))
        return f"Defenders: {spots}."

    def score_line(self):
        return f"{self.scores_text()}   {self.time_text()}"

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.at, g.mate, tuple(g.defense),
                g.ball, int(g.shot_clock), g.ticks // 15)

    def draw(self, panel, surface):
        panel.handheld(surface, self.game, self.names_shown())

    def names_shown(self):
        return ("YOU", "COMPUTER") if self.alone else ("HOME", "VISITOR")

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
            ("The way to the basket is clear: shoot", "me", "shot_open", (),
             0),
            ("The ball lies free in row 4", "guide", "loose", (3,), 0),
            ("The edge of the court", "me", "edge", (), 0),
            ("Somebody is in the way", "me", "bump", (), 0),
            ("Hurry: five seconds or less", "me", "hurry", (), 0),
            ("A pass", "arcade", "throw", (), 0),
            ("The pass is caught", "arcade", "catch", (), 0),
            ("A shot", "arcade", "shot", (), 0),
            ("The shot is blocked", "arcade", "blocked", (), 0),
            ("Missed", "arcade", "rim", (), 0),
            ("Two points", "arcade", "fanfare", (2,), 0),
            ("Three points", "arcade", "fanfare", (3,), 0),
            ("A free throw goes in", "arcade", "free_throw", (), 0),
            ("One whistle: a foul", "arcade", "whistle", (1,), 0),
            ("Two whistles: the other side gets the ball", "arcade",
             "whistle", (2,), 0),
            ("Three whistles: three seconds in the key", "arcade",
             "whistle", (3,), 0),
            ("The end of a quarter", "arcade", "buzzer", (), 0),
            ("Two buzzers: overtime", "arcade", "two_buzzers", (), 0)]

    def try_out(self):
        g = self.game
        g.robots = ()
        g.possession(0)
        g.set_defense(ZONE)
        g.start()
