"""Keys, words and sounds of the electronic tennis of 1980."""
import pygame

from classic import (DEAD, FAR, FLY, LEFT, MIDDLE, NEAR, RIGHT, SERVE, TOSS,
                     Court, button)
from players import ACT, OVER, Play

PEOPLE, MODE, COURT = "Players", "Skill", "Court"
AGAINST, TWO = "1, against the computer", "2, or 4 in doubles"
SINGLES, DOUBLES = "singles", "doubles"
MINE = {pygame.K_LEFT: LEFT, pygame.K_DOWN: MIDDLE, pygame.K_UP: MIDDLE,
        **dict.fromkeys(ACT, MIDDLE), pygame.K_RIGHT: RIGHT}
ITS = {pygame.K_a: LEFT, pygame.K_x: MIDDLE, pygame.K_d: RIGHT}
PLACE = {LEFT: 0, MIDDLE: 2, RIGHT: 4}   # as heights of the sounds
KEY_NAMES = ({LEFT: "Left Arrow", RIGHT: "Right Arrow"},
             {LEFT: "A", RIGHT: "D"})


class PlayTennis(Play):
    """What the original and the new games share."""
    COUNT_IN = True

    @property
    def alone(self) -> bool:
        return self.app.chosen[PEOPLE] != TWO

    @property
    def names(self) -> tuple[str, str]:
        return ("You", "computer") if self.alone else (
            "near side", "far side")

    def who(self, side: int) -> str:
        return self.names[side].capitalize()

    def hears(self, side: int) -> bool:
        """Is there a player at this side who needs the signals?"""
        return side == NEAR or not self.alone

    def tell(self, text: str) -> None:
        """Say it at once if the computer serves next, or else together
        with the call to serve."""
        g = self.game
        if g.moving and g.state != OVER and not self.hears(self.server()):
            self.log.append(text)
            self.app.message = text
            self.app.announce(0.3, text, needed=True)
        else:
            self.note(text)

    def server(self) -> int: return self.game.score.server

    def busy(self): return self.game.moving
    def prompt(self): return self.what_to_do()

    def on_point_won(self, side, won):
        """The sounds of a point, a game or a match."""
        mine = side == NEAR or not self.alone
        if won == "point":
            self.app.play("arcade", "point", mine)
        elif won == "game":
            self.app.play("arcade", "game_won", mine)

    def point_words(self, won):
        score = self.game.score
        if won == "game":
            return f"Game. {self.games_text()}"
        return score.words(self.names)

    def score_text(self):
        return self.game.score.words(self.names)

    def games_text(self):
        text = self.game.score.games_words(self.names)
        return text[0].upper() + text[1:]

    def questions(self):
        return {pygame.K_s: self.score_text, pygame.K_g: self.games_text,
                pygame.K_w: self.where_text}

    def ready_text(self): return f"{self.app.line}."

    @classmethod
    def learn_items(cls):
        return [
            ("The ball in your half, left", "keys", "ball", (0, True), -1.5),
            ("The ball in your half, middle", "keys", "ball", (2, True), 0),
            ("The ball in your half, right", "keys", "ball", (4, True), 1.5),
            ("The ball in the other half, middle", "keys", "ball",
             (2, False), 0),
            ("The ball is at your end on the left: hit it", "keys",
             "hit_now", (0,), -1.5),
            ("The ball is at your end in the middle", "keys", "hit_now",
             (2,), 0),
            ("The ball is at your end on the right", "keys", "hit_now",
             (4,), 1.5),
            ("Your racket", "arcade", "racket", (0,), 0),
            ("The other racket", "arcade", "racket", (1,), 0),
            ("You hit the air", "arcade", "air", (), 0),
            ("The ball was missed", "arcade", "missed", (), 0),
            ("Your point", "arcade", "point", (True,), 0),
            ("A point for the other side", "arcade", "point", (False,), 0),
            ("Your game", "arcade", "game_won", (True,), 0),
            ("A game for the other side", "arcade", "game_won", (False,),
             0)]


