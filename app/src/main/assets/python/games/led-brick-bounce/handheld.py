"""Keys, words and sounds of the two handhelds."""
import pygame

from classic import DEAD, FLY, SERVE, Blast, OneButton
from players import ACT, OVER, Play
from shell import plural

SKILL, BALLS, TEMPO, MOVES = ("Skill", "Balls", "Tempo", "Paddle keys")
AM, PRO = "AM or PRO 1", "PRO or PRO 2"
HOLD, SLIDE = "press or hold", "go until stopped"
TEMPOS = {"as the handheld": 1.0, "slower": 0.7, "half": 0.5}
ORIGINAL_OPTIONS = {
    SKILL: ((AM, PRO), AM), BALLS: (("3", "5"), "5"),
    TEMPO: (tuple(TEMPOS), "as the handheld"), MOVES: ((HOLD, SLIDE), HOLD)}
ARROWS = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1}


class PlayBricks(Play):
    """What all games with bricks share."""
    COUNT_IN = True

    def busy(self): return self.game.moving
    def prompt(self): return self.what_to_do()
    def ready_text(self): return f"{self.app.line}."

    def questions(self):
        return {pygame.K_w: self.where_text, pygame.K_s: self.score_text,
                pygame.K_b: self.bricks_text}

    def score_text(self) -> str:
        g = self.game
        return f"{plural(g.score, 'point')}, {plural(g.balls, 'ball')} left."

    def bricks_text(self) -> str: ...
    def where_text(self) -> str: ...

    def on_wall_gone(self, count):
        self.app.play("arcade", "wall_gone")
        self.after = 0.5
        self.note(f"The wall is gone. {self.score_text()}")

    def on_to_serve(self, balls):
        self.after = max(self.after, 0.2)
        self.note(f"{plural(balls, 'ball')} left. {self.what_to_do()}",
                  log=False, short=f"{plural(balls, 'ball')}.")

    def on_game_over(self, score):
        self.app.play("arcade", "over")
        self.after = 0.9
        text = f"The end. {plural(score, 'point')}."
        if score and self.record_counts():
            text += self.keep(score)
        self.note(text)

    def record_counts(self) -> bool: return True

    def score_line(self):
        g = self.game
        return f"Score {g.score}   Balls {g.balls}"


