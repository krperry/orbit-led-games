"""Tennis with running, table tennis and the practice."""
import pygame

from classic import FAR, NEAR
from game import (CROSS_LEFT, CROSS_RIGHT, DEAD, FLY, LOB, PACES, POWER,
                  ROWS, SERVE, STRAIGHT, Rally)
from handheld import AGAINST, PEOPLE, TWO, PlayTennis
from players import ACT, LEVEL_OPTION, OVER
from scoring import Race, Tennis
from shell import plural

PACE = "Ball speed"
OPTIONS = {PEOPLE: ((AGAINST, TWO), AGAINST), **LEVEL_OPTION,
           PACE: (tuple(PACES), "slow")}
LANES = ("far left", "left", "middle", "right", "far right")
SHOTS = {**dict.fromkeys((*ACT, pygame.K_UP), STRAIGHT),
         pygame.K_z: CROSS_LEFT, pygame.K_x: POWER, pygame.K_c: CROSS_RIGHT,
         pygame.K_v: LOB}
KINDS = {"short": lambda: Race(7), "table": lambda: Race(11),
         "small set": lambda: Tennis(3, True),
         "set": lambda: Tennis(6, True)}


class PlayRally(PlayTennis):
    TOPIC = "The new games"
    HINT = ("Left, Right: run   Space: hit   Z, C: hit to the left, right   "
            "X: power   V: lob   S: score   F1: help")
    HELP = [
        "In these games you run. There are five lanes. Left and Right Arrow "
        "take you one lane to the side, and Space hits the ball straight. "
        "You must stand in the lane where the ball arrives.",
        "When the other side hits, a falling tone tells you at once the "
        "lane where the ball will arrive: low is left and high is right. "
        "The same place is marked in the picture. Your own steps make a "
        "thin beep of the same height, so go until the two are alike.",
        "Then three quick beeps say that the ball is at your end: hit it. "
        "If you hit the air, your racket needs a moment.",
        "Z hits two lanes to the left, and C two lanes to the right. X is a "
        "power shot: faster, and the computer misses it more often. V is a "
        "lob: slow, and it lands in any lane.",
        "The short game goes to 7 points and table tennis to 11, both with "
        "a lead of two, and the serve changes after every two points. The "
        "short set goes to 3 games and the full set to 6, with a tie-break "
        "to 7 points.",
        "Two players: the near side runs with Left and Right Arrow, hits "
        "straight with Up Arrow, and away from the other player with Down "
        "Arrow. The far side runs with A and D, and hits with F and R."]
    KEYS = [("Left and Right Arrow", "Run one lane, or A and D alone"),
            ("Space, Enter or Up Arrow", "Hit straight, and serve"),
            ("Z and C", "Hit to the left and to the right"),
            ("X", "A power shot"), ("V", "A lob"),
            ("Down Arrow", "Hit away from the other player"),
            ("F and R", "Far side: hit straight, and away"),
            ("S", "The points"), ("G", "The games"),
            ("W", "Where you and the ball are")]

    def setup(self, kind="short", practice=0):
        chosen = self.app.chosen
        self.kind = kind
        self.game = Rally(KINDS[kind](), 1 if self.alone or practice else 2,
                          self.level, chosen[PACE], self.seed,
                          practice)
        self.RECORD = "rally" if self.alone and not practice else ""

    @property
    def alone(self):
        return super().alone or bool(self.how.get("practice"))

    def server(self): return self.game.server

    def press(self, key):
        g = self.game
        if g.state == SERVE and self.hears(g.server):
            self.app.be_quiet()
        near = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1}
        far = {pygame.K_a: -1, pygame.K_d: 1}
        if self.alone:
            near |= far
        if key in near:
            g.move(NEAR, near[key])
        elif key in far:
            g.move(FAR, far[key])
        elif key in SHOTS:
            g.hit(NEAR, SHOTS[key])
        elif key == pygame.K_DOWN:
            g.hit(NEAR, self.away(NEAR))
        elif key in (pygame.K_f, pygame.K_r) and not self.alone:
            g.hit(FAR, STRAIGHT if key == pygame.K_f else self.away(FAR))

    def away(self, side):
        """The side with more room beside the other player."""
        other, lane = self.game.at[1 - side], self.game.at[side]
        return CROSS_LEFT if (other, lane) > (2, 1) else CROSS_RIGHT

    # ---- what happened ---------------------------------------------------
    def side(self, lane): return (lane - 2) * 1.2

    def on_to_serve(self, side, lane):
        g = self.game
        if g.practice:
            return
        if side == g.computer:
            self.log.append("The computer serves.")
            return
        self.after = max(self.after, 0.2)
        who = "You serve" if self.alone else f"{self.who(side)} serves"
        key = "Space" if side == NEAR else "F"
        self.note(f"{who} with {key}.", log=False)

    def on_moved(self, side, lane):
        self.app.play("keys", "lane", lane, side=self.side(lane))

    def on_edge(self, side): self.app.play("keys", "edge")
    def on_air(self, side): self.app.play("arcade", "air")

    def on_served(self, side, aim): self.on_hit(side, aim, STRAIGHT)

    def on_hit(self, side, aim, shot):
        self.app.play("arcade", "racket", side)
        if self.hears(1 - side) and not (self.game.practice
                                         and side == NEAR):
            self.app.play("keys", "aim", aim, side=self.side(aim))

    def on_ball(self, lane, row, other, at_end):
        side = self.side(lane)
        near = self.hears(other)
        if near and at_end:
            self.app.play("keys", "hit_now", lane, side=side)
        elif abs(row - (0 if other else ROWS - 1)) < ROWS - 3:
            half = row > 4 if other == NEAR else row < 4
            self.app.play("keys", "ball", lane, near and half, side=side)

    def on_missed(self, side): self.app.play("arcade", "missed")

    def on_point(self, side, won, hits):
        self.app.play("arcade", "missed")
        self.on_point_won(side, won)
        self.after = 0.5
        if won != "match":
            who = "You win the point." if self.alone and side == NEAR else \
                f"Point for the {self.names[side]}."
            self.tell(f"{who} {self.point_words(won)}")

    def on_game_over(self, side):
        g = self.game
        mine = side == NEAR or not self.alone
        self.app.play("keys", "win" if mine else "lose")
        self.after = 1.0
        won = "You win" if self.alone and mine else \
            f"The {self.names[side]} wins"
        counts = getattr(g.score, "games", g.score.points)
        self.note(f"{won}, {max(counts)} to {min(counts)}. The longest "
                  f"rally had {plural(g.longest, 'return')}."
                  + (self.keep(g.longest) if g.longest else ""))

    def on_practice_over(self):
        g = self.game
        self.app.play("keys", "win")
        self.after = 0.8
        self.note(f"You returned {g.good} of {g.tried} balls.")

    # ---- words -----------------------------------------------------------
    def score_text(self):
        g = self.game
        if g.practice:
            return f"{g.good} returned of {g.tried}."
        return super().score_text()

    def games_text(self):
        return "This is the practice." if self.game.practice \
            else super().games_text()

    def where_text(self):
        g = self.game
        text = f"You stand {self.lane_text(g.at[NEAR])}." if self.alone \
            else " ".join(f"{self.who(i)} {self.lane_text(g.at[i])}."
                          for i in (0, 1))
        if g.state == FLY:
            half = "near" if g.row > 4 else "far"
            text += f" The ball is {self.lane_text(g.lane)} in the {half} " \
                    f"half, and goes {self.lane_text(g.aim)}."
        return text

    def lane_text(self, lane):
        name = LANES[lane]
        return ("in the " if name == "middle" else "on the ") + name

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == SERVE and self.hears(g.server):
            return "Serve with Space." if g.server == NEAR \
                else "Far side: serve with F."
        if g.state == FLY and self.hears(1 - g.hitter):
            return f"The ball goes {self.lane_text(g.aim)}."
        return "Get ready."

    def score_line(self):
        g = self.game
        return self.score_text() if g.practice else \
            f"{self.score_text()}   {self.games_text()}   Rally {g.hits}"

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.state, g.lane, g.row, *g.at,
                g.hitter if g.state == FLY else -1,
                g.state == DEAD)

    def draw(self, panel, surface):
        panel.court(surface, self.game, self.kind == "table")

    @classmethod
    def learn_items(cls):
        return [
            *super().learn_items(),
            *((f"The ball will arrive {where}", "keys", "aim", (lane,),
               (lane - 2) * 1.2) for lane, where in enumerate((
                   "on the far left", "on the left", "in the middle",
                   "on the right", "on the far right"))),
            ("You step to the left lane", "keys", "lane", (1,), -1.2),
            ("You step to the right lane", "keys", "lane", (3,), 1.2),
            ("There is no lane farther out", "keys", "edge", (), 0)]

    def try_out(self):
        if self.game.state == SERVE:
            self.game.hit(NEAR)
