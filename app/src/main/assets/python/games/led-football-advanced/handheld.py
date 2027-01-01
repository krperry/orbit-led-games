"""Keys, words and sounds of the Football 2 handheld."""
import pygame

from classic import (CATCH, DEAD, KICKOFF, LANES, LIVE, OVER, PASS, SET,
                     SWEEP, Football)
from fields import ARROWS, FieldPlay
from players import ACT

THROW = (pygame.K_t, pygame.K_p)        # T: the left hand is free for it
SPEED, HEAR = "Speed", "Lanes to hear"
ALL_LANES, MY_LANE = "all three", "only mine"
DOWNS = ("First", "Second", "Third", "Fourth")
LANE_NAMES = ("bottom", "middle", "top")


def down_words(game, yards) -> str:
    go = "goal to go" if yards is None else f"{yards} to go"
    return f"{DOWNS[game.down - 1]} down, {go}"


class Gridiron(FieldPlay):
    """What the original and the new games share."""

    def place_words(self) -> str:
        team, yard = self.game.side_and_yard
        if yard == 50:
            return "at midfield"
        return f"on {self.owner(team)} {yard} yard line"

    def gain_words(self, gain: int) -> str:
        if gain == 0:
            return "No gain."
        yards = "yard" if abs(gain) == 1 else "yards"
        return f"{'Gain' if gain > 0 else 'Loss'} of {abs(gain)} {yards}."

    def ball_words(self) -> str:
        """Who has the ball now, where, and which way he runs."""
        side = "right" if self.game.team == 0 else "left"
        way = f" Run to the {side}." if self.mine else ""
        who = self.name(self.game.team)
        verb = "have" if who == "you" else "has"
        return f"{who[0].upper()}{who[1:]} {verb} the ball " \
               f"{self.place_words()}.{way}"

    def scored(self, team: int, points: int, what: str) -> str:
        self.app.play("arcade", "two_tones" if points == 2 else "fanfare")
        self.after = 1.4
        return f"{what} for {self.name(team)}! {self.scores_text()}"

    def names_shown(self):
        return ("YOU", "COMPUTER") if self.alone else ("HOME", "VISITOR")

    def finish(self) -> None:
        a, b = self.game.scores
        self.app.play("me", "lose" if self.alone and b > a else "win")
        self.after = 1.1
        self.note(f"The game is over. {self.result_text()}"
                  + self.keep_win())


