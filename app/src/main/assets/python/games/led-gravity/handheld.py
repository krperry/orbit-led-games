"""Keys, words and sounds of the original Gravity. See classic.py."""
import pygame

from classic import (BOTTOM, COINS, CRAFT_ROWS, DOCKING, HIT_LINE, JUGGLING,
                     LEVEL, LIVE, MODES, OVER, READY, ROWS, SHOW, Original,
                     Rules)
from original import Base
from shell import INDICATORS, plural

BUTTONS = {pygame.K_LEFT: 0, pygame.K_DOWN: 1, pygame.K_SPACE: 1,
           pygame.K_RIGHT: 2}
GAME = "Original game"                   # as gamemenu.py calls this line
BALLS, FIRST = "Balls to juggle", "First level of Docking"
OPTIONS = {BALLS: (("3", "2", "1"), "3"),
           FIRST: (tuple(str(n) for n in range(1, 10)), "1")}
RECORDS = {f"original {mode}": f"The original {mode}: {{}} points"
           for mode in MODES}
SIDES = ("left", "middle", "right")
JUGGLERS = ((90, "A natural born juggler!"), (60, "Good dexterity."),
            (30, "Not bad for a beginner."), (0, "Hopeless!"))
HELP = [
    "This plays like Mattel's Gravity of 1980. It holds three games, and has "
    "three buttons. They are Left Arrow, Down Arrow or Space, and Right "
    "Arrow.",
    "Choose Juggling, Coin Drop or Docking in the main menu, under Original "
    "game. After Play, any of the three buttons starts it.",
    "Juggling lasts 45 seconds. Three balls lie at the bottom. Press the "
    "button under a ball to toss it up. Press again when it comes down, at "
    "the hit line or below it. Each toss is a point.",
    "The later you toss a ball, the higher it goes. But if you press before "
    "the hit line or after the bottom, the ball bounces and comes to rest. "
    "Then you can toss it again.",
    "The three balls have notes, low on the left and high on the right. You "
    "hear a note when a ball turns at the top. As it comes down it ticks in "
    "each row. The ticks get brighter at the hit line. Toss it then!",
    "Coin Drop has 25 coins. Each waits at the top, and then it falls fast. "
    "Press the button under it. The sooner you catch it, the more points: 9 "
    "at the top, and 1 at the bottom.",
    "You hear where the coin waits, and a slide when it falls. Only your "
    "first press counts, so don't press too soon.",
    "At first all coins come on the left. After three catches in a row there "
    "are two columns, and points count double. After three more there are "
    "three, and they count three times. A miss takes a column away.",
    "Docking has 9 levels of 20 seconds. Press any button to start. The "
    "target moves down again and again. Your craft stands still until you "
    "press Right. Right makes it faster, and Left slower.",
    "The target ticks low, and your craft ticks high, with a lower note in "
    "each lower row. When two bells sound, your craft is in the middle of the "
    "target. Press the middle button to dock. It is easiest when both move "
    "at almost the same speed.",
    "Each docking is 100 points, and each second left on the last level that "
    "you finish is 5 more. But don't dock too soon: in less than 1 "
    "second it costs 100 points, and on level 9 in less than 3 seconds it "
    "costs 90. Level 9 also has a bonus of 10.",
    "To ask: S for the score, T for the time or the coins that are left, and "
    "W for where everything is.",
    "Options changes the speed, the balls and the first level of Docking. "
    "Game type has the newer games. "
    f"{INDICATORS}, in Settings, turns the added sounds and speech off.",
]


