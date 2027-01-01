"""Keys, words and sounds of the new games: plays, receivers, coverage."""
import pygame

from fields import ARROWS, LETTERS, add
from game import (HUDDLE, LIVE, LONG, METER, OVER, PASS, RUN, SET, SHORT,
                  YOU, Gridiron as Rules)
from handheld import THROW, Gridiron, down_words
from players import ACT, LEVEL_OPTION
from shell import plural

LENGTH = "Quarter"
LENGTHS = {"30 seconds": 30.0, "1 minute": 60.0, "2 minutes": 120.0}
OPTIONS = {**LEVEL_OPTION, LENGTH: (tuple(LENGTHS), "1 minute")}
CHOICES = {pygame.K_1: RUN, pygame.K_2: SHORT, pygame.K_3: LONG,
           pygame.K_KP1: RUN, pygame.K_KP2: SHORT, pygame.K_KP3: LONG}
MEN = ("top receiver", "bottom receiver")


class PlayAdvanced(Gridiron):
    TOPIC = "The new games"
    HINT = ("1, 2, 3: choose a play   Space: snap, pass   Tab: receiver   "
            "Arrows: run   K: kick   F: routes   F1: help")
    HELP = [
        "In these games the field is 7 rows high, and you choose the play: "
        "1 is a run, 2 a short pass, and 3 a long pass. Space snaps the "
        "ball. Hold the arrows to run. Two arrows together run "
        "diagonally.",
        "Two receivers run their routes, one from the top and one from the "
        "bottom. A slant turns to the middle, and a hook stops after four "
        "steps. A streak goes straight on, and a post turns to the middle far "
        "away. F tells you the routes before the snap.",
        "Each receiver has a sound: a bell for the top one, and two short "
        "notes for the bottom one. Its height is the row. When a second, "
        "high note rings with it, he is open. Tab changes the receiver, "
        "and Space or T throws to him. G and B throw to the top and the "
        "bottom one at once.",
        "The ball flies to the place where the receiver will be. Each "
        "defender beside him may knock it down, or take it. You must throw "
        "from behind the line, and not more than 40 yards. Don't wait too "
        "long: after two and a half seconds the line breaks.",
        "Buzzes are the defenders near you: a plain one is in your row, and "
        "one that goes up or down is above or below you. Higher is nearer.",
        "When the computer has the ball you are the safety, the last "
        "defender. Hold the arrows to run to the one with the ball, and "
        "touch him. His sound comes from his side, and bends up or down to "
        "his row. Beside a receiver you can break up the pass.",
        "K kicks: a field goal when you are near enough, or else a punt. "
        "Notes rise: press K or Space at one with a bell in it. The meter "
        "has ten lights, and with the tenth the kick goes wide.",
        "You have four downs to go ten yards. A touchdown is worth 7, a "
        "field goal 3 and a safety 2. The clock runs only during plays.",
        "Full game has four quarters. In the two-minute drill you have 45 "
        "seconds of play for one touchdown from your 26 yard line. In "
        "overtime both sides start in turn 24 yards from the goal, until "
        "one is ahead.",
        "Two players: the one with the ball has the arrows. The other one "
        "is the safety, with W, A, S and D."]
    KEYS = [("1, 2 and 3", "Choose a run, a short pass or a long pass"),
            ("Space or Enter", "Snap the ball, throw, or stop the kick"),
            ("Arrows", "Run. Hold them."),
            ("Tab", "The other receiver"),
            ("T", "Throw to the receiver you chose"),
            ("G and B", "Throw to the top or bottom receiver"),
            ("K", "Kick, and stop the meter"),
            ("W, A, S and D", "Run as the safety, for two players"),
            ("S", "Score and time"),
            ("W, or Y for two players", "Down, yards to go and place"),
            ("F", "The receivers and their routes"),
            ("D", "Where the defenders are"),
            ("C", "Score and time, also for two players")]

    def setup(self, kind="game"):
        chosen = self.app.chosen
        self.kind = kind
        self.RECORD = {"game": "game", "drill": "drill",
                       "overtime": ""}.get(kind, "")
        self.game = Rules(kind, LENGTHS[chosen[LENGTH]], self.level,
                          self.robots, self.seed)

    @property
    def alone(self):
        return super().alone or self.how.get("kind") not in (
            None, "game", "overtime")

    # ---- keys ------------------------------------------------------------
    def questions(self):
        keys = {pygame.K_y: self.down_text, pygame.K_l: self.route_text,
                pygame.K_f: self.route_text,
                pygame.K_c: self.score_and_time}
        if self.alone:                   # or else they move the safety
            keys |= {pygame.K_s: self.score_and_time,
                     pygame.K_d: self.where_text,
                     pygame.K_w: self.down_text}
        return keys

    def score_and_time(self):
        g = self.game
        if g.practice:
            return f"{g.good} good of {g.tried}."
        return f"{self.scores_text()} {self.time_text()}"

    def time_text(self):
        g = self.game
        if g.practice:
            return ""
        if g.kind == "overtime":
            return f"Overtime, round {g.rounds // 2 + 1}."
        left = plural(int(g.clock + 0.999), "second")
        return f"{left} left." if g.kind == "drill" else \
            f"Quarter {g.quarter}, {left} left."

    def down_text(self):
        g = self.game
        return f"{down_words(g, g.to_go)}, {self.place_words()}."

    def way(self, team, keys):
        """The held keys, turned to the way that the offense goes."""
        x, y = add([keys[k] for k in self.held if k in keys])
        return (x if self.game.team == 0 else -x), y

    def move(self):
        g = self.game
        for team in (0, 1):
            offense = team == g.team
            if team in self.robots or self.alone and team:
                continue
            keys = ARROWS if offense or self.alone else LETTERS
            g.hold(team, self.way(team, keys))

    def press(self, key):
        g = self.game
        if key in CHOICES and g.state in (HUDDLE, SET):
            if self.mine:
                g.call(CHOICES[key])
            return
        if key in ARROWS or key in LETTERS and not self.alone:
            self.held[key] = ARROWS.get(key) or LETTERS[key]
            if g.state == HUDDLE and self.mine and key in ARROWS:
                self.say(self.what_to_do())
            self.move()
        elif not self.mine:
            if key in ACT:
                self.app.play("menu", "not_now")
        elif key == pygame.K_k or key in ACT and g.state == METER:
            self.app.be_quiet()
            if g.practice:
                self.app.play("menu", "not_now")
            g.kick()
        elif key == pygame.K_TAB:
            g.choose()
        elif key in (pygame.K_g, pygame.K_b):
            g.throw(0 if key == pygame.K_g else 1)
        elif key in ACT and g.state == HUDDLE:
            g.call(g.play)
        elif key in ACT and g.state == SET:
            self.app.be_quiet()
            g.snap()
        elif key in ACT or key in THROW:
            g.throw()

    def release(self, key):
        super().release(key)
        self.move()

    def let_go(self):
        super().let_go()
        for team in (0, 1):
            self.game.ways[team] = (0, 0)

    # ---- the guide -------------------------------------------------------
    def side(self, x, center=None):
        """Left or right: of the picture, or of a player."""
        g = self.game
        middle = g.spot + 4 if center is None else center
        place = max(-3, min(3, (x - middle) / (2.4 if center is None
                                               else 2)))
        return place if g.team == 0 else -place

    def scene(self):
        g = self.game
        if g.state != LIVE:
            return []
        if self.mine:
            found = []
            if g.can_pass:
                found += [("guide", "target", (i, g.receivers[i][1],
                                               g.free(i)),
                           self.side(g.receivers[i][0], g.holder[0]))
                          for i in (g.chosen, 1 - g.chosen)]
            return found + self.chasers()
        me, ball = g.defense[YOU], g.holder
        bend = (ball[1] > me[1]) - (ball[1] < me[1])
        return [("guide", "runner", (bend, g.far(me, ball) <= 2),
                 self.side(ball[0], me[0])), ("", "", (), 0)]

    def chasers(self):
        """The two nearest defenders."""
        g = self.game
        x, y = g.holder
        near = sorted((d for d in g.defense if d[0] >= x - 2),
                      key=lambda d: (g.far(d, g.holder), abs(d[1] - y)))
        return [("guide", "chaser", (g.far(d, g.holder), (d[1] > y)
                                     - (d[1] < y)), self.side(d[0], x))
                for d in near[:2] if g.far(d, g.holder) <= 6]

    # ---- what happened ---------------------------------------------------
    def on_called(self, play):
        g = self.game
        self.app.play("arcade", "snap")
        self.after = 0.2
        if self.mine:
            self.note(f"{play.capitalize()}. "
                      + ("" if play == RUN else self.route_text() + " ")
                      + "Space to snap.", log=False,
                      short=f"{play.capitalize()}.")
        elif not g.practice or g.tried == 0:
            self.note("The computer comes to the line. You are the safety.",
                      log=False, short="Ready.")

    def on_snap(self): self.app.play("arcade", "snap")

    def on_step(self, x, y):
        if self.mine:
            self.app.play("me", "stride", y, side=self.side(x))

    def on_defender_step(self, x, y):
        self.app.play("me", "own_step", y, side=self.side(x))

    def on_edge(self): self.app.play("me", "edge")
    def on_tick(self): self.app.play("clock", "tick")
    def on_buzzer(self): self.app.play("arcade", "buzzer")
    def on_first_down_line(self): self.app.play("arcade", "first_down")
    def on_boot(self): self.app.play("arcade", "boot")

    def on_meter(self, light):
        if self.mine:
            self.app.play("me", "meter", light, self.game.good_light(light))

    def on_chosen(self, i):
        g = self.game
        self.app.play("me", "target", i, g.receivers[i][1], False)
        self.quiet_note(f"The {MEN[i]}.")
        if g.state == SET:
            self.say(f"The {MEN[i]}, {g.routes[i]}.")

    def on_throw(self, i):
        self.app.play("arcade", "throw")
        self.quiet_note(f"A pass to the {MEN[i]}.")

    def on_ball(self, x, y):
        self.app.play("me", "stride", max(0, min(6, y)),
                      side=self.side(x))

    def on_caught(self, x, y):
        self.app.play("arcade", "catch")
        self.quiet_note("The pass is caught.")

    def on_no_pass(self):
        self.app.play("me", "edge")
        self.quiet_note("You can only pass from behind the line, and once.")

    def on_tackled(self, gain, result, sacked):
        lost = result == "turnover"
        self.app.play("arcade", "whistle", 2 if lost else 1)
        self.after = 0.9 if lost else 0.45
        first = "Sacked." if sacked else "Tackled."
        self.note(f"{first} {self.gain_words(gain)} "
                  + self.next_words(result))

    def next_words(self, result):
        if self.game.state == OVER:
            return ""
        if result == "turnover":
            return f"No more downs. {self.ball_words()}"
        return self.down_text()

    def on_incomplete(self, why, result):
        self.app.play("arcade", "whistle", 1)
        self.after = 0.45
        self.note(f"Incomplete, {why}. {self.next_words(result)}")

    def on_intercepted(self):
        self.app.play("arcade", "whistle", 2)
        self.after = 0.9
        self.note(f"Intercepted! {self.changed()}")

    def changed(self):
        return "" if self.game.state == OVER else self.ball_words()

    def on_touchdown(self, team):
        self.note(f"{self.scored(team, 7, 'Touchdown')} {self.changed()}")

    def on_field_goal(self, team):
        self.note(f"{self.scored(team, 3, 'A field goal')} "
                  f"{self.changed()}")

    def on_safety(self, team):
        self.note(f"{self.scored(team, 2, 'A safety')} {self.changed()}")

    def on_missed_goal(self, why):
        self.app.play("arcade", "whistle", 2)
        self.after = 0.9
        self.note(f"The kick is {why}. {self.changed()}")

    def on_punt(self, length, touchback):
        self.after = 0.4
        self.note(f"A punt of {length} yards"
                  + (", into the end zone" if touchback else "")
                  + f". {self.changed()}")

    def on_try(self, why):
        g = self.game
        good = why == "caught"
        self.app.play("arcade", *(("catch",) if good else ("whistle", 1)))
        self.after = 0.4
        self.note(f"{why.capitalize()}. {g.good} of {g.tried}.")

    def on_quarter_over(self, quarter):
        words = "Half time." if quarter == 2 else \
            f"The end of quarter {quarter}."
        self.note(f"{words} {self.scores_text()} {self.ball_words()}")

    def on_practice_over(self):
        self.app.play("me", "win")
        self.after = 1.0
        good = self.game.good
        self.note({"defending": f"You stopped {good} of 10 passes."}.get(
            self.kind, f"{good} of 10 passes were caught."))

    def on_game_over(self):
        g = self.game
        if g.kind != "drill":
            self.finish()
            return
        won = g.scores[0] >= 7
        self.app.play("me", "win" if won else "lose")
        self.after = 1.2
        left = int(g.clock)
        self.note(f"You did it, with {plural(left, 'second')} left!"
                  + self.keep(left) if won
                  else "The drill is over, without a touchdown.")

    # ---- words -----------------------------------------------------------
    def ready_text(self):
        g = self.game
        return f"{self.app.line}. {self.ball_words()} {self.what_to_do()}" \
            if not g.practice else f"{self.app.line}. {self.what_to_do()}"

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return self.over_text()
        if not self.mine:
            return "You are the safety. Hold the arrows to run to the ball."
        who = "" if self.alone else f"{self.name(g.team)}: "
        text = {
            HUDDLE: "press 1 to run, 2 for a short pass or 3 for a long "
                    "one." if not g.practice
                    else "press 2 for a short pass or 3 for a long one.",
            SET: "Space snaps the ball.",
            PASS: "the ball is in the air.",
            METER: "press Space at a note with a bell.",
            LIVE: "Space throws, and Tab changes the receiver."
                  if g.can_pass else "run!"}[g.state]
        return who + (text if who else text[0].upper() + text[1:])

    def route_text(self):
        g = self.game
        if g.state in (HUDDLE, METER) or not g.routes:
            return "Choose a play first."
        if g.play == RUN:
            return "The receivers block for you."
        return f"The top receiver runs a {g.routes[0]}, the bottom one a " \
               f"{g.routes[1]}."

    def where_text(self):
        g = self.game
        if g.state not in (SET, LIVE):
            return "The ball is not in play."
        x, y = g.holder if self.mine else g.defense[YOU]
        text = f"You are in row {y + 1}. "
        if not self.mine:
            bx, by = g.holder
            return text + f"The ball is in row {by + 1}, " \
                f"{plural(abs(bx - x), 'step')} away."
        near = sorted(g.defense, key=lambda d: g.far(d, g.holder))[:3]
        words = [f"row {d[1] + 1}, " + (
            "beside you" if d[0] == x else
            f"{plural(abs(d[0] - x), 'step')} "
            + ("ahead" if d[0] > x else "behind")) for d in near]
        return text + ("Defenders: " + "; ".join(words) + "." if words
                       else "There are no defenders.")

    def score_line(self):
        g = self.game
        if g.practice:
            return self.score_and_time()
        return (f"{self.scores_text()}   {self.time_text()}   "
                f"{self.down_text()}")

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.holder, tuple(g.defense),
                tuple(g.receivers), g.chosen, g.light,
                getattr(g, "air", 0))

    def draw(self, panel, surface):
        panel.field(surface, self.game, self.names_shown(), self.mine)

    @classmethod
    def learn_items(cls):
        return [
            ("The top receiver, in the middle row", "guide", "target",
             (0, 3, False), 0),
            ("The top receiver, open", "guide", "target", (0, 3, True), 0),
            ("The top receiver, in the top row", "guide", "target",
             (0, 6, False), 0),
            ("The bottom receiver, in the middle row", "guide", "target",
             (1, 3, False), 0),
            ("The bottom receiver, open", "guide", "target", (1, 3, True),
             0),
            ("The bottom receiver, in the bottom row", "guide", "target",
             (1, 0, False), 0),
            ("Your step in the bottom row", "me", "stride", (0,), 0),
            ("Your step in the middle row", "me", "stride", (3,), 0),
            ("Your step in the top row", "me", "stride", (6,), 0),
            ("A defender right beside you, in your row", "guide", "chaser",
             (1, 0), 0),
            ("A defender 3 steps away, in your row", "guide", "chaser",
             (3, 0), 0),
            ("A defender above you", "guide", "chaser", (1, 1), 0),
            ("A defender below you", "guide", "chaser", (1, -1), 0),
            ("You defend: the ball is in your row", "guide", "runner",
             (0, False), 0),
            ("You defend: the ball is above you", "guide", "runner",
             (1, False), 0),
            ("You defend: the ball is below you", "guide", "runner",
             (-1, False), 0),
            ("You defend: the ball is near", "guide", "runner", (0, True),
             0),
            ("The kick meter", "me", "meter", (4, False), 0),
            ("The kick meter, a good light", "me", "meter", (7, True), 0),
            ("The edge of the field", "me", "edge", (), 0),
            ("The snap", "arcade", "snap", (), 0),
            ("A pass", "arcade", "throw", (), 0),
            ("The pass is caught", "arcade", "catch", (), 0),
            ("Tackled, or an incomplete pass", "arcade", "whistle", (1,), 0),
            ("The other side gets the ball", "arcade", "whistle", (2,), 0),
            ("First down", "arcade", "first_down", (), 0),
            ("Touchdown or field goal", "arcade", "fanfare", (), 0)]

    def try_out(self):
        g = self.game
        g.robots = tuple(r for r in g.robots if r)
        g.call(SHORT)
        g.snap()
