"""LED Fencing, for blind and sighted players. Run: uv run main.py"""
import pygame

import shell
from bout import AGAIN, Bout
from game import Game, Rules
from picture import Piste
from shell import LEARN, QUIZ

HELP = [
    "Score 5 touches before your opponent does. A bout lasts at most 90 "
    "seconds. After a tie, the next one who scores wins.",
    "Press the Space bar to start. Two low notes say get ready, and a bell "
    "says go. After every touch, both go back to the start and you hear them "
    "again.",
    "The piste is one line of 15 squares. You start on the left, and your "
    "opponent on the right. Right Arrow goes toward them, and Left Arrow "
    "away. Nobody can pass the other.",
    "You hear your opponent as metal that rings. It gets higher and faster "
    "as the gap closes. Their steps go up when they come closer, and down "
    "when they go away.",
    "One more ring means that only your long touch reaches: 3 squares away. "
    "Two more rings mean that your fast touch reaches: 1 or 2 squares away.",
    "The Space bar is a fast touch. Z is a long touch, from 2 or 3 squares "
    "away. It takes longer and costs more energy. Both score 1 point.",
    "Your opponent has the same two. Before each one you hear a rising "
    "sound. It is smooth for a fast touch, and comes in beats for a long "
    "touch. It ends at the moment of the touch.",
    "X is your defense. It lasts for a third of a second, however long you "
    "hold the key. Press it just before the rising sound ends. Two clacks "
    "mean that you stopped the touch.",
    "After a touch that is stopped or misses, the other side needs a moment "
    "to recover. That is your chance.",
    "C is a quick step back.",
    "Everything costs energy, and standing or walking brings it back. When "
    "you hear your heart, rest.",
    "If both score at the same moment, nobody gets a point.",
    "At the end of the piste you hear a thud. Another press takes you off "
    "it. The first time is a warning, and then it costs a point each time. "
    "Holding the key never takes you off.",
    "With the advanced moves there are three zones: lower, middle and upper. "
    "Q goes one down, and W one up. You touch and defend in that zone, and a "
    "defense only stops touches in its own zone.",
    "The lower zone is a growl, the middle one a clear tone, and the upper "
    "one a trembling whistle. Your opponent changes zones too, and you hear "
    "it.",
    "To ask: S for the score, L for the gap, E for energy, P for what both "
    "are doing, T for the time, and K for numbers.",
    "Backspace says the last message again. Escape stops the bout. F1 tells "
    "you what to do now.",
]
GUIDE = [
    "Start with Learn the sounds. Know the ring of the metal, the smooth "
    "rise and the rise in beats.",
    "Moving around: your opponent stands still. Walk until you hear one more "
    "ring, and then two.",
    "Scoring: touch them, with Z from 3 squares away or with Space from 2.",
    "Reading one windup: the same fast touch, again and again. Press X just "
    "before the sound ends. You hear how early or late you were.",
    "Reading mixed windups: fast and long, in any order. With the advanced "
    "moves they are in three zones too. Choose the zone with Q and W first, "
    "and then press X.",
    "Sparring: a whole bout with an easy opponent and no clock.",
    "Practice uses the Difficulty and the Moves of the custom match. Choose "
    "easy and simple first.",
]


class App(Bout):
    NAME, VERSION = "LED Fencing", "1.0.0"
    GAME = Game
    FIELD, TOUCH = "piste", "touch"
    ACTIONS = ("fast touch", "long touch")
    LOWER, HIGHER = pygame.K_q, pygame.K_w
    ROUND = "Period"
    OPTIONS = {
        "Difficulty": (("easy", "standard", "challenging"), "easy"),
        "Opponent": (tuple(style.title for style in Game.STYLES),
                     Game.STYLES[0].title),
        "Moves": (("simple", "advanced"), "simple"),
        "Length": (("5 points", "15 points, three periods"), "5 points"),
        "Seconds in a period": (("60", "90", "120"), "90"),
        **Bout.VOLUME_OPTIONS}
    PAGES = {
        "Main menu": [*Bout.MODES, "Practice", "High scores", "Settings",
                      "Help"],
        "Custom match": ["Start the custom match", "Difficulty", "Opponent",
                         "Moves", "Length", "Seconds in a period"],
        "Practice": ["Moving around", "Scoring", "Reading one windup",
                     "Reading mixed windups", "Sparring", LEARN, QUIZ,
                     "Practice guide"],
        "Settings": ["Pulse of the opponent"],
        "Help": [LEARN, "How to play", "Full help page", "About"],
        "Game menu": ["Go on with the game", AGAIN, "Settings", "Help",
                      "Leave the game"]}
    TEXTS = {
        "How to play": HELP, "Practice guide": GUIDE,
        "About": [f"{NAME}, version {VERSION}. A new arcade game in the "
                  "style of old LED handhelds, with rules of its own. It is "
                  "not a copy of any of them, and is not connected with "
                  "their makers. The source code is at "
                  "github.com/krperry/led-fencing."]}
    RECORDS = {
        "career": "Most wins in a career: {}",
        "standard": "Best win against the computer: by {} points",
        "challenge": "Best win in a challenging match: by {} points"}
    HINT = ("Left, Right: walk   Space: fast   Z: long   X: defend   C: step "
            "away   L: where   F1: help")

    def __init__(self, **more):
        super().__init__(panel=Piste, **more)

    def make_rules(self, **changes):
        return Rules(**changes)

    def custom_rules(self):
        c = self.chosen
        long = c["Length"] != "5 points"
        return Rules(
            c["Difficulty"], [s.title for s in Game.STYLES].index(
                c["Opponent"]), c["Moves"] == "advanced", 3 if long else 1,
            float(c["Seconds in a period"]), 15 if long else 5, total=long)

    def presence(self):
        return self.game.gap, self.reach

    def on_period(self, number):
        """The points go on in the next period."""
        self.play("arcade", "ring_bell", 3)
        a, b = self.game.score
        self.announce(1.1, f"{self.message_left}Period {number} is over. {a} "
                      f"to {b}. Press Space for period {number + 1}.",
                      needed=True)
        self.message_left = ""

    def score_text(self):
        g = self.game
        if g.practice or not g.rules.total:
            return super().score_text()
        return (f"You {g.score[0]}, {g.style.title} {g.score[1]}. Period "
                f"{g.round} of {g.rules.rounds}.")

    def on_round(self, number, won, a, b):
        """Only the end of the bout. on_over() tells who won."""
        self.last_score = [0, 0]

    def more_items(self):
        far = Game.SPORT.columns - 1
        items = [(f"The opponent's ring, {shell.plural(gap, 'square')} away",
                  "rival", "presence", (gap, reach), (gap, far))
                 for gap, reach in ((1, 2), (2, 2), (4, 0), (6, 0), (9, 0))]
        return [*items,
                ("Both at once: no point", "result", "clash", (), 0),
                ("Someone left the piste", "arcade", "warning", (), 0)]


if __name__ == "__main__":
    shell.main(App)
