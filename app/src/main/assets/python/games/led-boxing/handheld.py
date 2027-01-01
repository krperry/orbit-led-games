"""Keys, words and sounds of Coleco's boxing game. See classic.py."""
import pygame

from classic import (AMATEUR, ARM, BACK, COUNT, FORWARD, LEFT, LEVELS, LIVE,
                     OVER, PRO, REACH, READY, RIGHT, ROWS, SIGNAL, Original,
                     Rules)
from original import Base
from shell import INDICATORS, plural

SKILL, BOXERS, ROUNDS = "Skill", "Boxers", "Rounds of the original"
OPTIONS = {SKILL: ((AMATEUR, PRO), AMATEUR), BOXERS: (("1", "2"), "1"),
           ROUNDS: (("10", "5", "3"), "10")}
RECORDS = {
    f"original {skill}": f"The original, {skill}: {{}} rounds won. A "
                         "knockout counts as 10." for skill in LEVELS}
PUNCH, BLOCK = "punch", "block"
ONE = {pygame.K_UP: FORWARD, pygame.K_DOWN: BACK, pygame.K_LEFT: LEFT,
       pygame.K_RIGHT: RIGHT, pygame.K_SPACE: PUNCH, pygame.K_x: BLOCK}
# Two at one keyboard: the first on the right side of it, the other on the
# left. Each sees the ring from their own end.
FIRST = {pygame.K_UP: FORWARD, pygame.K_DOWN: BACK, pygame.K_LEFT: LEFT,
         pygame.K_RIGHT: RIGHT, pygame.K_PERIOD: PUNCH,
         pygame.K_COMMA: BLOCK}
SECOND = {pygame.K_w: FORWARD, pygame.K_s: BACK, pygame.K_a: LEFT,
          pygame.K_d: RIGHT, pygame.K_f: PUNCH, pygame.K_g: BLOCK}
HELP = [
    "This plays like Coleco's Head to Head Electronic Boxing of 1981. Win "
    "more rounds than your opponent, or knock them out. There are 10 rounds "
    "of 40 seconds.",
    "The ring has 2 lanes and 9 rows. You start in your corner at the "
    "bottom, and your opponent at the top. Press Space to start a round, and "
    "wait for the bell.",
    "Each press of an arrow is one step. Up Arrow goes toward your opponent, "
    "and Down Arrow goes back. Left and Right Arrow change the lane.",
    "Space punches with your right arm. X blocks with your left arm, as long "
    "as you hold it. You cannot walk or punch while you block.",
    "You hear your opponent's feet. They come faster the closer you are. The "
    "sound comes from the left or right if they are in the other lane, and "
    "from the middle if they are in yours.",
    "Two bells in the feet mean: punch now, it can land! A knock on wood "
    "means that you are close enough, but a block is in the way. One lower "
    "bell means that you are close enough, but in the wrong lane. With none "
    "of them, step closer.",
    "From the left lane your punch reaches both lanes. From the right lane "
    "it reaches only the right one. But in the right lane you can block "
    "every punch, and in the left lane only one from the left.",
    "A rising sound is your opponent's punch. It is very fast, as on the "
    "original, so hold X before it comes. A punch pushes you back one step "
    "even if you block it. It also knocks your block down: let go of X, and "
    "press it again.",
    "A hit makes a boxer stagger for about a second. You hear a trill while "
    "your opponent staggers. Step after them with Up Arrow and hit again "
    "before it ends!",
    "In the first 3 rounds, three hits in a row knock a boxer down. So do "
    "two hits in a row, twice, if they have not hit back between. After "
    "round 3, two hits in a row are enough.",
    "Then the referee counts. The number depends on the points: the farther "
    "you are ahead, the longer your opponent stays down. At 10 it is a "
    "knockout, and the match is over.",
    "A hit is 1 point, a hit on a block is half a point, and a knockdown is "
    "3 points. Hits on a boxer who already staggers bring no points. The one "
    "with more points wins the round.",
    "The computer boxes at levels 1 to 4 as an amateur and 5 to 8 as a pro. "
    "It gets better when you win, and easier when you lose a round.",
    "To ask: S for the score, D for where both of you are, T for the time, "
    "and G for everything, also what both are doing.",
    "With two boxers, player 1 uses the arrows, Period to punch and Comma to "
    "block. Player 2 uses W, A, S and D, F to punch and G to block, and sees "
    "the ring from the other end. High bells are for player 1, and low bells "
    "for player 2. The keys 1 to 4 tell the score, the places, what both are "
    "doing, and the time.",
    "Options changes the speed, the skill, the boxers and the rounds. Game "
    f"type has the newer matches. {INDICATORS}, in Settings, turns the "
    "added sounds and speech off.",
]


