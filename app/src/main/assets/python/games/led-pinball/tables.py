"""The tables with a rolling ball, the time game and the practice."""
from game import LEFT, MOVING, READY, RIGHT, TABLES, Pinball
from handheld import LEFTS, PlayBall
from players import OVER
from shell import plural

PACE, BOUNCE, HOLDING, BALLS = ("Ball speed", "Walls", "Flippers",
                                "Balls in a game")
SPEEDS = {"slow": 0.55, "regular": 0.8, "fast": 1.05}
WALLS = {"soft": 0.4, "regular": 0.55, "lively": 0.75}
OPTIONS = {PACE: (tuple(SPEEDS), "regular"),
           BOUNCE: (tuple(WALLS), "regular"),
           HOLDING: (("one tap", "up while held"), "one tap"),
           BALLS: (("3", "5"), "3")}


class PlayTable(PlayBall):
    TOPIC = "The new tables"
    HINT = ("Left, Right: flippers   Space: shooter   F: stop   S: score   "
            "T: what is lit   W: where   F1: help")
    HELP = [
        "On these tables the ball rolls and bounces. Hold Space and let go "
        "to shoot: four rising tones tell the power. You have three balls, "
        "or five.",
        "Left and Right Arrow are the flippers. Two low beeps mean that the "
        "ball can be hit with the left one, and one high beep means the "
        "right one. An early press sends the ball up on the same side, and "
        "a late one across the table.",
        "The ball ticks all the time. The ticks are high when it is high "
        "up, and come faster when it is near the flippers. You also hear "
        "from which side they come.",
        "Bumpers throw the ball away. Targets go dark when they are hit, "
        "and all of them together bring a bonus and light up again. Lanes "
        "bring points when the ball rolls through.",
        "Comet has three bumpers, four stars at the sides and three lanes. "
        "Harbor has a big lighthouse, two buoys and four ships at the top. "
        "Crystal has three crystals, three rocks, a cavern and two tunnels.",
        "In the time game you have two minutes and as many balls as you "
        "need. In the practice slow balls fall on the flippers, and you "
        "hear if you pressed early or late.",
        "F, for freeze, stops the ball at any time and tells the table. F "
        "again counts you in and goes on."]
    KEYS = PlayBall.KEYS

    def setup(self, table="Comet", seconds=0, practice=False):
        chosen = self.app.chosen
        self.game = Pinball(
            TABLES[table], self.seed,
            SPEEDS["slow" if practice else chosen[PACE]],
            WALLS["regular" if practice else chosen[BOUNCE]],
            10 if practice else int(chosen[BALLS]), seconds, practice)
        usual = chosen[BOUNCE] == "regular" and chosen[BALLS] == "3"
        self.RECORD = "" if practice or not usual else (
            "timed" if seconds else table.lower())
        self.next_tick = 0.0

    # ---- keys ------------------------------------------------------------
    def flip(self, side):
        self.game.flip(side, self.app.chosen[HOLDING] == "up while held")

    def release(self, key):
        super().release(key)
        self.game.let_go(LEFT if key in LEFTS else RIGHT)

    def let_go(self):
        super().let_go()
        for side in (LEFT, RIGHT):
            self.game.let_go(side)

    # ---- the ball by ear -------------------------------------------------
    def side(self):
        return (self.game.x - 4.15) / 1.4

    def listen(self, seconds):
        g = self.game
        self.next_tick -= seconds
        if g.state != MOVING or self.next_tick > 0:
            return
        above = max(0.0, min(13.0, 13 - g.y))
        self.next_tick = 0.1 + above * 0.022
        if not g.zone:                   # the other signal must be heard
            self.app.play("keys", "ball", round(above * 8 / 13),
                          side=self.side())

    def on_near(self, side):
        self.app.play("keys", "ready", side, True,
                      side=-2.0 if side == LEFT else 2.0)
        self.next_tick = 0.15

    # ---- what happened ---------------------------------------------------
    def on_turn(self, ball):
        g = self.game
        self.after = max(self.after, 0.2)
        if g.practice:
            return
        self.note(("" if g.timed else f"Ball {ball}. ") + self.shoot_text(),
                  log=False)

    def on_hit(self, side, along):
        if self.game.practice:
            when = ("early, so it goes up on the same side" if along < 0.35
                    else "late, so it goes across" if along > 0.7
                    else "in the middle")
            self.app.message = f"Hit, {when}."
            self.app.announce(0.3, self.app.message, needed=True)

    def on_bumper(self, number, name):
        self.app.play("arcade", "bumper", number, False)

    def on_target(self, name):
        self.app.play("arcade", "target")
        self.log.append(f"The {name} is out.")

    def on_dark_target(self, name): self.app.play("arcade", "beep", 220)
    def on_lane(self, name): self.app.play("arcade", "lane")

    def on_all_targets(self, bonus):
        self.app.play("arcade", "bonus")
        self.log.append(f"All targets: {bonus} points!")

    def on_came_back(self):
        self.note(f"The ball came back. {self.shoot_text()}")

    def on_freed(self): self.app.play("arcade", "kicked")

    def on_time_left(self, seconds):
        self.app.play("menu", "count_in", seconds == 1)
        if seconds >= 10:
            self.app.announce(0.1, f"{seconds} seconds.", needed=False)

    def on_lost(self, ball):
        g = self.game
        self.app.play("arcade", "drain")
        self.after = 0.6
        if not g.practice:
            self.note(f"The ball is out. Score {g.score}.")

    def on_game_over(self):
        g = self.game
        self.app.play("keys", "win")
        self.after = 1.0
        if g.practice:
            self.note(f"{plural(g.balls, 'ball')}, and you hit "
                      f"{g.good} times.")
        else:
            self.note(f"The game is over with {g.score} points."
                      + (self.keep(g.score) if g.score else ""))

    # ---- words -----------------------------------------------------------
    def score_text(self):
        g = self.game
        if g.practice:
            return f"Ball {g.ball} of {g.balls}. {g.good} hits."
        return f"{g.score} points, " + (
            f"{round(g.left)} seconds left." if g.timed else
            f"ball {g.ball} of {g.balls}.")

    def table_text(self):
        g = self.game
        left = [t.name for t in g.table.targets if t.name not in g.dark]
        return f"Lit targets: {', '.join(left)}."

    def where_text(self):
        g = self.game
        if g.state == READY or not g.inside:
            return "The ball is in the shooter lane."
        side = ("left" if g.x < 2.8 else "right" if g.x > 5.5
                else "in the middle")
        high = ("high up" if g.y < 5 else "in the middle of the table"
                if g.y < 10 else "near the flippers")
        way = "falling" if g.vy > 0 else "rising"
        return f"The ball is {side}, {high}, and {way}."

    def score_line(self):
        g = self.game
        if g.practice:
            return f"Ball {g.ball} of {g.balls}   Hits {g.good}"
        return f"Score {g.score}   " + (
            f"Time {round(g.left)}" if g.timed else
            f"Ball {g.ball} of {g.balls}")

    def what_to_do(self):
        if self.game.practice and self.game.state != OVER:
            return "Press Left or Right Arrow when you hear the beeps."
        return super().what_to_do()

    def ready_text(self):
        return f"{self.app.line}." + (
            f" {self.what_to_do()}" if self.how.get("practice") else "")

    def draw(self, panel, surface):
        panel.table(surface, self.game)

    @classmethod
    def learn_items(cls):
        return [*super().learn_items(),
                ("All targets", "arcade", "bonus", (), 0),
                ("A target that is dark already", "arcade", "beep", (220,),
                 0),
                ("A ball that lay still is thrown", "arcade", "kicked", (),
                 0)]

    def try_out(self):
        self.game.shoot_down()
        self.game.update(0.3)
        self.game.shoot_up()