class Handheld(Base):
    """The part of the app that plays the original games."""
    HINT = ("Left, Down, Right: the three buttons   S: score   T: time   "
            "W: places   F1: help")
    BUSY, PLAIN = (LIVE, SHOW), Rules()

    def __init__(self, app, seed: int) -> None:
        super().__init__(app, Original(Rules(
            int(app.chosen[BALLS]), int(app.chosen[FIRST])), seed,
            app.chosen[GAME]))
        self.ticking = 0.0

    @property
    def counts(self) -> bool:
        g = self.game                        # each option is for one game
        return self.pace == 1 and (
            g.rules.balls == 3 or g.mode != JUGGLING) and (
            g.rules.first_level == 1 or g.mode != DOCKING)

    # ---- keys ------------------------------------------------------------
    def questions(self) -> dict:
        return {pygame.K_s: self.score_text, pygame.K_t: self.time_text,
                pygame.K_w: self.place_text, pygame.K_l: self.place_text}

    def press(self, key: int) -> None:
        if key in BUTTONS:
            if self.game.state in (READY, LEVEL):
                self.app.be_quiet()
            self.game.press(BUTTONS[key])

    # ---- time ------------------------------------------------------------
    def listen(self, seconds: float) -> None:
        g = self.game
        if g.mode == DOCKING and g.state == LIVE:
            self.ticking -= seconds
            if self.ticking <= 0:
                self.ticking = max(0.08, 0.55 - 0.05 * g.level)
                self.app.play("ticking", "clock_tick")

    def across(self, group: str, name: str, column: int, *details) -> None:
        self.app.play(group, name, column, *details,
                      side=0 if self.app.mono else column - 1, reach=1)

    # ---- what happened ---------------------------------------------------
    def on_chosen(self, mode):
        self.app.message = f"{mode}."
        if mode == JUGGLING:
            self.app.play("arcade", "one_beep")

    def on_tossed(self, column):
        self.across("arcade", "ball_note", column, False)

    def on_top(self, column):
        self.across("arcade", "ball_note", column, True)

    def on_falls(self, column, row):
        self.across(f"track{column}", "ball_row", column, row >= HIT_LINE)

    def on_too_early(self, column):
        self.across("keys", "useless", column)
        self.app.message = "Too early."

    def on_no_use(self, column):
        self.across("keys", "useless", column)

    def on_dropped(self, column):
        self.across(f"track{column}", "bounce", column)

    def on_rests(self, column):
        self.across(f"track{column}", "lies", column)

    def on_coin(self, column):
        self.across("track0", "coin_waits", column)

    def on_drops(self, column):
        self.across("track0", "coin_falls", column)

    def on_spoiled(self, falling):
        self.app.play("keys", "useless", 1)
        self.app.message = "The wrong button." if falling else "Too early."

    def on_caught(self, column, points, more):
        self.app.play("arcade", "one_beep")
        self.app.message = f"{plural(points, 'point')}."
        if more:
            self.app.play("cue", "more_columns", self.game.columns)

    def on_missed(self, columns):
        self.app.play("cue", "fewer_columns", columns)
        self.app.message = "Missed."

    def on_level(self, level):
        self.app.play("arcade", "level_click")
        self.app.announce(0.2, f"Level {level}. Press any button.",
                          needed=True)

    def on_target(self, row):
        self.app.play("track0", "target_row", row, side=-1, reach=1)

    def on_craft(self, row):
        self.app.play("track2", "craft_row", row, side=1, reach=1)

    def on_lined_up(self):
        self.app.play("ring", "in_line")

    def on_speed(self, speed):
        self.app.play("keys", "craft_speed", speed)
        self.app.message = f"Speed {speed}."

    def on_not_docked(self):
        self.app.play("keys", "useless", 1)
        self.app.announce(0.15, "Not docked. Press any button to go on.",
                          needed=True)

    def on_docked(self, level, seconds):
        self.app.play("ring", "dock_done")
        self.app.announce(0.3, f"Docked, with {plural(seconds, 'second')} "
                          "left.")

    def on_game_over(self):
        app, g = self.app, self.game
        app.play("arcade", "buzzer")
        text = f"{g.mode}: {plural(g.score, 'point')}."
        if g.mode == JUGGLING:
            text += " " + next(words for points, words in JUGGLERS
                               if g.score >= points)
        text += self.keep(f"original {g.mode}", g.score)
        app.announce(0.9, f"{text} Press Enter for the menu.", needed=True)

    # ---- words -----------------------------------------------------------
    def ready_text(self) -> str:
        g = self.game
        if g.state == LEVEL:
            return f"Level {g.level}. Press any button."
        if g.mode:
            return f"{g.mode}. {self.time_text()}"
        return f"{g.picked}. Press Left, Down or Right Arrow to start."

    def score_text(self) -> str:
        return f"{plural(self.game.score, 'point')}."

    def time_text(self) -> str:
        g = self.game
        if g.mode == COINS:
            return (f"{plural(g.coins_left, 'coin')} to come, "
                    f"{plural(g.columns, 'column')}.")
        if g.mode is None:
            return f"{g.picked} has not started."
        level = f"Level {g.level}, " if g.mode == DOCKING else ""
        return f"{level}{plural(g.seconds, 'second')} left."

    def place_text(self) -> str:
        g = self.game
        if g.mode == JUGGLING:
            return " ".join(
                f"{SIDES[ball['column']].capitalize()} ball: " + (
                    "at rest." if ball["way"] == "rest" else
                    f"row {ROWS - ball['row']}, going "
                    f"{'up' if ball['way'] == 'up' else 'down'}.")
                for ball in g.balls)
        if g.mode == COINS and g.coin:
            how = "falls" if g.coin["falling"] else "waits at the top"
            return f"The {SIDES[g.coin['column']]} coin {how}."
        if g.mode == DOCKING:
            speed = f"speed {g.speed}" if g.speed else "standing still"
            return (f"Target: row {ROWS - g.target}. Craft: row "
                    f"{ROWS - g.craft}, {speed}.")
        return self.ready_text()

    def score_line(self) -> str:
        g = self.game
        if g.mode is None:
            return g.picked
        return f"{g.mode}   {self.score_text()}   {self.time_text()}"

    def prompt(self) -> str:
        g = self.game
        if g.state == LIVE:
            return {JUGGLING: "Toss the balls at the hit line",
                    COINS: "Catch the coin when it falls",
                    DOCKING: "Right: faster   Left: slower   Down: dock"
                    }[g.mode]
        return {READY: "Left, Down or Right: start",
                LEVEL: "Any button: start", OVER: "Enter: menu"}.get(
                    g.state, "")

    def what_to_do(self) -> str:
        g = self.game
        if g.state != LIVE:
            return self.go_on_text()
        return {
            JUGGLING: "Press the button under a ball to toss it up. Press "
                      "again when its ticks get brighter.",
            COINS: "When you hear a coin fall, press the button under it.",
            DOCKING: "Press Right Arrow until your craft moves about as fast "
                     "as the target. When two bells sound, press Down Arrow."
            }[g.mode]

    # ---- lessons and picture ---------------------------------------------
    @staticmethod
    def learn_items() -> list[tuple]:
        def at(column):
            return (column - 1, 1)
        items = [(f"Juggling: you toss the {side} ball", "arcade",
                  "ball_note", (n, False), at(n))
                 for n, side in enumerate(SIDES)]
        items += [(f"Juggling: the {side} ball is at the top", "arcade",
                   "ball_note", (n, True), at(n))
                  for n, side in enumerate(SIDES)]
        items += [
            ("Juggling: the left ball comes down", "track0", "ball_row",
             (0, False), at(0)),
            ("Juggling: the left ball can be tossed now", "track0",
             "ball_row", (0, True), at(0)),
            ("Juggling: the right ball is dropped", "track2", "bounce", (2,),
             at(2)),
            ("Juggling: the right ball lies still", "track2", "lies", (2,),
             at(2)),
            ("A press that is no use", "keys", "useless", (1,), 0)]
        items += [(f"Coin Drop: a coin waits, {side}", "track0",
                   "coin_waits", (n,), at(n)) for n, side in enumerate(SIDES)]
        items += [(f"Coin Drop: it falls, {side}", "track0", "coin_falls",
                   (n,), at(n)) for n, side in enumerate(SIDES)]
        return items + [
            ("Coin Drop: a catch", "arcade", "one_beep", (), 0),
            ("Coin Drop: three columns", "cue", "more_columns", (3,), 0),
            ("Coin Drop: a miss, and only one column", "cue",
             "fewer_columns", (1,), 0),
            ("Docking: the target at the top", "track0", "target_row", (0,),
             (-1, 1)),
            ("Docking: the target at the bottom", "track0", "target_row",
             (BOTTOM,), (-1, 1)),
            ("Docking: your craft at the top", "track2", "craft_row", (0,),
             (1, 1)),
            ("Docking: your craft at the bottom", "track2", "craft_row",
             (BOTTOM,), (1, 1)),
            ("Docking: your craft gets faster", "keys", "craft_speed",
             (len(CRAFT_ROWS),), 0),
            ("Docking: in the middle of the target", "ring", "in_line", (),
             0),
            ("Docking: docked", "ring", "dock_done", (), 0),
            ("Docking: a new level", "arcade", "level_click", (), 0),
            ("Docking: the ticking", "ticking", "clock_tick", (), 0),
            ("The end of a game", "arcade", "buzzer", (), 0)]

    def board_view(self) -> tuple:
        g = self.game
        return (g.state, g.mode, g.digits, g.target, g.craft, g.speed,
                g.columns, tuple((b["column"], b["row"], b["way"])
                                 for b in g.balls),
                g.coin and (g.coin["column"], g.coin["row"]))

    def try_out(self) -> None:
        self.game.press(0)
        self.game.press(0)
