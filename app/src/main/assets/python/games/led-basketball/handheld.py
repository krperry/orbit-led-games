"""Keys, words and sounds of the original Basketball. See classic.py."""
import pygame

from classic import (COLUMNS, CORNERS, FREE, FRONT, LIVE, MOVING,
                     OVER, READY, ROWS, SHOT, SPOTS, TEAMS, DOWN,
                     LEFT, RIGHT, UP, Original, Rules)
from shell import plural

ARROWS = {pygame.K_UP: UP, pygame.K_DOWN: DOWN, pygame.K_LEFT: LEFT,
          pygame.K_RIGHT: RIGHT}
GUARDS = "Defenders in the original game"
LENGTH = "Length of an original quarter"
LENGTHS = {"2 and a half minutes": 150.0, "1 minute": 60.0,
           "5 minutes": 300.0}
HOW_ORIGINAL = "How to play the original game"
HELP = [
    "This is Mattel's Basketball of 1978. You have the "
    "ball, and five defenders guard the basket. The court has 5 columns and "
    "4 rows. The basket is at the top, behind the middle of row 4.",
    "Visitor starts in the right rear corner and Home in the left one. One "
    "person can play for both teams, or two people take turns.",
    "Press an arrow to start, and once for each step. You cannot step onto a "
    "defender. They never steal the ball, but they get in the way. "
    "Each one keeps to its own part of the court, and none of them comes to "
    "row 1.",
    "Space shoots. The ball flies straight or diagonally to the basket. It "
    "goes in from 11 places on the court, if no defender is in its way. At "
    "those places your step has a second, higher note. Two quick bells mean "
    "that the way is clear: shoot at once!",
    "From other places the ball bounces off the board. If a defender stops "
    "it, you hear a short beep. Either way the ball falls back a row at a "
    "time. Get in its way before it goes out behind row 1, and it is yours "
    "again.",
    "You have 24 seconds. Score as often as you can: each basket is 2 "
    "points, and you start again from your corner. After a whistle the other "
    "team has the ball.",
    "There are four quarters. The ticking is the pace of the "
    "defense. At speed 2 it is twice as fast. Slow "
    "speed is not in the original.",
    "To ask: S for the score, T for the 24 seconds, C for the game clock, D "
    "for the defenders, W for your place and whether the way is clear, B for "
    "the ball or the basket, and G for everything. Before you start, Down "
    "Arrow also tells the score, as on the original.",
]