class PlayOriginal(Gridiron):
    TOPIC, RECORD = "The original game", "original"
    HINT = ("Arrows: run   T: throw   K: kick   S: status   C: score   "
            "Space: the next thing to do   F1: help")
    HELP = [
        "This plays like Mattel's Football 2 of 1978. You have ten yards of "
        "the field in front of you, with three lanes. Home runs to the "
        "right and Visitor to the left. When you run off the end, the next "
        "ten yards come.",
        "Every play begins with S or C. S tells the down, the yards to go "
        "and the place. C tells the score and the time. Both bring the "
        "teams to the line. Then any arrow starts the play. One press is "
        "one yard, or one lane.",
        "Five defenders come for you. Three stand in front of you, one in "
        "each lane. Lead them to one side, and run where the lane is "
        "clear. You may also run back. You have four downs to go ten "
        "yards.",
        "To pass, step back and wait. When the receiver is in your lane, "
        "and no defender past the line is between you, press T. If a "
        "defender is there, he takes the ball. If the receiver is in "
        "another lane, the pass is incomplete. After the catch you run "
        "with the receiver.",
        "K before the play starts is a punt. For a field goal, first step "
        "back two yards, then press K. Its length is chance: from the 10 "
        "yard line it nearly always goes in, and from the 45 almost never. "
        "If it misses, the other side starts at its 20.",
        "A touchdown is worth 7 points, a field goal 3, and a safety 2, "
        "when you are caught behind your own goal line. There are four "
        "quarters of 15 minutes. Each minute takes 10 seconds, and the clock "
        "runs only while the ball is in play.",
        "For blind players: a beep is a defender in your lane, high when he "
        "is near. Two short ones that go up or down are the lanes above and "
        "below. A low click means that your lane is clear. A bell is the "
        "receiver: it bends up or down to his lane. Two quick bells mean "
        "that a pass will be caught.",
        "The original was made for two players who hand it over, and the "
        "machine always defends. You can play like that, or let the "
        "computer play Visitor."]
    KEYS = [("Arrows", "Run one yard, or change the lane"),
            ("T", "Throw a pass"),
            ("K", "Kick off, punt, or kick a field goal"),
            ("S", "Status: down, yards to go and place. It also brings the "
                  "teams to the line."),
            ("C", "Score and time. It also brings the teams to the line."),
            ("Space or Enter", "The next thing to do: line up, kick off, "
                               "or pass"),
            ("D", "Where the defenders and the receiver are")]
    clear_said = False
    lane = -1

    def setup(self):
        self.game = Football(self.app.chosen[SPEED], self.robots, self.seed)

    # ---- keys ------------------------------------------------------------
    def questions(self):
        return {pygame.K_s: self.status, pygame.K_c: self.score_and_time,
                pygame.K_d: self.where_text}

    def status(self):
        g = self.game
        self.line_up()
        if g.next == KICKOFF and g.state in (DEAD, KICKOFF):
            return self.what_to_do()
        return f"{down_words(g, g.to_go)}, {self.place_words()}."

    def score_and_time(self):
        self.line_up()
        return f"{self.scores_text()} {self.time_text()}"

    def line_up(self):
        if self.mine:
            self.game.set_up()

    def time_text(self):
        g = self.game
        minutes = int(g.clock * 10) / 10
        return f"Quarter {g.quarter}, {minutes:g} minutes left."

    def press(self, key):
        g = self.game
        if not self.mine:
            if key in ACT or key in ARROWS:
                self.app.play("menu", "not_now")
            return
        if key in ACT:
            if g.state == DEAD:
                self.say(self.status())
                return
            key = pygame.K_k if g.state == KICKOFF else pygame.K_t
        if key in ARROWS:
            if g.state in (KICKOFF, DEAD):
                self.say(self.what_to_do())
                return
            if g.state in (SET, CATCH):
                self.app.be_quiet()
            x, y = ARROWS[key]
            way = 1 if g.team == 0 else -1
            if x:
                g.run(x * way)
            elif y:
                g.run(0, y)
        elif key in THROW:
            g.throw()
        elif key == pygame.K_k:
            if g.state in (KICKOFF, SET):
                self.app.be_quiet()
            g.kick()

    # ---- the guide -------------------------------------------------------
    def side(self, column):
        """Where a column is, from the left ear to the right one."""
        place = (column - 4.5) / 1.6
        return place if self.game.team == 0 else -place

    def scene(self):
        g = self.game
        if g.state != LIVE or not self.mine:
            return []
        found, lane = [], g.at[1]
        far = g.ahead(lane)
        found.append(("guide", "clear", (), 0) if far is None else
                     ("guide", "defender", (far,), 0))
        if self.app.chosen[HEAR] == ALL_LANES:
            for other, above in ((lane + 1, True), (lane - 1, False)):
                far = g.ahead(other) if 0 <= other < LANES else None
                if far is not None and far < 6:
                    found.append(("guide", "beside", (far, above), 0))
        if g.receiver and g.can_pass:
            found.append(("guide", "receiver", (g.receiver[1] - lane,),
                          self.side(g.receiver[0])))
        return found

    def listen(self, seconds):
        super().listen(seconds)
        g = self.game
        if g.state == CATCH and self.mine:
            self.beat -= seconds
            if self.beat <= 0:
                self.beat = 0.4
                self.app.play("me", "ready")
        now = self.mine and g.open
        if now and not self.clear_said:
            self.app.play("me", "open_pass")
        self.clear_said = now

    # ---- what happened ---------------------------------------------------
    def on_step(self, x, lane):
        self.app.play("me", "step", lane, side=self.side(x))

    def on_edge(self): self.app.play("me", "edge")
    def on_tick(self): self.app.play("clock", "tick")
    def on_ten_yards(self): self.app.play("arcade", "first_down")
    def on_buzzer(self): self.app.play("arcade", "buzzer")
    def on_throw(self): self.app.play("arcade", "throw")

    def on_ball(self, x, lane):
        self.app.play("me", "flying", x, side=self.side(x))

    def on_caught(self, x, lane):
        self.app.play("arcade", "catch")
        self.quiet_note("The pass is caught.")

    def on_no_pass(self, too_early):
        self.app.play("me", "edge")
        self.quiet_note("Start the play with an arrow first." if too_early
                        else "You can only pass from behind the line.")

    def on_no_kick(self):
        self.app.play("me", "edge")
        self.quiet_note("Step back two yards behind the line to kick.")

    def on_kick(self, kind):
        self.app.play("arcade", "charge" if kind == "kickoff" else "boot")
        self.quiet_note({"kickoff": "Kickoff.", "punt": "A punt.",
                         "field goal": "A try for a field goal."}[kind])

    def on_caught_kick(self, length):
        self.app.play("arcade", "ball_in_play")
        self.after = 0.4
        run = " Run!" if self.mine else ""
        self.note(f"A kick of {length} yards. {self.ball_words()}{run}",
                  needed=self.mine)

    def on_touchback(self):
        self.app.play("arcade", "whistle", 2)
        self.after = 0.9
        self.note(f"Into the end zone. {self.ball_words()}")

    def on_tackled(self, gain, result):
        lost = result == "turnover"
        self.app.play("arcade", "whistle", 2 if lost else 1)
        self.after = 0.9 if lost else 0.45
        if result == "return":
            text = f"Tackled. {self.ball_words()}"
        else:
            text = f"Tackled. {self.gain_words(gain)} " + (
                f"No more downs. {self.ball_words()}" if lost
                else self.next_words())
        self.note(text)

    def next_words(self):
        g = self.game
        return f"{down_words(g, g.to_go)}, {self.place_words()}."

    def on_incomplete(self, result):
        self.app.play("arcade", "whistle", 1)
        self.after = 0.45
        self.note("Incomplete. " + (
            f"No more downs. {self.ball_words()}" if result == "turnover"
            else self.next_words()))

    def on_intercepted(self):
        self.app.play("arcade", "whistle", 2)
        self.after = 0.9
        self.note(f"Intercepted! {self.ball_words()}")

    def on_touchdown(self, team):
        self.note(self.scored(team, 7, "Touchdown"))

    def on_field_goal(self, team):
        self.note(self.scored(team, 3, "A field goal"))

    def on_safety(self, team):
        self.note(self.scored(team, 2, "A safety"))

    def on_missed_goal(self):
        self.app.play("arcade", "whistle", 2)
        self.after = 0.9
        self.note(f"Too short. {self.ball_words()}")

    def on_quarter_over(self, quarter):
        words = "Half time." if quarter == 2 else \
            f"The end of quarter {quarter}."
        self.after = max(self.after, 0.9)
        self.note(f"{words} {self.scores_text()}")

    def on_game_over(self): self.finish()

    # ---- words -----------------------------------------------------------
    def ready_text(self):
        return f"{self.app.line}. {self.what_to_do()}"

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return self.over_text()
        if not self.mine:
            return "The computer has the ball."
        side = "Right" if g.team == 0 else "Left"
        who = "" if self.alone else f"{self.name(g.team)}: "
        text = {
            KICKOFF: "press K to kick off.",
            DEAD: "press S for the next play."
                  if g.next != KICKOFF else "press S for the kickoff.",
            SET: f"start with an arrow. {side} is forward.",
            CATCH: f"run with {side} Arrow!",
            LIVE: "run, or press T to throw." if g.can_pass else "run!",
            PASS: "the ball is in the air.",
            SWEEP: "the ball is in the air."}[g.state]
        return who + (text if who else text[0].upper() + text[1:])

    def where_text(self):
        g = self.game
        if g.state not in (SET, LIVE):
            return "The ball is not in play."
        words = []
        for lane in range(LANES - 1, -1, -1):
            far = g.ahead(lane)
            words.append(f"{LANE_NAMES[lane]} lane " + (
                "clear" if far is None else "a defender beside you"
                if far == 0 else f"{far} ahead"))
        text = f"You are in the {LANE_NAMES[g.at[1]]} lane. " \
            + ", ".join(words).capitalize() + "."
        if g.receiver:
            text += f" The receiver is in the {LANE_NAMES[g.receiver[1]]} " \
                    "lane."
        return text

    def score_line(self):
        g = self.game
        return (f"{self.scores_text()}   {self.time_text()}   "
                f"{down_words(g, g.to_go)}")

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.at, tuple(g.defense), g.receiver,
                getattr(g, "flight", 0), g.ticks // 8 if g.moving else 0)

    def draw(self, panel, surface):
        panel.handheld(surface, self.game, self.names_shown())

    @classmethod
    def learn_items(cls):
        return [
            ("Your step in the bottom lane", "me", "step", (0,), 0),
            ("Your step in the middle lane", "me", "step", (1,), 0),
            ("Your step in the top lane", "me", "step", (2,), 0),
            ("A defender right in front of you", "guide", "defender", (1,),
             0),
            ("A defender 3 yards ahead", "guide", "defender", (3,), 0),
            ("A defender 6 yards ahead", "guide", "defender", (6,), 0),
            ("Your lane is clear", "guide", "clear", (), 0),
            ("A defender near in the lane above", "guide", "beside",
             (1, True), 0),
            ("A defender near in the lane below", "guide", "beside",
             (1, False), 0),
            ("The receiver is in your lane", "guide", "receiver", (0,), 0),
            ("The receiver is in the lane above", "guide", "receiver", (1,),
             0),
            ("The receiver is in the lane below", "guide", "receiver",
             (-1,), 0),
            ("The pass is open: throw", "me", "open_pass", (), 0),
            ("You have the kicked ball: run", "me", "ready", (), 0),
            ("The edge of the field", "me", "edge", (), 0),
            ("Kickoff", "arcade", "charge", (), 0),
            ("A kick", "arcade", "boot", (), 0),
            ("The kick is caught", "arcade", "ball_in_play", (), 0),
            ("A pass", "arcade", "throw", (), 0),
            ("The pass is caught", "arcade", "catch", (), 0),
            ("Tackled, or an incomplete pass", "arcade", "whistle", (1,), 0),
            ("The other side gets the ball", "arcade", "whistle", (2,), 0),
            ("First down", "arcade", "first_down", (), 0),
            ("Touchdown or field goal", "arcade", "fanfare", (), 0),
            ("Safety", "arcade", "two_tones", (), 0),
            ("The end of a quarter", "arcade", "buzzer", (), 0)]

    def try_out(self):
        g = self.game
        g.possession(0, 30)
        g.state = DEAD
        g.set_up()
        g.run(0, 1)