class PlayOriginal(PlayTennis):
    TOPIC, RECORD = "The original game", "original"
    HINT = ("Left, Down, Right: the three buttons   S: points   G: games   "
            "W: where the ball is   F1: help")
    HELP = [
        "This plays like Entex's Electronic Tennis of 1980. You are at the "
        "near end, and the computer or another person at the far end. Each "
        "side has three buttons: left, middle and right.",
        "To serve, press the button of the side where the ball waits: at "
        "first Right Arrow. The ball goes up. When it lights again and "
        "beeps, press the same button once more. Too early goes into the "
        "net, and too late is out. You have two tries.",
        "When the ball comes, press the button for its part of the court: "
        "Left Arrow, Down Arrow for the middle, or Right Arrow. For blind "
        "players low ticks mean left, middle ones the middle, and high "
        "ones right.",
        "Ticks are full and round when the ball is in your half. You may "
        "hit it at any light there. It is easiest at your end, where you "
        "hear three quick beeps. Near the net the time is very short, but "
        "the other side has less time too. Early is a net ball and late is "
        "out.",
        "Points are love, 15, 30 and 40. At deuce you need a lead of two. "
        "Six games with a lead of two win the set. The serve changes after "
        "each game.",
        "Two players sit at one keyboard. The far side has A, X and D. In "
        "doubles the lanes at the sides count too, and four can play: each "
        "one takes a button, and both the middle one. PRO is faster than "
        "AM."]
    KEYS = [("Left Arrow", "The left button"),
            ("Down Arrow, Up Arrow, Space or Enter", "The middle button"),
            ("Right Arrow", "The right button"),
            ("A, X and D", "The buttons of the far side, for two players"),
            ("S", "The points"), ("G", "The games"),
            ("W", "Where the ball is")]
    showing = 0.0                        # the display shows the games

    def setup(self):
        chosen = self.app.chosen
        self.game = Court(1 if self.alone else 2, chosen[COURT] == DOUBLES,
                          chosen[MODE], self.seed)
        if not self.alone:
            self.RECORD = ""

    def press(self, key):
        g = self.game
        for side, keys in ((NEAR, MINE), (FAR, ITS)):
            if key not in keys or side == g.machine:
                continue
            if g.state == SERVE and keys[key] == MIDDLE:
                self.showing = 2.0       # as on the handheld
                self.say(self.games_text())
            else:
                if g.state == SERVE:
                    self.app.be_quiet()
                g.press(side, keys[key])

    def listen(self, seconds):
        self.showing = max(0.0, self.showing - seconds)

    # ---- what happened ---------------------------------------------------
    def serve_key(self):
        g = self.game
        return KEY_NAMES[g.score.server][button(g.column)]

    def on_to_serve(self, side, which, tries):
        if side == self.game.machine:
            if tries == 0 and self.game.ticks < 5:
                self.tell("The computer serves.")
            return
        self.after = max(self.after, 0.2)
        first = "" if tries == 0 else "Second serve. "
        who = "You serve" if self.alone else f"{self.who(side)} serves"
        self.note(f"{first}{who} with {self.serve_key()}.", log=False)

    def on_wrong_button(self, which):
        self.app.play("keys", "refused")
        self.say(f"Serve with {self.serve_key()}.")

    def on_toss(self, side): self.app.play("arcade", "toss")

    def on_hit_it(self, side, column):
        if self.hears(side):
            self.app.play("keys", "now")

    def on_serve(self, side, column):
        self.app.play("arcade", "racket", side)

    on_hit = on_serve

    def on_ball(self, column, row, at_end, close):
        g = self.game
        place, side = PLACE[button(column)], (column - 3) / 1.3
        near = close and self.hears(1 - g.hitter)
        if near and at_end:
            self.app.play("keys", "hit_now", place, side=side)
        else:
            self.app.play("keys", "ball", place, near, side=side)

    def on_air(self, side): self.app.play("arcade", "air")
    def on_net(self, side): self.app.play("arcade", "net")
    def on_long(self, side): self.app.play("arcade", "long")
    def on_missed(self, side): self.app.play("arcade", "missed")

    def on_fault(self, why, count):
        self.app.play("arcade", "missed" if why == "missed" else why)
        self.after = 0.4
        if count == 1:
            self.tell({"net": "Net.", "long": "Out.",
                       "missed": "Not hit."}[why])

    def on_point(self, side, why, won):
        self.on_point_won(side, won)
        self.after = 0.5
        what = {"net": "Into the net.", "long": "Out.",
                "missed": "Missed.", "double fault": "Double fault."}[why]
        if won != "match":
            self.tell(f"{what} {self.point_words(won)}")

    def on_game_over(self, side):
        mine = side == NEAR or not self.alone
        self.app.play("keys", "win" if mine else "lose")
        self.after = 1.0
        a, b = self.game.score.games
        won = "You win" if self.alone and mine else \
            f"The {self.names[side]} wins"
        self.note(f"{won} the set, {max(a, b)} to {min(a, b)}."
                  + (self.keep(a - b) if self.alone and mine else ""))

    # ---- words -----------------------------------------------------------
    def where_text(self):
        g = self.game
        if g.state in (SERVE, TOSS):
            return f"{self.who(g.score.server)} to serve, " \
                   f"{button(g.column)} side."
        if g.state != FLY:
            return "The ball is not in play."
        half = "far" if g.row < 6 else "near"
        return f"The ball is on the {button(g.column)}, in the {half} half."

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == SERVE and self.hears(g.score.server):
            return f"Serve with {self.serve_key()}."
        if g.state == TOSS and self.hears(g.score.server):
            return f"{self.serve_key()} when the ball lights again."
        return "Return the ball with Left, Down or Right Arrow."

    def score_line(self):
        score = self.game.score
        return (f"{score.words(self.names)}   "
                f"{self.games_text()}   {self.app.chosen[MODE]}")

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.state, g.column, g.row,
                g.ticks // 10 if g.state in (TOSS, DEAD) else 0,
                self.showing > 0)

    def draw(self, panel, surface):
        panel.handheld(surface, self.game, self.showing > 0)

    @classmethod
    def learn_items(cls):
        return [*super().learn_items(),
                ("The ball goes up to serve", "arcade", "toss", (), 0),
                ("Hit it now, to serve", "keys", "now", (), 0),
                ("The ball is in the net", "arcade", "net", (), 0),
                ("The ball is out", "arcade", "long", (), 0)]

    def try_out(self):
        self.game.press(NEAR, RIGHT)
