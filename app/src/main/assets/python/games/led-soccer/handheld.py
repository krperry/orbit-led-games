"""Keys, words and sounds of the original Soccer. See classic.py."""
import pygame

from classic import (BEATS, CORNERS, DOWN, FREE, GOAL, KEEPER, LEFT, LIVE,
                     MOVING, OVER, READY, REGULAR, RIGHT, ROWS, SHOT, SPOTS,
                     TEAMS, UP, COLUMNS, Original, Rules)
from shell import INDICATORS, ON_OFF, plural

ARROWS = {pygame.K_UP: UP, pygame.K_DOWN: DOWN, pygame.K_LEFT: LEFT,
          pygame.K_RIGHT: RIGHT}
SPEED, MEN = "Speed", "Blockers"
GUARD, LENGTH = "Goalkeeper", "Length of a half"
LENGTHS = {"4 minutes": 240.0, "2 minutes": 120.0, "8 minutes": 480.0}
OPTIONS = {
    SPEED: (tuple(BEATS), REGULAR),
    MEN: (("5", "4", "3", "2"), "5"),
    GUARD: (ON_OFF, "on"),
    LENGTH: (tuple(LENGTHS), "4 minutes")}
RECORDS = {"original 1": "Most goals of a team, speed 1: {}",
           "original 2": "Most goals of a team, speed 2: {}"}
HELP = [
    "This plays like Mattel's Soccer of 1978. You have the ball. Five "
    "blockers and a goalkeeper guard the goal. The field has 5 columns and 4 "
    "rows. The goal is at the top, behind the middle of row 4.",
    "Visitor starts in the right corner of row 1 and plays the first half. "
    "Home starts in the left corner and opens the second. One person can play "
    "for both teams, or two people take turns.",
    "Press an arrow to start, and once for each step. The blockers never take "
    "the ball, but you cannot step onto them. They try to stand between you "
    "and the goal, so keep moving.",
    "Space kicks. The ball flies straight or diagonally to the goal. It goes "
    "in from 12 places, if nobody is in its way. At those places your step "
    "has a second, higher note. Two quick bells mean that the way is clear: "
    "kick at once!",
    "The goalkeeper is a double buzz. He moves twice as fast as the others. "
    "If he touches you or the ball, the other team gets it. So don't stay "
    "beside him.",
    "A short beep means that a blocker stopped the ball. It comes back a row "
    "at a time. Get in its way before it goes out behind row 1, and it is "
    "yours again.",
    "You have 10 minutes of the clock for a goal, which is about 53 seconds. "
    "After a goal you go on from your corner. There are two halves of 45 "
    "minutes, and each takes 4 real minutes.",
    "To ask: S for the score, T for the time of this attack, C for the clock, "
    "D for the defenders, W for your place and whether the way is clear, B "
    "for the ball or the goal, and G for everything. Before you start, Down "
    "Arrow also tells the score, as on the original.",
    "Options changes the speed, the blockers, the goalkeeper and the length. "
    "Game type has the newer games, with aimed shots and penalties. "
    f"{INDICATORS}, in Settings, turns the added sounds and speech off. Then "
    "only the sounds of the original are left.",
]