class PlayPaddle(PlayBricks):
    """A paddle that runs along the bottom."""

    # ---- keys ------------------------------------------------------------
    def press(self, key):
        if key in ARROWS:
            self.game.go(ARROWS[key])
        elif key == pygame.K_DOWN:
            self.game.way = 0
        elif key in ACT or key == pygame.K_UP:
            self.app.be_quiet()
            self.game.serve()

    def release(self, key):
        if key in ARROWS:
            self.game.halt(ARROWS[key])

    def let_go(self):
        self.game.way = 0

    # ---- places ----------------------------------------------------------
    def place(self, column: int) -> int:
        """A column as one of eleven notes."""
        return round(column * 10 / (self.game.columns - 1))

    def side(self, column: int) -> float:
        half = (self.game.columns - 1) / 2
        return (column - half) / half * 1.6

    def balls_(self) -> list:
        """All balls in the air."""
        g = self.game
        if hasattr(g, "flying"):
            return g.flying
        return [g.ball] if g.ball else []

    def goals(self) -> list[int]:
        """Where the balls that come down will land, the lowest first."""
        balls = sorted((b for b in self.balls_() if b.down and b.goal >= 0),
                       key=lambda b: -b.y)
        return [b.goal for b in balls]

    # ---- what happened ---------------------------------------------------
    def on_paddle(self, center):
        goals = self.goals()
        under = bool(goals) and self.game.covers(goals[0])
        self.app.play("keys", "step", self.place(center), under,
                      side=self.side(center))

    def on_end_of_the_row(self): self.app.play("keys", "edge")

    def on_comes_down(self, column, number):
        if column < 0:
            return
        self.app.play("keys", "lands", self.place(column), number > 0,
                      side=self.side(column))

    def on_ball(self, x, y, down, number=0):
        close = 3 - (self.game.field.rows - 2 - y)
        if down and close >= 0 and number == 0:
            self.app.play("keys", "ball", self.place(x), close,
                          side=self.side(x))

    def on_serve(self, x): self.app.play("arcade", "serve")
    def on_side(self, x): self.app.play("arcade", "side", side=self.side(x))
    on_top = on_side

    def on_racket(self, x):
        self.app.play("arcade", "racket", side=self.side(x))

    def on_brick(self, x, y, left):
        self.app.play("arcade", "brick", y, side=self.side(x))

    def on_missed(self, x, balls):
        self.app.play("arcade", "missed", side=self.side(x))
        self.after = 0.6
        g = self.game
        off = x - g.center
        far = abs(off) - g.width // 2
        self.note(f"Missed by {plural(far, 'column')}. It came down "
                  f"{'left' if off < 0 else 'right'} of you.",
                  short="Missed.")

    # ---- words -----------------------------------------------------------
    def column_name(self, column: int) -> str:
        return f"column {column + 1}"

    def where_text(self):
        g = self.game
        text = f"Your paddle is in {self.column_name(g.center)} of " \
               f"{g.columns}."
        for ball in self.balls_():
            text += f" The ball is in {self.column_name(ball.x)}, row " \
                    f"{ball.y + 1}, and goes {'down' if ball.down else 'up'}"
            text += f" to {self.column_name(ball.goal)}." \
                if ball.down and ball.goal >= 0 else "."
        return text

    def bricks_text(self):
        """Row by row, from the lowest."""
        rows: dict[int, list[int]] = {}
        for c, r in sorted(self.game.field.bricks):
            rows.setdefault(r, []).append(c + 1)
        parts = [f"row {r + 1}: {self.runs(rows[r])}"
                 for r in sorted(rows, reverse=True)]
        text = "; ".join(parts) or "none"
        text = text[0].upper() + text[1:]
        return f"{plural(len(self.game.field.bricks), 'brick')}. {text}."

    @staticmethod
    def runs(numbers: list[int]) -> str:
        """1, 2, 3 and 6 become: 1 to 3, 6."""
        parts, start = [], 0
        for i in range(len(numbers)):
            if i + 1 < len(numbers) and numbers[i + 1] == numbers[i] + 1:
                continue
            run = numbers[start:i + 1]
            parts.append(str(run[0]) if len(run) == 1 else
                         f"{run[0]} to {run[-1]}")
            start = i + 1
        return ", ".join(parts)

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == SERVE:
            return "Space serves."
        if g.state == DEAD:
            return "Wait for the next ball."
        return "Get under the ball with Left and Right Arrow."

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.state, g.paddle, g.width,
                len(g.field.bricks),
                tuple((b.x, b.y) for b in self.balls_()))

    @classmethod
    def learn_items(cls):
        return [("The ball will land on the left", "keys", "lands",
                 (0, False), -1.6),
                ("The ball will land in the middle", "keys", "lands",
                 (5, False), 0),
                ("The ball will land on the right", "keys", "lands",
                 (10, False), 1.6),
                ("Your paddle goes a step, on the left", "keys", "step",
                 (1, False), -1.2),
                ("Your paddle goes a step, on the right", "keys", "step",
                 (9, False), 1.2),
                ("Your paddle is under the place", "keys", "step",
                 (5, True), 0),
                ("The ball is just above you", "keys", "ball", (5, 3), 0),
                ("The end of the row", "keys", "edge", (), 0),
                ("You serve", "arcade", "serve", (), 0),
                ("You hit the ball", "arcade", "racket", (), 0),
                ("The ball bounces off an edge", "arcade", "side", (), 0),
                ("A brick of the upper row", "arcade", "brick", (0,), 0),
                ("A brick of the third row", "arcade", "brick", (2,), 0),
                ("You miss the ball", "arcade", "missed", (), 0),
                ("The wall is gone", "arcade", "wall_gone", (), 0),
                ("The end", "arcade", "over", (), 0)]

    def try_out(self): self.game.serve()


class PlayBlast(PlayPaddle):
    TOPIC, RECORD = "The original game", "original"
    HINT = "Left and Right: paddle   Space or Up: serve   S: score   " \
           "W: where   B: bricks   F1: help"
    HELP = [
        "This plays like Blast It by Entex of 1980. Three rows of seven "
        "bricks hang at the top, and a small paddle runs at the bottom.",
        "Space serves the ball. It breaks each brick that it touches and "
        "bounces back. Get under it with Left and Right Arrow. If you miss "
        "it, the ball is lost. You have five.",
        "Blind players hear a falling tone when the ball turns down: it "
        "ends at the note of the column where the ball will land, low on "
        "the left and high on the right. Your steps beep with the note of "
        "your own column, and a bell rings when you are in the right place.",
        "If your paddle moves when it hits, the ball changes its way. That "
        "helps to reach the last bricks.",
        "Bricks give 1 point in the low row, then 2 and 3. The ball gets "
        "faster with more hits, and with each new wall. PRO is faster than "
        "AM.",
        "The option Tempo makes everything slower. Such a game does not "
        "count for the high scores."]
    KEYS = [("Left and Right Arrow", "Move the paddle; hold it to go on"),
            ("Space, Enter or Up Arrow", "Serve"),
            ("Down Arrow", "Stop the paddle, if it goes until stopped"),
            ("W", "Where the paddle and the ball are"),
            ("S", "The score, and how many balls are left"),
            ("B", "The bricks, row by row")]

    def setup(self):
        chosen = self.app.chosen
        self.game = Blast("AM" if chosen[SKILL] == AM else "PRO", self.seed,
                          int(chosen[BALLS]), TEMPOS[chosen[TEMPO]],
                          chosen[MOVES] == SLIDE)

    def record_counts(self): return TEMPOS[self.app.chosen[TEMPO]] == 1

    def draw(self, panel, surface): panel.handheld(surface, self)