class Handheld:
    """The part of the app that plays the original game."""
    HINT = ("Arrows: move   Space: shoot   W: place   D: defenders   "
            "G: game   F1: help   Esc: menu")

    def __init__(self, app, speed: str, seed: int) -> None:
        self.app, self.speed = app, speed
        self.game = Original(Rules(speed, int(app.chosen[GUARDS]),
                                   LENGTHS[app.chosen[LENGTH]]), seed)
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
        ask = {pygame.K_s: self.score_text, pygame.K_t: self.shot_text,
               pygame.K_c: self.clock_text, pygame.K_d: self.defenders_text,
               pygame.K_w: self.place_text,
               pygame.K_l: self.place_text, pygame.K_b: self.ball_text,
               pygame.K_g: self.everything_text}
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
        if self.gap <= 0 and g.defenders:
            self.gap = 0.16
            order = sorted(g.defenders)
            self.next_guard = (self.next_guard + 1) % len(order)
            x, y = order[self.next_guard]
            app.play(f"defender {self.next_guard % 3}", "defender", 0,
                     y - g.place[1], side=x - g.place[0], reach=6)
        self.idle -= seconds
        if self.idle <= 0 and g.state == FREE:
            self.idle = 0.35
            self.play_ball()

    def play_ball(self) -> None:
        x, y = self.game.ball
        self.app.play("ball", "loose", max(0, min(ROWS, y + 1)),
                      side=x - self.game.place[0], reach=6)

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
                      place[1] + 1, side=place[0] - FRONT[0])
        self.was_open = False            # say again that the way is clear

    def on_edge(self):
        self.app.play("player", "edge")

    def on_bump(self):
        self.app.play("player", "bump")

    def on_shot(self):
        self.app.play("ball", "let_go")

    def on_ball(self, place):
        self.app.play("ball", "arc", max(1, place[1]), ROWS)

    def on_blocked(self, place):
        self.app.play("arcade", "blocked")
        self.idle = 0.25

    def on_rim(self):
        self.app.play("ball", "rim")
        self.idle = 0.3

    def on_loose(self, place):
        self.idle = 0.35
        self.play_ball()

    def on_recovered(self):
        self.app.play("ball", "rebound")

    def on_tick(self):
        self.app.play("clock", "clock_tick")

    def on_second(self, left):
        if left <= 5:
            self.app.play("warning", "hurry")

    def on_score(self, team):
        self.app.play("ball", "swish")
        self.app.play("arcade", "basket")
        self.result = f"{TEAMS[team]} scores! {self.score_text()} "

    def on_whistle(self, why):
        self.app.play("arcade", "referee")
        words = {"out": "Out of bounds.", "time": "24 seconds are over."}[why]
        self.result += f"{words} "
        if "scores" not in self.result:
            self.result += f"{self.score_text()} "

    def on_quarter(self, number):
        self.app.play("arcade", "buzzer")
        self.result = f"End of the quarter. {self.score_text()} "

    def on_game_over(self):
        app, g = self.app, self.game
        app.play("arcade", "buzzer", 3.0)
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
        first = (f"Quarter {g.quarter}. " if g.clock ==
                 g.rules.quarter_seconds else "")
        left = ("" if g.shot_clock >= 24 else
                f" {int(g.shot_clock + 0.99)} seconds left.")
        where = "" if self.app.brief else f" You are in the {side} corner."
        return (f"{first}{TEAMS[g.team]}'s ball.{left}{where} Press an arrow "
                "to start.")

    def score_text(self) -> str:
        visitor, home = self.game.scores
        return f"Visitor {visitor}, Home {home}."

    def shot_text(self) -> str:
        return (f"{plural(int(self.game.shot_clock + 0.99), 'second')} to "
                "score.")

    def clock_text(self) -> str:
        return (f"Quarter {self.game.quarter}, {self.game.minutes} on the "
                "clock.")

    def to(self, place: tuple) -> str:
        """How to get from the player to a place."""
        dx, dy = (a - b for a, b in zip(place, self.game.place))
        parts = [f"{abs(dy)} {'up' if dy > 0 else 'down'}"] if dy else []
        if dx:
            parts.append(f"{abs(dx)} {'right' if dx > 0 else 'left'}")
        return ", ".join(parts) or "right here"

    def defenders_text(self) -> str:
        return "Defenders: " + "; ".join(
            self.to(place) for place in sorted(self.game.defenders)) + "."

    def place_text(self) -> str:
        g = self.game
        x, y = g.place
        shot = ("The way is clear." if g.is_open() else
                "A shot from here is blocked." if g.place in SPOTS else
                "No shot goes in from here.")
        return (f"Column {x + 1} of {COLUMNS}, row {y + 1} of {ROWS}. "
                f"{shot}")

    def ball_text(self) -> str:
        g = self.game
        if g.ball and g.state == FREE:
            return f"Ball: {self.to(g.ball)}."
        return f"Basket: {self.to((FRONT[0], ROWS))}."

    def everything_text(self) -> str:
        return " ".join((
            self.score_text(), f"{TEAMS[self.game.team]}'s ball.",
            self.clock_text(), self.shot_text(), self.place_text(),
            self.defenders_text()))

    def go_on_text(self) -> str:
        return ("Press Enter for the menu." if self.game.state == OVER
                else self.ready_text())

    def score_line(self) -> str:
        return (f"{self.score_text()}   {self.clock_text()}   "
                f"{self.shot_text()}")

    def prompt(self) -> str:
        return {READY: "Arrow: start", LIVE: "Arrows: move   Space: shoot",
                SHOT: "", FREE: "Get in the way of the ball",
                OVER: "Enter: menu"}.get(self.game.state, "")

    def what_to_do(self) -> str:
        return {
            READY: "Press an arrow to start.",
            LIVE: "Step with the arrow keys. When you hear two quick bells "
                  "the way is clear, so press Space to shoot.",
            FREE: "The ball falls back toward row 1. Get in its way with "
                  "the arrow keys.",
            OVER: "The game is over. Press Enter for the menu."}.get(
                self.game.state, "Wait for the next ball.")

    # ---- picture ---------------------------------------------------------
    def board_view(self) -> tuple:
        g = self.game
        return (g.state, g.place, g.ball, tuple(g.defenders), g.team,
                tuple(g.scores), g.quarter, g.minutes,
                int(g.shot_clock + 0.99))

    def draw_board(self, surface: pygame.Surface) -> None:
        self.app.panel.original(surface, self.game)
