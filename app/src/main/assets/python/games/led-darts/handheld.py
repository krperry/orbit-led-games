"""Keys, words and sounds of the handheld with the six lights."""
import pygame

from classic import GOAL, TRIES, Lights
from players import ACT, OVER, Play
from shell import plural

WHO = "Players"
OPTION = {WHO: (("you and the computer", "1", "2", "3", "4"),
                "you and the computer")}


class PlayLights(Play):
    TOPIC, RECORD = "The original game", "original"
    HINT = "Space: press and let go   W: turn   P: points   C: card   " \
           "F1: help"
    HELP = [
        "This plays like Safari and Darts by Tiger of about 1980: a small "
        "white box with six lights behind a card. With the dart card it is "
        "a dartboard, and with the safari card a hunt.",
        "Hold Space for a second or two, and let go. The light runs, and "
        "where it stops is your score. A short press works too: then the "
        "light runs for one second.",
        "Darts: the bullseye is 50 points. The first player above 90 wins "
        "at once. If nobody gets there in five attempts, the most points "
        "win.",
        "Safari: the lion is 20 points, the giraffe and the zebra 10 each. "
        "The elephant gets away. The evil spirit takes 10 points and the "
        "quicksand 20. The most points after five attempts win.",
        "One to four people can play, or you and the computer. On the "
        "handheld you turned two small dials for the score and the "
        "attempts. Here they turn by themselves.",
        "Where the light stops is chance. Skill does not help here, but it "
        "does in the new games."]
    KEYS = [("Space or Enter", "PLAY: hold it and let go, or just press"),
            ("W", "Whose turn it is"), ("P", "All points"),
            ("L", "The last light"), ("C", "What is on the card")]
    last = ""

    def setup(self, card="darts"):
        who = self.app.chosen[WHO]
        alone = who == "you and the computer"
        self.game = Lights(card, self.seed, 2 if alone else int(who), alone,
                           self.pace)
        self.RECORD = "original" if card == "darts" else "safari"

    def questions(self):
        return {pygame.K_w: self.what_to_do, pygame.K_p: self.points_text,
                pygame.K_l: lambda: self.last or "No light has stopped yet.",
                pygame.K_c: self.card_text}

    # ---- words -----------------------------------------------------------
    def name(self, who: int) -> str:
        g = self.game
        if g.computer >= 0:
            return ("You", "The computer")[who]
        return "You" if len(g.scores) == 1 else f"Player {who + 1}"

    def points_text(self) -> str:
        g = self.game
        return " ".join(f"{self.name(i)}: {score} after "
                        f"{plural(g.tries[i], 'attempt')}."
                        for i, score in enumerate(g.scores))

    def card_text(self) -> str:
        parts = [f"{name} {points}" for name, points in self.game.lights]
        return f"The six lights: {', '.join(parts)}."

    # ---- keys ------------------------------------------------------------
    def press(self, key):
        if key in ACT and self.game.press():
            self.app.be_quiet()

    def release(self, key):
        if key in ACT:
            self.game.let_go()

    def let_go(self): self.game.let_go()

    # ---- what happened ---------------------------------------------------
    def on_light(self, light):
        side = -0.8 if light in (1, 4) else 0.8 if light in (2, 5) else 0
        self.app.play("keys", "runs", light, side=side)

    def on_stops(self, who, name, points, score, tries):
        self.app.play("keys", "stops", points)
        self.after = 0.45
        self.last = f"{self.name(who)}: {name}, {points}."
        self.note(f"{self.last} Now {score}.", short=f"{points}. {score}.")

    def on_game_over(self, winners):
        g = self.game
        if len(g.scores) == 1:
            text = f"The end. You have {g.scores[0]} points."
            if g.scores[0] > GOAL and g.card == "darts":
                text += " You win!"
        elif len(winners) > 1:
            names = " and ".join(self.name(i) for i in winners)
            text = f"{names} have the same: {g.scores[winners[0]]}."
        else:
            name = self.name(winners[0])
            text = f"{name} win{'' if name == 'You' else 's'} with " \
                   f"{g.scores[winners[0]]}."
        if g.computer >= 0 or len(g.scores) == 1:
            if g.scores[0] > 0:
                text += self.keep(g.scores[0])
        self.note(text)

    # ---- the rest --------------------------------------------------------
    def busy(self): return self.game.moving

    def ready_text(self): return f"{self.app.line}. {self.what_to_do()}"

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        who = self.name(g.now)
        turn = "Your turn" if who == "You" else f"{who}'s turn"
        return f"{turn}, attempt {g.tries[g.now] + 1} of {TRIES}. Hold " \
               "Space, and let go."

    def prompt(self): return self.what_to_do()

    def score_line(self):
        return "   ".join(f"{self.name(i)}: {score}"
                          for i, score in enumerate(self.game.scores))

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.light, tuple(g.scores), g.now)

    def draw(self, panel, surface): panel.handheld(surface, self)

    @classmethod
    def learn_items(cls):
        return [("The light runs, first light", "keys", "runs", (0,), 0),
                ("The light runs, last light", "keys", "runs", (5,), 0),
                ("Ten points", "keys", "stops", (10,), 0),
                ("Twenty points", "keys", "stops", (20,), 0),
                ("The bullseye", "keys", "stops", (50,), 0),
                ("No points", "keys", "stops", (0,), 0),
                ("Points are lost", "keys", "stops", (-10,), 0)]

    def try_out(self): self.game.press()