def points(number: float) -> str:
    return f"{number:g}"


class Handheld(Base):
    """The part of the app that plays the original game."""
    HINT = ("Arrows: step   Space: punch   Hold X: block   D: where   "
            "S: score   F1: help")
    BUSY = (SIGNAL, LIVE, COUNT)

    def __init__(self, app, seed: int) -> None:
        super().__init__(app, Original(Rules(
            app.chosen[SKILL], int(app.chosen[BOXERS]),
            int(app.chosen[ROUNDS])), seed))
        self.two = self.game.rules.boxers == 2
        self.feet = 0.5
        self.last = ""                   # what the last round brought

    @property
    def counts(self) -> bool:
        rules = self.game.rules
        return self.pace == 1 and rules == Rules(rules.skill)

    # ---- keys ------------------------------------------------------------
    def questions(self) -> dict:
        asks = (self.score_text, self.place_text, self.doing_text,
                self.time_text)
        if self.two:
            return dict(zip((pygame.K_1, pygame.K_2, pygame.K_3,
                             pygame.K_4), asks))
        return {pygame.K_s: asks[0], pygame.K_d: asks[1],
                pygame.K_l: asks[1],
                pygame.K_p: asks[2], pygame.K_t: asks[3],
                pygame.K_g: lambda: " ".join(ask() for ask in asks)}

    def hands(self) -> tuple:
        return (FIRST, SECOND) if self.two else (ONE,)

    def press(self, key: int) -> None:
        g = self.game
        if g.state == READY:
            if key in (pygame.K_SPACE, pygame.K_RETURN):
                self.app.be_quiet()
                self.app.message = ""
                g.begin()
            return
        for who, keys in enumerate(self.hands()):
            what = keys.get(key)
            if what == PUNCH:
                g.start_punch(who)
            elif what == BLOCK:
                g.block(who, True)
            elif what:
                g.move(who, what)

    def release(self, key: int) -> None:
        for who, keys in enumerate(self.hands()):
            if keys.get(key) == BLOCK:
                self.game.block(who, False)

    def let_go(self) -> None:
        for who in range(len(self.hands())):
            self.game.block(who, False)

    # ---- time ------------------------------------------------------------
    @property
    def side(self) -> int:
        """1 if the opponent is in the lane to your right, -1 to the left."""
        you, other = self.game.boxers
        return other.lane - you.lane

    def chances(self) -> tuple[str, str]:
        """For each boxer: can a punch land, or what is in its way?"""
        g = self.game
        return tuple("" if g.gap > REACH else
                     "lane" if not g.can_hit(who) else
                     "guard" if g.covered(1 - who) else "open"
                     for who in (0, 1))

    def listen(self, seconds: float) -> None:
        g = self.game
        self.feet -= seconds
        if g.state != LIVE or self.feet > 0:
            return
        if not self.two and g.boxers[1].punch is not None:
            return                       # nothing hides a punch
        self.feet = 0.24 + 0.12 * (g.gap - REACH)
        mine, theirs = self.chances()
        self.app.play("rival", "his_feet", mine,
                      theirs if self.two else "", g.boxers[1].stagger > 0,
                      side=self.side, reach=1)

    # ---- what happened ---------------------------------------------------
    def name(self, who: int) -> str:
        if self.two:
            return f"Player {who + 1}"
        return "the computer" if who else "you"

    def on_signal(self, number):
        self.app.play("arcade", "round_starts")
        self.feet = 0.2

    def on_go(self):
        self.app.play("arcade", "one_bell")
        for who, keys in enumerate(self.hands()):    # a key already down
            if self.game.boxers[who].wants_block:
                self.game.block(who, True)

    def on_step(self, who, way):
        app, g = self.app, self.game
        if who:
            app.play("theirs", "his_step", side=self.side, reach=1)
        else:
            app.play("yours", "my_step")
            app.play("player", "my_place", g.boxers[0].row,
                     side=2 * g.boxers[0].lane - 1, reach=1)
        self.feet = min(self.feet, 0.1)

    def alone(self, who, name):
        """Only the player who did it needs to know."""
        if not who or self.two:
            self.app.play("player", name)

    def on_held(self, who):
        self.alone(who, "locked")

    def on_close(self, who):
        self.alone(who, "bump")

    def on_ropes(self, who):
        self.alone(who, "edge")

    def on_punch(self, who):
        if who:
            self.app.channels["rival"].stop()
            self.app.play("warning", "his_punch",
                          round(2 * ARM / self.pace, 3), side=self.side,
                          reach=1)
            self.feet = 6 * ARM / self.pace
        else:
            self.app.play("player", "my_punch")

    def on_block(self, who):
        if who:
            self.app.play("rival", "rival_guard", side=self.side, reach=1)
            self.feet = max(self.feet, 0.2)
        else:
            self.app.play("player", "my_guard")

    def on_block_down(self, who):
        if who:
            self.app.play("rival", "rival_guard_down", side=self.side,
                          reach=1)
            self.feet = 0.1
        else:
            self.app.play("player", "my_guard_down")

    def on_hit(self, who):
        self.app.play("arcade", "body_hit")
        self.app.play("warning", "took_one" if who else "hit_one")
        self.feet = 0.25

    def on_blocked(self, who):
        self.app.play("arcade", "glove_hit")
        self.app.play("warning", "parry" if who else "stopped")
        self.feet = 0.25

    def on_clash(self):
        self.app.play("arcade", "glove_hit")
        self.app.play("warning", "clash")
        self.feet = 0.35

    def on_steady(self, who):
        if not who and not self.two:
            self.app.play("heart", "steady_again")

    def on_down(self, who):
        app = self.app
        for name in ("warning", "rival", "player"):
            app.channels[name].stop()
        app.play("arcade", "falls", who)
        name = self.name(who)
        app.message = f"{name[0].upper()}{name[1:]} went down!"

    def on_number(self, number):
        self.app.play("arcade", "referee_counts", number)
        self.app.message = str(number)

    def on_up(self, who):
        self.app.play("arcade", "round_starts")
        self.app.message = f"Up at {self.game.last_number}. Get ready."
        self.feet = 0.2

    def on_round_over(self, number, won, a, b):
        self.app.play("arcade", "round_ends")
        if self.two:
            who = "Nobody wins" if won is None else f"Player {won + 1} wins"
        else:
            who = ("Nobody wins" if won is None else
                   "The computer wins" if won else "You win")
        one, other = (("Player 1", "Player 2") if self.two else
                      ("You", "the computer"))
        x, y = self.game.won
        self.last = (f"{who} round {number}. {one} {points(a)}, {other} "
                     f"{points(b)}. Rounds won: {x} to {y}. ")
        if self.game.state != OVER:
            self.app.announce(1.2, self.last + self.ready_text(),
                              needed=True)

    def on_over(self, winner):
        g, app = self.game, self.app
        if g.knockout:
            app.play("arcade", "champion")
            text = f"Knockout in round {g.round}! "
        else:
            app.play("arcade", "round_ends" if winner is None else
                     "champion")
            text = self.last
        text += ("The match is a draw." if winner is None else
                 f"Player {winner + 1} is the champion!" if self.two else
                 "The computer wins the match." if winner else
                 "You are the champion!")
        if not self.two and winner == 0:
            text += self.keep(f"original {g.rules.skill}",
                              10 if g.knockout else g.won[0])
        app.announce(1.6, f"{text} Press Enter for the menu.", needed=True)

    # ---- words -----------------------------------------------------------
    def ready_text(self) -> str:
        g = self.game
        if g.state != READY:
            return "The match goes on."
        level = "" if self.two else f", level {g.level}"
        return (f"Round {g.round} of {g.rules.rounds}{level}. Press Space to "
                "start.")

    def score_text(self) -> str:
        g = self.game
        one, other = (("Player 1", "player 2") if self.two else
                      ("You", "the computer"))
        a, b = g.round_score(0), g.round_score(1)
        x, y = g.won
        return (f"{one} {points(a)}, {other} {points(b)} in round {g.round} "
                f"of {g.rules.rounds}. Rounds won: {x} to {y}.")

    def place_text(self) -> str:
        g = self.game
        you, other = g.boxers
        lanes = ("left", "right")
        far = g.gap - REACH
        where = f"{plural(far, 'step')} too far apart" if far else "In reach"
        if self.two:
            return (f"{where}. Seen from player 1, player 1 is in the "
                    f"{lanes[you.lane]} lane, row {you.row + 1}, and player "
                    f"2 in the {lanes[other.lane]} lane, row "
                    f"{other.row + 1} of {ROWS}.")
        if not far:
            where += {"open": ". Your punch can land", "guard":
                      ". A block is in the way", "lane": ", but your "
                      "punch cannot land from this lane"}[self.chances()[0]]
        return (f"{where}. You are in the {lanes[you.lane]} lane, row "
                f"{you.row + 1} of {ROWS}. The computer is in the "
                f"{lanes[other.lane]} lane.")

    def doing_text(self) -> str:
        parts = []
        for who, boxer in enumerate(self.game.boxers):
            name = self.name(who)
            verb = "are" if name == "you" else "is"
            what = ("down" if self.game.down == who else
                    "staggering" if boxer.stagger else
                    "punching" if boxer.punch is not None else
                    "blocking" if boxer.blocking else "ready")
            parts.append(f"{name[0].upper()}{name[1:]} {verb} {what}.")
        return " ".join(parts)

    def time_text(self) -> str:
        return (f"{plural(int(self.game.clock + 0.99), 'second')} left in "
                f"round {self.game.round}.")

    def go_on_text(self) -> str:
        if self.game.state == COUNT:
            return "The referee is counting."
        return super().go_on_text()

    def score_line(self) -> str:
        return f"{self.score_text()}   {self.time_text()}"

    def prompt(self) -> str:
        return {READY: "Space: start the round", SIGNAL: "Get ready",
                OVER: "Enter: menu"}.get(self.game.state, "")

    def what_to_do(self) -> str:
        if self.game.state != LIVE:
            return self.go_on_text()
        if self.two:
            return ("Player 1: arrows, Period to punch, Comma to block. "
                    "Player 2: W, A, S and D, F to punch, G to block. Punch "
                    "when you hear your two bells.")
        return ("Press Up Arrow until the feet are fast. When you hear two "
                "bells in them, press Space to punch. One bell means: change "
                "your lane. Hold X to block.")

    # ---- lessons and picture ---------------------------------------------
    @staticmethod
    def learn_items() -> list[tuple]:
        def feet(words, *details, side=0):
            return (f"The opponent's feet, {words}", "rival", "his_feet",
                    details, (side, 1))
        return [
            ("Your step", "yours", "my_step", (), 0),
            ("Your place in the left lane, in your corner", "player",
             "my_place", (0,), (-1, 1)),
            ("Your place in the right lane, in the middle of the ring",
             "player", "my_place", (4,), (1, 1)),
            ("The opponent's step", "theirs", "his_step", (), 0),
            feet("in your lane", "", "", False),
            feet("in the lane to your left", "", "", False, side=-1),
            feet("in the lane to your right", "", "", False, side=1),
            feet("and your punch can land", "open", "", False),
            feet("and a block stops your punch", "guard", "", False),
            feet("close enough, but change your lane", "lane", "", False),
            feet("while they stagger: hit again", "open", "", True),
            feet("and player 2 can land a punch", "", "open", False),
            ("The opponent punches", "warning", "his_punch",
             (round(2 * ARM, 3),), 0),
            ("The opponent blocks", "rival", "rival_guard", (), 0),
            ("The opponent's block goes down", "rival", "rival_guard_down",
             (), 0),
            ("You punch", "player", "my_punch", (), 0),
            ("Your block goes up", "player", "my_guard", (), 0),
            ("Your block goes down", "player", "my_guard_down", (), 0),
            ("A hit, on the original", "arcade", "body_hit", (), 0),
            ("You hit the opponent", "warning", "hit_one", (), 0),
            ("The opponent hits you", "warning", "took_one", (), 0),
            ("A hit on a block, on the original", "arcade", "glove_hit", (),
             0),
            ("You blocked a punch", "warning", "parry", (), 0),
            ("The opponent blocked your punch", "warning", "stopped", (), 0),
            ("Two punches meet", "warning", "clash", (), 0),
            ("You no longer stagger", "heart", "steady_again", (), 0),
            ("The ropes", "player", "edge", (), 0),
            ("You cannot come closer", "player", "bump", (), 0),
            ("You cannot do that while you block", "player", "locked", (),
             0),
            ("You go down", "arcade", "falls", (0,), 0),
            ("The opponent goes down", "arcade", "falls", (1,), 0),
            ("The referee counts", "arcade", "referee_counts", (4,), 0),
            ("Get ready", "arcade", "round_starts", (), 0),
            ("The bell: box!", "arcade", "one_bell", (), 0),
            ("The end of a round", "arcade", "round_ends", (), 0),
            ("The champion", "arcade", "champion", (), 0)]

    def board_view(self) -> tuple:
        g = self.game
        return (g.state, g.round, *g.won, g.number, int(g.clock + 0.99),
                g.ticks // 12 % 2, *((b.row, b.lane, b.arm, b.blocking,
                                      b.score) for b in g.boxers))

    def draw_board(self, surface: pygame.Surface) -> None:
        self.app.panel.original(surface, self.game, self.two)

    def try_out(self) -> None:
        self.game.begin()
