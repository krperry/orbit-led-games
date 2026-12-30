"""Brick Bounce and its practice: keys, words and sounds."""
import pygame

from classic import SERVE
from game import SPEEDS, WIDTHS, Bounce, Guess
from handheld import MOVES, SLIDE, PlayPaddle
from players import OVER
from shell import plural

SPEED, WIDTH, BRICKS, GIFT, WALL = (
    "Ball speed", "Paddle width", "Bricks", "Gifts", "Wall pattern")
KINDS = {"all soft": "plain", "some hard": "hard",
         "hard and steel": "steel"}
CHANCE = "by chance"
OPTIONS = {SPEED: (tuple(SPEEDS), "regular"),
           WIDTH: (tuple(WIDTHS), "regular"),
           BRICKS: (tuple(KINDS), "all soft"), GIFT: (("off", "on"), "off"),
           WALL: ((CHANCE, *"123456789"), CHANCE)}


class PlayBounce(PlayPaddle):
    TOPIC = "The new games"
    HINT = "Left and Right: paddle   Space: serve   S: score   W: where   " \
           "B: bricks   F1: help"
    HELP = [
        "Brick Bounce has eleven columns, a wider paddle and new walls. "
        "Space serves. Left and Right Arrow move the paddle.",
        "You hear where the ball will land, as in the original: a falling "
        "tone that ends at the note of the column. Your steps beep with "
        "the note of your place, and a bell rings when the paddle covers "
        "the ball's place.",
        "Where the ball hits the paddle matters. The ends send it to their "
        "side, and the middle lets it go on. The narrow paddle turns the "
        "ball when it moves.",
        "Stages: clear a wall for ten points more, and the next one comes. "
        "In Moving wall the rows run to the left and right. In Endless a "
        "new row pushes the others down after each six hits; if they come "
        "too low, the game ends. Two balls fly at once in the game of that "
        "name, and the second one buzzes.",
        "Bricks in higher rows give more points. Hard bricks need two "
        "hits, and steel never breaks. With gifts, a brick may give a wide "
        "paddle, a slow ball or another ball. A wall pattern with a number "
        "is always the same.",
        "Catch only drops balls, ten of them. In Where will it land, the "
        "ball stands still: W tells its place and its way. Go to the "
        "column where it will land and press Space."]
    KEYS = PlayPaddle.KEYS

    def setup(self, kind="stages"):
        chosen = self.app.chosen
        number = chosen[WALL]
        self.game = Bounce(
            kind, self.seed, chosen[SPEED], chosen[WIDTH],
            KINDS[chosen[BRICKS]], chosen[GIFT] == "on",
            chosen[MOVES] == SLIDE, 0 if number == CHANCE else int(number))
        self.RECORD = "" if kind == "catch" else kind

    # ---- what happened ---------------------------------------------------
    def on_crack(self, x, y, left):
        self.app.play("arcade", "crack", side=self.side(x))

    def on_steel(self, x):
        self.app.play("arcade", "steel", side=self.side(x))

    def on_one_missed(self, x):
        self.app.play("arcade", "one_missed", side=self.side(x))

    def on_new_row(self, deepest):
        self.app.play("arcade", "new_row")
        if deepest >= 7:
            self.app.announce(0.3, "The bricks are low.", needed=False)

    def on_too_deep(self):
        self.note("The bricks came too low.")

    def on_gift(self, gift):
        self.app.play("arcade", "gift")
        text = {"wide": "Wide paddle.", "slow": "Slow ball.",
                "ball": "One more ball."}[gift]
        self.app.announce(0.3, text, needed=True)

    def on_gift_ends(self, gift): self.app.play("keys", "unmark")

    def on_game_over(self, score):
        if self.game.kind != "catch":
            super().on_game_over(score)
            return
        self.app.play("arcade", "over")
        self.after = 0.9
        self.note(f"The end. You caught {score} of {self.game.count}.")

    def score_text(self):
        g = self.game
        if g.kind == "catch":
            return f"{g.caught} caught, {plural(g.balls, 'ball')} to come."
        stage = f"Stage {g.stage}. " if g.kind != "endless" else ""
        return stage + super().score_text()

    def score_line(self):
        g = self.game
        if g.kind == "catch":
            return f"Caught {g.caught}   Balls {g.balls}"
        return f"Stage {g.stage}   {super().score_line()}"

    def what_to_do(self):
        if self.game.state == SERVE and self.game.kind == "catch":
            return "Space drops a ball."
        return super().what_to_do()

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.stage, sum(
            c for c, _ in g.field.bricks))

    def draw(self, panel, surface): panel.modern(surface, self)

    @classmethod
    def learn_items(cls):
        return [*super().learn_items(),
                ("The second ball will land in the middle", "keys", "lands",
                 (5, True), 0),
                ("A hard brick, first hit", "arcade", "crack", (), 0),
                ("Steel", "arcade", "steel", (), 0),
                ("One of two balls is lost", "arcade", "one_missed", (), 0),
                ("A new row pushes down", "arcade", "new_row", (), 0),
                ("A gift", "arcade", "gift", (), 0)]


class PlayGuess(PlayBounce):
    """Where will it land? Nothing moves by itself."""
    COUNT_IN = False
    HINT = "W: the ball   Left and Right: go   Space: here   F1: help"

    def setup(self):
        self.game, self.RECORD = Guess(8, self.seed), ""
        self.game.columns = self.game.field.columns

    def on_paddle(self, center):
        self.app.play("keys", "step", self.place(center), False,
                      side=self.side(center))

    def ball_text(self) -> str:
        ball = self.game.ball
        way = {1: "one column in two rows", 2: "one column in each row"}[
            abs(ball.slant)]
        return f"The ball is in {self.column_name(ball.x)}, " \
               f"{plural(self.game.field.rows - 1 - ball.y, 'row')} above " \
               f"the paddle. It falls to the " \
               f"{'left' if ball.slant < 0 else 'right'}, {way}."

    def on_question(self, number):
        ball = self.game.ball
        self.app.play("keys", "lands", self.place(ball.x), True,
                      side=self.side(ball.x))
        self.after = 0.4
        self.note(f"Question {number}. {self.ball_text()}", log=False)

    def on_answered(self, off, answer):
        self.app.play("arcade", "point" if off == 0 else "bad")
        self.after = 0.4
        name = self.column_name(answer)
        self.note(f"Right, {name}." if off == 0 else
                  f"{'Close' if off == 1 else 'No'}: {name}.")

    def on_game_over(self, good):
        self.app.play("arcade", "win")
        self.after = 0.9
        self.note(f"{good} of {self.game.count} were right.")

    def where_text(self):
        return f"{self.ball_text()} You are in " \
               f"{self.column_name(self.game.paddle)} of 11."

    def questions(self): return {pygame.K_w: self.where_text}

    def what_to_do(self):
        if self.game.state == OVER:
            return "Press Enter for the menu."
        return "Go to the column where it will land, and press Space."

    def score_line(self):
        g = self.game
        return f"Question {g.asked} of {g.count}   Right {g.good}"

    def board_view(self):
        g = self.game
        return (*super(PlayPaddle, self).board_view(), g.asked, g.paddle)

    def let_go(self): ...
