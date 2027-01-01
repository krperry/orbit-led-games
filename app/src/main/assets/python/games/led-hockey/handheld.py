"""Keys, words and sounds of the original Hockey. See classic.py."""
import pygame

from classic import (COLUMNS, CORNERS, DOWN, FREE, GOAL, GOALIE, LEFT, LIVE,
                     MOVING, OVER, READY, RIGHT, ROWS, SHOT, SPOTS, TEAMS, UP,
                     Original, Rules)
from shell import plural

ARROWS = {pygame.K_UP: UP, pygame.K_DOWN: DOWN, pygame.K_LEFT: LEFT,
          pygame.K_RIGHT: RIGHT}
MEN = "Defensemen in the original game"
LENGTH = "Length of an original period"
STEALS = "The defense can take the puck from you"
LENGTHS = {"2 and a half minutes": 150.0, "1 minute": 60.0,
           "5 minutes": 300.0}
HOW_ORIGINAL = "How to play the original game"
HELP = [
    "This is Mattel's Hockey of 1978. You have the puck. Three defensemen "
    "and a goalie guard the net. The rink has 5 columns and 4 rows. The net "
    "is in the middle, between row 3 and row 4, so row 4 is behind the net.",
    "Visitor starts in the right corner of row 1, and Home in the left one. "
    "One person can play for both teams, or two people take turns.",
    "Press an arrow to start, and once for each step. Space shoots. The "
    "puck flies straight or diagonally to the net. It goes in from seven "
    "places, if nobody is in its way. At those places your step has a "
    "second, higher note. Two quick bells mean that the way is clear: shoot "
    "at once!",
    "The best places are in row 3, just left and right of the middle. A "
    "shot from there passes the goalie. Wait until the defenseman leaves, "
    "step in, and shoot.",
    "Do not skate into a defender. The first bump is free: a high beep. The "
    "second one is a penalty: two whistles. The other team gets the puck, "
    "and for 15 seconds one defenseman less is in its way.",
    "If you stay beside a defender for long, they may steal the puck, or "
    "knock it loose: two beeps. After a blocked shot, one beep, the puck is "
    "loose too. Skate to it before a defender does.",
    "After a goal, a whistle or a penalty the other team has the puck. "
    "There are three periods. The clock counts 20 minutes, which take 2 and "
    "a half. The slow speed is not in the original.",
    "To ask: S for the score, C or T for the clock and the penalty, D for the "
    "defenders, W for your place and whether the way is clear, B for the "
    "loose puck or the net, and G for everything. Before you start, Down "
    "Arrow also tells the score and the time, as on the original.",
]