class Handheld:
    """The part of the app that plays the original game."""
    HINT = ("Arrows: move   Space: kick   W: place   D: defenders   "
            "G: game   F1: help   Esc: menu")

    def __init__(self, app, seed: int) -> None:
        self.app, c = app, app.chosen
        self.game = Original(Rules(c[SPEED], int(c[MEN]), app.is_on(GUARD),
                                   LENGTHS[c[LENGTH]]), seed)
        self.game.take_events()
        self.next_man = 0                # whose sound comes next
        self.gap = self.idle = 0.0
        self.was_open = False
        self.result = ""

    @property
    def record(self) -> str:
        """Only the original rules count for a high score."""
        rules = self.game.rules
        return (f"original {rules.speed[0]}" if rules == Rules(rules.speed)
                and rules.speed[0] in "12" else "")

    # ---- keys ------------------------------------------------------------
    def game_key(self, key: int) -> None:
        app, g = self.app, self.game
        ask = {pygame.K_s: self.score_text, pygame.K_t: self.attack_text,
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
        """One man after the other, from left to right."""
        app, g = self.app, self.game
        self.gap -= seconds
        everyone = sorted(g.everyone)
        if self.gap <= 0 and everyone:
            self.gap = 0.16
            self.next_man = (self.next_man + 1) % len(everyone)
            x, y = everyone[self.next_man]
            goalie = (x, y) == g.keeper
            app.play(f"defender {self.next_man % 3}", "defender",
                     1 if goalie else 0, y - g.place[1],
                     side=x - g.place[0], reach=6)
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
                      place[1] + 1, side=place[0] - GOAL[0])
        self.was_open = False            # say again that the way is clear

    def on_edge(self):
        self.app.play("player", "edge")

    def on_bump(self):
        self.app.play("player", "bump")

    def on_shot(self):
        self.app.play("ball", "push")

    def on_ball(self, place):
        self.app.play("ball", "roll", place[1] + 1,
                      side=place[0] - self.game.place[0], reach=6)

    def on_blocked(self, place):
        self.app.play("arcade", "short_beep")
        self.idle = 0.25

    def on_wide(self):
        self.app.play("ball", "wide")
        self.idle = 0.3

    def on_loose(self, place):
        self.idle = 0.35
        self.play_ball()

    def on_recovered(self):
        self.app.play("ball", "recover")

    def on_tick(self):
        self.app.play("ticking", "clock_tick")

    def on_goal(self, team):
        self.app.play("arcade", "victory")
        self.result = f"{TEAMS[team]} scores! {self.score_text()} "

    def on_whistle(self, why):
        self.app.play("arcade", "referee", 1)
        words = {"out": "The ball went out.",
                 "caught": "The goalkeeper caught it.",
                 "keeper": "The goalkeeper took the ball.",
                 "time": "The 10 minutes are over."}[why]
        self.result = f"{words} {self.score_text()} "

    def on_half(self):
        self.app.play("arcade", "referee", 2)
        self.result = f"Half time. {self.score_text()} "

    def on_game_over(self):
        app, g = self.app, self.game
        app.play("arcade", "referee", 3)
        side = g.leader()
        won = "A tie." if side is None else f"{TEAMS[side]} wins!"
        extra = (app.keep_record(self.record, max(g.scores))
                 if self.record else "")
        app.announce(2.6, f"Game over. {won} {self.score_text()}{extra} "
                     "Press Enter for the menu.", needed=True)

    # ---- words -----------------------------------------------------------
    def ready_text(self) -> str:
        g = self.game
        side = "right" if CORNERS[g.team][0] else "left"
        first = (f"Half {g.half}. " if g.clock == g.rules.half_seconds
                 else "")
        where = "" if self.app.brief else f" You are in the {side} corner."
        return (f"{first}{TEAMS[g.team]}'s ball.{where} Press an arrow to "
                "start.")

    def score_text(self) -> str:
        visitor, home = self.game.scores
        return f"Visitor {visitor}, Home {home}."

    def attack_text(self) -> str:
        return f"{plural(self.game.attack_minutes, 'minute')} for this attack."

    def clock_text(self) -> str:
        return f"Half {self.game.half}, {self.game.minutes} on the clock."

    def to(self, place: tuple) -> str:
        """How to get from the player to a place."""
        dx, dy = (a - b for a, b in zip(place, self.game.place))
        parts = [f"{abs(dy)} {'up' if dy > 0 else 'down'}"] if dy else []
        if dx:
            parts.append(f"{abs(dx)} {'right' if dx > 0 else 'left'}")
        return ", ".join(parts) or "right here"

    def defenders_text(self) -> str:
        g = self.game
        keeper = f"Goalkeeper: {self.to(g.keeper)}. " if g.keeper else ""
        return keeper + "Blockers: " + "; ".join(
            self.to(place) for place in sorted(g.men.values())) + "."

    def place_text(self) -> str:
        g = self.game
        x, y = g.place
        shot = ("The way is clear." if g.is_open() else
                "A kick from here would be stopped." if g.place in SPOTS else
                "No kick goes in from here.")
        near = " The goalkeeper can reach you." if (
            g.keeper and g.place in KEEPER) else ""
        return (f"Column {x + 1} of {COLUMNS}, row {y + 1} of {ROWS}. "
                f"{shot}{near}")

    def ball_text(self) -> str:
        g = self.game
        if g.ball and g.state == FREE:
            return f"Ball: {self.to(g.ball)}."
        return f"Goal: {self.to(GOAL)}."

    def everything_text(self) -> str:
        return " ".join((
            self.score_text(), f"{TEAMS[self.game.team]}'s ball.",
            self.clock_text(), self.attack_text(), self.place_text(),
            self.defenders_text()))

    def go_on_text(self) -> str:
        return ("Press Enter for the menu." if self.game.state == OVER
                else self.ready_text())

    def score_line(self) -> str:
        return (f"{self.score_text()}   {self.clock_text()}   "
                f"{self.attack_text()}")

    def prompt(self) -> str:
        return {READY: "Arrow: start", LIVE: "Arrows: move   Space: kick",
                SHOT: "", FREE: "Get in the way of the ball",
                OVER: "Enter: menu"}.get(self.game.state, "")

    def what_to_do(self) -> str:
        return {
            READY: "Press an arrow to start.",
            LIVE: "Step with the arrow keys. When you hear two quick bells "
                  "the way is clear, so press Space to kick.",
            FREE: "The ball comes back toward row 1. Get in its way with the "
                  "arrow keys.",
            OVER: "The game is over. Press Enter for the menu."}.get(
                self.game.state, "Wait for the next attack.")

    # ---- the sound lessons and the picture -------------------------------
    @staticmethod
    def learn_items() -> list[tuple]:
        items = [(f"Your step in row {row}", "player", "step", (row,), 0)
                 for row in range(1, ROWS + 1)]
        items += [
            ("A step to a place to kick from", "player", "spot_step", (3,),
             0),
            ("The way to the goal is clear", "warning", "open_way", (), 0)]
        for kind, who in ((0, "A blocker"), (1, "The goalkeeper")):
            for side, above, words in (
                    (0, 1, "1 row above you"), (0, -1, "1 row below you"),
                    (-2, 0, "2 columns to your left"),
                    (2, 0, "2 columns to your right")):
                items.append((f"{who}, {words}", "defender 0", "defender",
                              (kind, above), (side, 6)))
        return items + [
            ("You bump into someone", "player", "bump", (), 0),
            ("The edge of the field", "player", "edge", (), 0),
            ("You kick", "ball", "push", (), 0),
            ("The ball flies through row 3", "ball", "roll", (3,), 0),
            ("The kick goes wide", "ball", "wide", (), 0),
            ("The ball is free in row 2", "ball", "loose", (2,), 0),
            ("You have the ball again", "ball", "recover", (), 0),
            ("The ticking", "ticking", "clock_tick", (), 0),
            ("A blocker stops the ball", "arcade", "short_beep", (), 0),
            ("A goal", "arcade", "victory", (), 0),
            ("You lose the ball", "arcade", "referee", (1,), 0),
            ("Half time", "arcade", "referee", (2,), 0),
            ("The end of the game", "arcade", "referee", (3,), 0)]

    def board_view(self) -> tuple:
        g = self.game
        return (g.state, g.place, g.ball, tuple(g.men.items()), g.keeper,
                g.team, tuple(g.scores), g.half, g.minutes, g.good)

    def draw_board(self, surface: pygame.Surface) -> None:
        self.app.panel.original(surface, self.game)
