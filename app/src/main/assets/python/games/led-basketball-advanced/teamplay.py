"""Keys, words and sounds that the new games with teams share.

This file is the same in all games that have it. plays.py adds what is
special about its sport.
"""
import pygame

from fields import ARROWS, LETTERS, FieldPlay, add
from players import ACT
from shell import plural
from team import LIVE, LOOSE, METER, OVER, PASS, READY, SHOT, far

TEAM_KEYS = [
    ("Arrows", "Run. Hold them, and two together for a diagonal."),
    ("Space or Enter", "Start. Hold it for a shot, and let go. On defense: "
                       "reach for the ball."),
    ("T", "Pass"),
    ("Tab", "The other team-mate. On defense: another defender."),
    ("W, A, S and D", "Run on defense, for two players"),
    ("F and Q", "Reach for the ball, and another defender, for two "
                "players"),
    ("S, or V for two players", "Score and time"),
    ("D", "Where the defenders are"),
    ("W, or L for two players", "Where you and the ball are"),
    ("B", "Where your team-mates are, and who is open")]

THROW = pygame.K_t, pygame.K_p          # T: the left hand is free for it


class TeamPlay(FieldPlay):
    SPORT = "court"
    open_said = False
    TWO_PLAYERS: tuple = ()              # the kinds that two can play

    @property
    def alone(self):
        return super().alone or \
            self.how.get("kind") not in self.TWO_PLAYERS

    # ---- places, as the picture shows them ---------------------------------
    def shown(self, place):
        """A place of the rules, turned for the side that attacks."""
        return place

    def turned(self, way):
        return way

    def side(self, place, center=None):
        """How far left or right: of the field, or of a player."""
        x = self.shown(place)[0]
        width = self.panel_columns()
        if center is None:
            return (x - (width - 1) / 2) * 6 / (width - 1)
        return max(-3.0, min(3.0, (x - self.shown(center)[0]) * 0.75))

    def panel_columns(self):
        return self.game.COLUMNS

    def height(self, place):
        return self.shown(place)[1]

    # ---- keys ----------------------------------------------------------------
    def questions(self):
        keys = {pygame.K_v: self.time_and_score, pygame.K_l: self.my_text,
                pygame.K_b: self.mates_text}
        if self.alone:                   # or else they move a defender
            keys |= {pygame.K_s: self.time_and_score,
                     pygame.K_w: self.my_text,
                     pygame.K_d: self.where_text}
        return keys

    def move(self):
        g = self.game
        for team in (0, 1):
            offense = team == g.team
            if team in self.robots or self.alone and team:
                continue
            keys = ARROWS if offense or self.alone else LETTERS
            g.hold(team, self.turned(add(
                [keys[k] for k in self.held if k in keys])))

    def press(self, key):
        g = self.game
        if key in ARROWS or key in LETTERS and not self.alone:
            self.held[key] = ARROWS.get(key) or LETTERS[key]
            if g.state == READY and self.mine and key in ARROWS:
                self.app.be_quiet()
                g.start()
            self.move()
        elif not self.mine:
            if key in ACT:
                g.try_steal(g.you)
            elif key == pygame.K_TAB:
                g.switch()
        elif key in ACT:
            if g.state == READY:
                self.app.be_quiet()
                g.start()
                self.move()
            else:
                self.aiming()
                g.press_shot()
        elif key in THROW:
            g.throw()
        elif key == pygame.K_TAB:
            g.choose()
        elif not self.alone and g.you_defend and key == pygame.K_f:
            g.try_steal(g.you)
        elif not self.alone and g.you_defend and key == pygame.K_q:
            g.switch()
        else:
            self.other_key(key)

    def other_key(self, key): ...
    def aiming(self): ...

    def release(self, key):
        super().release(key)
        if key in ACT and self.mine:
            self.game.release()
        self.move()

    def let_go(self):
        super().let_go()
        for team in (0, 1):
            self.game.ways[team] = (0, 0)

    # ---- the guide -----------------------------------------------------------
    def scene(self):
        g = self.game
        if g.state == LOOSE:
            return [("guide", "loose", (self.height(g.ball),),
                     self.side(g.ball, g.at if self.mine
                               else g.defense[g.you])), ("", "", (), 0)]
        if g.state != LIVE:
            return []
        if self.mine:
            found = [self.mate_sound(i) for i in g.mates]
            near = sorted(g.defense, key=lambda d: (far(d, g.at), d))
            for d in near[:3]:
                found.append(self.defender_sound(d, g.at))
            return found
        if not g.defense:
            return []
        me = g.defense[g.you]
        rise = self.height(g.at) - self.height(me)
        return [("guide", "runner", ((rise > 0) - (rise < 0),
                                     far(me, g.at) <= 1),
                 self.side(g.at, me)), ("", "", (), 0)]

    def mate_sound(self, i):
        g = self.game
        return ("guide", "mate", (1 if i == min(g.mates) else 2,
                                  self.height(g.attack[i]), self.free(i)),
                self.side(g.attack[i], g.at))

    def defender_sound(self, d, me):
        rise = self.height(d) - self.height(me)
        name = "close_one" if far(d, me) <= 1 else "defender"
        if name == "close_one":
            rise = (rise > 0) - (rise < 0)
        return "guide", name, (max(-4, min(4, rise)),), self.side(d, me)

    def free(self, i):
        return self.game.lane_open(i)

    def listen(self, seconds):
        super().listen(seconds)
        g = self.game
        now = self.mine and g.state == LIVE and self.good_shot()
        if now and not self.open_said:
            self.app.play("me", "shot_open")
        self.open_said = now

    def good_shot(self):
        return False

    # ---- what happened ---------------------------------------------------------
    def on_step(self, x, y):
        if self.mine:
            self.app.play("me", "step", self.height((x, y)),
                          self.good_place(), side=self.side((x, y)))

    def good_place(self):
        return False

    def on_defender_step(self, i):
        place = self.game.defense[i]
        self.app.play("me", "own_step", self.height(place),
                      side=self.side(place))

    def on_edge(self): self.app.play("me", "edge")
    def on_bump(self): self.app.play("me", "bump")
    def on_buzzer(self): self.app.play("arcade", "buzzer")
    def on_hurry(self): self.app.play("arcade", "hurry")

    def on_reach(self, i):
        if self.mine:
            self.app.play("me", "reach", side=self.side(
                self.game.defense[i], self.game.at))

    def on_slip(self, i): self.app.play("me", "slip")

    def on_chosen(self, i):
        g = self.game
        self.app.play("me", "mate", 1 if i == min(g.mates) else 2,
                      self.height(g.attack[i]), self.free(i),
                      side=self.side(g.attack[i], g.at))

    def on_switched(self, i):
        place = self.game.defense[i]
        self.app.play("me", "own_step", self.height(place),
                      side=self.side(place))

    def on_meter(self, light):
        if self.mine:
            self.app.play("me", "meter", light, self.good_light(light))

    def good_light(self, light):
        return False

    def on_throw(self, i):
        self.app.play("arcade", "throw")
        self.quiet_note("A pass.")

    def on_ball(self, x, y):
        self.app.play("me", "flying", self.height((x, y)),
                      side=self.side((x, y)))

    def on_caught(self, x, y):
        self.app.play("arcade", "catch")
        self.quiet_note("The pass is caught.")

    def on_loose(self, x, y):
        self.quiet_note("The ball is loose.")

    def on_rebound(self, x, y):
        self.app.play("arcade", "catch")
        self.quiet_note("The attack has the ball again.")

    def on_stolen(self): self.app.play("arcade", "lost")

    def on_screen(self):
        self.quiet_note("You call for a screen.")

    def turn_words(self):
        """Who has the ball now."""
        if self.game.state == OVER:
            return ""
        who = self.name(self.game.team)
        return "Your ball." if who == "you" else \
            f"{who[0].upper()}{who[1:]} has the ball."

    def on_game_over(self):
        a, b = self.game.scores
        self.app.play("me", "lose" if self.alone and b > a else "win")
        self.after = 1.1
        self.note(f"The game is over. {self.result_text()}"
                  + self.keep_win())

    # ---- words -------------------------------------------------------------------
    def score_text(self):
        g = self.game
        return f"{g.good} of {g.tried}." if g.practice \
            else self.scores_text()

    def time_text(self): return ""

    def time_and_score(self):
        return f"{self.score_text()} {self.time_text()}".strip()

    def place_words(self, place):
        x, y = self.shown(place)
        return f"column {x + 1}, row {y + 1}"

    def from_words(self, me, place):
        """Where something is, seen from you."""
        (ax, ay), (bx, by) = self.shown(me), self.shown(place)
        words = []
        if bx != ax:
            words.append(f"{abs(bx - ax)} {'right' if bx > ax else 'left'}")
        if by != ay:
            words.append(f"{abs(by - ay)} {'up' if by > ay else 'down'}")
        return " and ".join(words) or "at your place"

    def me(self):
        g = self.game
        return g.at if self.mine or not g.defense else g.defense[g.you]

    def my_text(self):
        g = self.game
        text = f"You are in {self.place_words(self.me())}."
        ball = g.ball or (None if self.mine else g.at)
        if ball:
            text += f" The ball is {self.from_words(self.me(), ball)}."
        return text

    def mates_text(self):
        g = self.game
        if not self.mine or not g.mates:
            return "You have no team-mates now." if self.mine \
                else self.my_text()
        return " ".join(
            f"Team-mate {n}: {self.from_words(g.at, g.attack[i])}, "
            + ("open." if self.free(i) else "covered.")
            for n, i in enumerate(sorted(g.mates), 1))

    def where_text(self):
        g = self.game
        if not g.defense:
            return "There are no defenders."
        me = self.me()
        found = sorted((d for i, d in enumerate(g.defense)
                        if self.mine or i != g.you),
                       key=lambda d: far(d, me))
        words = [self.from_words(me, d) for d in found]
        return ("Defenders: " if self.mine else "The other defenders: ") \
            + "; ".join(words) + "." if words else self.my_text()

    def ready_text(self):
        turn = "" if self.game.practice else f" {self.turn_words()}"
        return f"{self.app.line}.{turn} {self.what_to_do()}"

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return self.over_text()
        if not self.mine:
            return "You defend. Run to the ball, and press Space beside it."
        who = "" if self.alone else f"{self.name(g.team)}: "
        text = {READY: "press Space to start.",
                LIVE: "T passes. Hold Space to shoot.",
                METER: "let go at a note with a bell.",
                PASS: "the ball is in the air.",
                SHOT: "the ball is in the air.",
                LOOSE: "run to the ball!"}[g.state]
        return who + (text if who else text[0].upper() + text[1:])

    def score_line(self):
        return self.time_and_score().replace(". ", ".   ")

    def board_view(self):
        g = self.game
        return (*super().board_view(), tuple(g.attack), tuple(g.defense),
                g.holder, g.chosen, g.you, g.ball, g.light)

    def names_shown(self):
        return ("YOU", "COMPUTER") if self.alone else ("HOME", "VISITOR")

    def tries_words(self, what):
        g = self.game
        return f"{g.good} of {plural(g.tried, what)}."

    @classmethod
    def learn_items(cls):
        return [
            ("Your step in the bottom row", "me", "step", (0, False), 0),
            ("Your step in row 4", "me", "step", (3, False), 0),
            ("Your step in row 6", "me", "step", (5, False), 0),
            ("A team-mate in row 2", "guide", "mate", (1, 1, False), 0),
            ("A team-mate in row 6", "guide", "mate", (1, 5, False), 0),
            ("A team-mate who is open", "guide", "mate", (1, 5, True), 0),
            ("A defender in your row", "guide", "defender", (0,), 0),
            ("A defender 3 rows above you", "guide", "defender", (3,), 0),
            ("A defender 3 rows below you", "guide", "defender", (-3,), 0),
            ("A defender right beside you", "guide", "close_one", (0,), 0),
            ("Somebody reaches for the ball: move or pass", "me", "reach",
             (), 0),
            ("The hand missed the ball", "me", "slip", (), 0),
            ("A good place and moment to shoot", "me", "shot_open", (), 0),
            ("The meter", "me", "meter", (4, False), 0),
            ("The meter, a good light", "me", "meter", (6, True), 0),
            ("The ball lies free in row 5", "guide", "loose", (4,), 0),
            ("You defend: the ball is in your row", "guide", "runner",
             (0, False), 0),
            ("You defend: the ball is above you", "guide", "runner",
             (1, False), 0),
            ("You defend: the ball is below you", "guide", "runner",
             (-1, False), 0),
            ("You defend: you are beside the ball", "guide", "runner",
             (0, True), 0),
            ("Your step as a defender, in row 4", "me", "own_step", (3,),
             0),
            ("The edge", "me", "edge", (), 0),
            ("Somebody is in the way", "me", "bump", (), 0),
            ("A pass", "arcade", "throw", (), 0),
            ("The pass is caught", "arcade", "catch", (), 0),
            ("The ball is lost", "arcade", "lost", (), 0)]

    def try_out(self):
        g = self.game
        g.set_up(0)
        g.start()
        g.throw()