class Handheld:
    """The part of the app that plays the original game."""
    HINT = ("Arrows: skate   Space: shoot   W: place   D: defenders   "
            "G: game   F1: help   Esc: menu")

    def __init__(self, app, speed: str, seed: int) -> None:
        self.app, self.speed = app, speed
        self.game = Original(Rules(
            speed, int(app.chosen[MEN]), LENGTHS[app.chosen[LENGTH]],
            app.chosen[STEALS] == "on"), seed)
        self.game.take_events()
        self.next_guard = 0              # whose sound comes next
        self.gap = self.idle = 0.0
        self.was_open = False
        self.result = ""

    @property
    def record(self) -> str:
        """Only the original rules count for a high score."""
        standard = self.game.rules == Rules(self.speed)
        return f"original {self.speed}" if standard else ""

    # ---- keys ------------------------------------------------------------
    def game_key(self, key: int) -> None:
        app, g = self.app, self.game
        ask = {pygame.K_s: self.score_text, pygame.K_c: self.clock_and_box,
               pygame.K_t: self.clock_and_box, pygame.K_d: self.defenders_text,
               pygame.K_w: self.place_text,
               pygame.K_l: self.place_text, pygame.K_b: self.puck_text,
               pygame.K_n: self.box_text, pygame.K_g: self.everything_text}
        if key in ask:
            app.say(ask[key]())
        elif g.state == OVER:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                app.leave_game()
                return
        elif g.state == READY and key == pygame.K_DOWN:
            app.say(f"{self.score_text()} {self.clock_text()}")
        elif key in ARROWS:
            if g.state == READY:
                app.be_quiet()
            g.move(ARROWS[key])
        elif key == pygame.K_SPACE:
            if g.state == LIVE:
                g.shoot()
            else:
                app.play("player", "not_now")
        self.show_events()

    def game_key_up(self, key: int) -> None: ...
    def let_go(self) -> None: ...

    # ---- time ------------------------------------------------------------
    def busy(self) -> bool:
        return self.game.state in MOVING

    def advance(self, seconds: float) -> None:
        g = self.game
        g.update(seconds)
        self.show_events()
        if g.state in MOVING:
            self.listen_around(seconds)
        now = g.state == LIVE and g.is_open()
        if now and not self.was_open:
            self.app.play("warning", "open_way")
        self.was_open = now

    def listen_around(self, seconds: float) -> None:
        """One defender after the other, from left to right."""
        app, g = self.app, self.game
        self.gap -= seconds
        if self.gap <= 0:
            self.gap = 0.18
            order = sorted(g.men, key=lambda home: g.men[home])
            self.next_guard = (self.next_guard + 1) % len(order)
            home = order[self.next_guard]
            x, y = g.men[home]
            name, kind = (("goalie", 1) if home == GOALIE else
                          (f"defender {self.next_guard % 3}", 0))
            app.play(name, "defender", kind, 2 * (y - g.place[1]),
                     side=x - g.place[0], reach=6)
        self.idle -= seconds
        if self.idle <= 0 and g.state == FREE:
            self.play_puck()

    def play_puck(self) -> None:
        self.idle = 0.35
        x, y = self.game.puck
        self.app.play("puck", "loose", 2 * y, side=x - self.game.place[0],
                      reach=6)

    # ---- what happened ---------------------------------------------------
    def show_events(self) -> None:
        for kind, *details in self.game.take_events():
            handler = getattr(self, "on_" + kind.replace(" ", "_"), None)
            if handler:
                handler(*details)

    def on_ready(self):
        self.app.announce(0.1, self.result + self.ready_text(), needed=True)
        self.result = ""

    def on_start(self):
        self.gap = 0.15

    def on_step(self, place):
        self.app.play("player", "spot_step" if place in SPOTS else "step",
                      2 * place[1], side=place[0] - GOAL[0])
        self.was_open = False            # say again that the way is clear

    def on_edge(self):
        self.app.play("player", "edge")

    def on_bump(self):
        self.app.play("warning", "free_bump")

    def on_tick(self):
        self.app.play("clock", "clock_tick")

    def on_shot(self):
        self.app.play("puck", "push")

    def on_puck(self, place):
        self.app.play("puck", "puck", 2 * place[1])

    def on_blocked(self, place):
        self.app.play("arcade", "one_beep")
        self.idle = 0.25

    def on_poke(self):
        self.app.play("arcade", "two_beeps")
        self.idle = 0.35

    def on_wide(self, place):
        self.app.play("warning", "boards")
        self.idle = 0.25

    def on_loose(self, place):
        self.play_puck()

    def on_recovered(self):
        self.app.play("puck", "recover")

    def on_full_strength(self):
        self.app.play("clock", "full_strength")

    # ---- how a turn ends -------------------------------------------------
    def on_goal(self):
        g = self.game
        self.app.play("arcade", "sirens", 4)
        self.result = f"{TEAMS[g.team]} scores! {self.score_text()} "

    def whistle(self, words, sound="referee"):
        self.app.play("arcade", sound)
        self.result = words + " "

    def on_steal(self):
        self.whistle("A defender stole the puck.")

    def on_taken(self):
        self.whistle("The defense got the puck.")

    def on_penalty(self):
        self.whistle("Penalty!", "two_whistles")

    def on_period(self, number):
        self.app.play("arcade", "sirens", 2)
        self.result += f"End of the period. {self.score_text()} "

    def on_game_over(self):
        app, g = self.app, self.game
        app.play("arcade", "sirens", 7)
        side = g.leader()
        won = "A tie." if side is None else f"{TEAMS[side]} wins!"
        extra = (app.keep_record(self.record, max(g.scores))
                 if self.record in app.RECORDS else "")
        app.announce(3.1, f"Game over. {won} {self.score_text()}{extra} "
                     "Press Enter for the menu.", needed=True)

    # ---- words -----------------------------------------------------------
    def ready_text(self) -> str:
        g = self.game
        side = "right" if CORNERS[g.team][0] else "left"
        first = (f"Period {g.period}. " if g.clock == g.rules.period_seconds
                 else "")
        short = " One defenseman is in the penalty box." if g.box else ""
        where = "" if self.app.brief else f" You are in the {side} corner."
        return (f"{first}{TEAMS[g.team]}'s puck.{short}{where} Press an arrow "
                "to start.")

    def score_text(self) -> str:
        home, visitor = self.game.scores
        return f"Home {home}, Visitor {visitor}."

    def clock_text(self) -> str:
        return f"Period {self.game.period}, {self.game.minutes} on the clock."

    def clock_and_box(self) -> str:
        """The clock, and the penalty while there is one."""
        return (f"{self.clock_text()} {self.box_text()}" if self.game.box
                else self.clock_text())

    def box_text(self) -> str:
        box = self.game.box
        return (f"One defenseman is in the penalty box for "
                f"{plural(int(box + 0.99), 'second')} more." if box else
                "Nobody is in the penalty box.")

    def to(self, place: tuple) -> str:
        """How to get from the player to a place."""
        dx, dy = (a - b for a, b in zip(place, self.game.place))
        parts = [f"{abs(dy)} {'up' if dy > 0 else 'down'}"] if dy else []
        if dx:
            parts.append(f"{abs(dx)} {'right' if dx > 0 else 'left'}")
        return ", ".join(parts) or "right here"

    def defenders_text(self) -> str:
        g = self.game
        return (f"Goalie: {self.to(g.goalie)}. Defensemen: " + "; ".join(
            self.to(place) for place in sorted(
                g.men[home] for home in g.men if home != GOALIE)) + "."
            if len(g.men) > 1 else f"Goalie: {self.to(g.goalie)}.")

    def place_text(self) -> str:
        g = self.game
        x, y = g.place
        shot = ("The way is clear." if g.is_open() else
                "A shot from here is blocked." if g.place in SPOTS else
                "No shot goes in from here.")
        behind = ", behind the net" if y == ROWS - 1 else ""
        return (f"Column {x + 1} of {COLUMNS}, row {y + 1} of {ROWS}{behind}. "
                f"{shot}")

    def puck_text(self) -> str:
        g = self.game
        if g.puck and g.state == FREE:
            return f"Puck: {self.to(g.puck)}."
        x, y = g.place
        if y == ROWS - 1:
            return ("The net is right before you." if x == GOAL[0] else
                    f"The net is to your {'left' if x > GOAL[0] else 'right'}"
                    ", below row 4.")
        return f"Net: {self.to(GOALIE)}, and just above."

    def everything_text(self) -> str:
        return " ".join((
            self.score_text(), f"{TEAMS[self.game.team]}'s puck.",
            self.clock_text(), *([self.box_text()] if self.game.box else ()),
            self.place_text(), self.defenders_text()))

    def go_on_text(self) -> str:
        return ("Press Enter for the menu." if self.game.state == OVER
                else self.ready_text())

    def score_line(self) -> str:
        return f"{self.score_text()}   {self.clock_text()}"

    def prompt(self) -> str:
        return {READY: "Arrow: start", LIVE: "Arrows: skate   Space: shoot",
                SHOT: "", FREE: "Get the puck",
                OVER: "Enter: menu"}.get(self.game.state, "")

    def what_to_do(self) -> str:
        return {
            READY: "Press an arrow to start.",
            LIVE: "Skate with the arrow keys. When you hear two quick bells "
                  "the way is clear, so press Space to shoot.",
            FREE: "Skate to the loose puck with the arrow keys, before a "
                  "defender gets it.",
            OVER: "The game is over. Press Enter for the menu."}.get(
                self.game.state, "Wait for the next puck.")

    # ---- picture ---------------------------------------------------------
    def board_view(self) -> tuple:
        g = self.game
        return (g.state, g.place, g.puck, tuple(g.men.items()), g.team,
                tuple(g.scores), g.period, g.minutes, g.box > 0)

    def draw_board(self, surface: pygame.Surface) -> None:
        self.app.panel.original(surface, self.game)