class PlayButton(PlayBricks):
    """The handheld with one button."""
    TOPIC, RECORD = "One button", "button"
    HINT = "Space: serve and hit   S: score   W: where   B: bricks   " \
           "F1: help"
    HELP = [
        "This plays like Break Up by Tomy of 1979. There are three rows of "
        "eight bricks, and no paddle that runs. The ball always comes back "
        "to one red line.",
        "Space serves the ball. When it comes down to the line, press Space "
        "again to hit it. If you are late, the ball is out. If you are too "
        "early, you hit the air and must wait a moment.",
        "Blind players hear ticks that rise while the ball comes. At the "
        "high beep you can hit. You have 0.3 seconds, or 0.2 with PRO 2.",
        "The moment of your press decides where the ball goes: each of the "
        "eight columns has its own part of that time. So listen to the "
        "note of the brick and learn your rhythm.",
        "Each brick is a point. If a column is empty, the ball goes "
        "through and bounces behind the wall, where it breaks more bricks. "
        "You have three or five balls. The display goes to 99."]
    KEYS = [("Space, Enter or an arrow", "Serve, and hit the ball"),
            ("W", "Where the ball is"),
            ("S", "The score, and how many balls are left"),
            ("B", "The bricks, column by column")]

    def setup(self):
        chosen = self.app.chosen
        self.game = OneButton(
            "PRO 1" if chosen[SKILL] == AM else "PRO 2", self.seed,
            int(chosen[BALLS]), TEMPOS[chosen[TEMPO]])

    def record_counts(self): return TEMPOS[self.app.chosen[TEMPO]] == 1

    def press(self, key):
        if key in ACT or key in ARROWS or key in (pygame.K_UP,
                                                  pygame.K_DOWN):
            self.app.be_quiet()
            if not self.game.serve():
                self.game.hit()

    def side(self, column): return (column - 3.5) / 3.5 * 1.6

    # ---- what happened ---------------------------------------------------
    def on_serve(self, way): self.app.play("arcade", "serve")
    def on_racket(self, way): self.app.play("arcade", "racket")
    def on_air(self): self.app.play("arcade", "air")

    def on_ball(self, at, up):
        if not up and at > 0:
            self.app.play("keys", "near", 3 - min(3, at))

    def on_hit_it(self): self.app.play("keys", "now")

    def on_brick(self, column, row, left):
        self.app.play("arcade", "brick", row, side=self.side(column))
        self.app.play("keys", "ball", round(column * 10 / 7), 2,
                      side=self.side(column))

    def on_behind(self, column):
        self.app.play("arcade", "side", side=self.side(column))

    def on_missed(self, balls):
        self.app.play("arcade", "missed")
        self.after = 0.6
        self.note("Out.")

    # ---- words -----------------------------------------------------------
    def bricks_text(self):
        counts = [sum(1 for c, _ in self.game.bricks if c == column)
                  for column in range(8)]
        return f"{plural(sum(counts), 'brick')}. From left to right: " \
               f"{', '.join(map(str, counts))}."

    def where_text(self):
        g = self.game
        if g.state != FLY:
            return self.what_to_do()
        if g.behind:
            return "The ball is behind the wall."
        way = "up to" if g.up else "down from"
        return f"The ball goes {way} column {g.way + 1}."

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == SERVE:
            return "Space serves."
        if g.state == DEAD:
            return "Wait for the next ball."
        return "Press Space when the ball is at the line."

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.state, g.light, len(g.bricks))

    def draw(self, panel, surface): panel.one_button(surface, self)

    @classmethod
    def learn_items(cls):
        return [("The ball comes, far away", "keys", "near", (0,), 0),
                ("The ball comes, near", "keys", "near", (2,), 0),
                ("Hit it now", "keys", "now", (), 0),
                ("You hit the air", "arcade", "air", (), 0),
                ("You hit the ball", "arcade", "racket", (), 0),
                ("You serve", "arcade", "serve", (), 0),
                ("A brick of the upper row", "arcade", "brick", (0,), 0),
                ("You miss the ball", "arcade", "missed", (), 0)]

    def try_out(self): self.game.serve()
