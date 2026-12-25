"""LED Karate, for blind and sighted players. Run: uv run main.py"""
import pygame

import shell
from bout import AGAIN, Bout
from game import Game, Rules
from picture import Mat
from shell import LEARN, QUIZ

HELP = [
    "Score 5 points before your opponent does. The first to win two bouts "
    "wins the match. A bout lasts at most 90 seconds. After a tie, the next "
    "one who scores wins it.",
    "Press the Space bar to start a bout. Two low notes say get ready, and a "
    "bell says go. After every point, both go back to the start and you hear "
    "them again.",
    "The arrow keys walk on the mat, which has 9 columns and 5 rows. Up "
    "Arrow goes up in the picture. You always face your opponent.",
    "You hear your opponent as a wooden tap. The side tells left or right. "
    "If the note bends up, they are higher up than you, and if it bends "
    "down, lower down. The taps come faster as you get closer.",
    "One bell after the tap means that your long tag reaches. Two bells mean "
    "that both of your tags reach.",
    "The Space bar is a quick tag, from the next square. It scores 1 point. "
    "Z is a long tag, from up to 2 squares away. It scores 2 points, but "
    "takes longer and costs more energy.",
    "Your opponent has the same two. Before each one you hear a rising "
    "sound. It is smooth for a quick tag, and comes in beats for a long tag. "
    "It ends at the moment of the tag.",
    "Hold X to guard. It works after a sixth of a second and lasts for 1.2 "
    "seconds. Press it before the rising sound ends. Two wooden clacks mean "
    "that you stopped the tag.",
    "After a tag that is blocked or misses, the other side needs a moment to "
    "recover. That is your chance.",
    "C is a quick step away. With an arrow held, it goes that way instead.",
    "Everything costs energy, and standing or walking brings it back. When "
    "you hear your heart, rest.",
    "If both score at the same moment, nobody gets a point.",
    "At the edge of the mat you hear a thud. Another press takes you off the "
    "mat. The first time is a warning, and then it costs a point each time. "
    "Holding the key never takes you off.",
    "With the advanced moves there are two heights. Q is low and E is high. "
    "You tag and guard at that height, and a guard only stops tags at its "
    "own height. Low sounds are growls, and high ones are trembling "
    "whistles.",
    "V is then a feint: it starts like a quick tag, but drops. Your opponent "
    "knows all of this too.",
    "To ask: S for the score, L for where your opponent is, P for what both "
    "are doing and their energy, T for the time, and K for numbers.",
    "Backspace says the last message again. Escape stops the match. F1 tells "
    "you what to do now.",
]
GUIDE = [
    "Start with Learn the sounds. Know the tap, the smooth rise and the rise "
    "in beats.",
    "Moving around: your opponent stands still. Walk until you hear one "
    "bell, and then two.",
    "Scoring: tag them, with Space from the next square, or with Z from "
    "farther away.",
    "Reading one windup: the same quick tag, again and again. Press X before "
    "the sound ends. You hear how early or late you were.",
    "Reading mixed windups: quick and long, in any order. With the advanced "
    "moves, they are low or high too. Press Q for low or E for high first, "
    "and then X.",
    "Sparring: a whole fight with an easy opponent and no clock.",
    "Practice uses the Difficulty and the Moves of the custom match. Choose "
    "easy and simple first.",
]


class App(Bout):
    NAME, VERSION = "LED Karate", "1.0.0"
    GAME = Game
    FIELD, TOUCH = "mat", "tag"
    ACTIONS = ("quick tag", "long tag", "feint")
    LOWER, HIGHER = pygame.K_q, pygame.K_e
    ROUND = "Bout"
    OPTIONS = {
        "Difficulty": (("easy", "standard", "challenging"), "easy"),
        "Opponent": (tuple(style.title for style in Game.STYLES),
                     Game.STYLES[0].title),
        "Moves": (("simple", "advanced"), "simple"),
        "Bouts": (("1", "3", "5"), "3"),
        "Seconds in a bout": (("60", "90", "120"), "90"),
        **Bout.VOLUME_OPTIONS}
    PAGES = {
        "Main menu": [*Bout.MODES, "Practice", "High scores", "Settings",
                      "Help"],
        "Custom match": ["Start the custom match", "Difficulty", "Opponent",
                         "Moves", "Bouts", "Seconds in a bout"],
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
                  "github.com/krperry/led-karate."]}
    RECORDS = {
        "career": "Most wins in a career: {}",
        "standard": "Best win against the computer: by {} points",
        "challenge": "Best win in a challenging match: by {} points"}
    HINT = ("Arrows: walk   Space: quick   Z: long   X: guard   C: step "
            "away   L: where   F1: help")

    def __init__(self, **more):
        super().__init__(panel=Mat, **more)

    def make_rules(self, **changes):
        return Rules(**changes)

    def custom_rules(self):
        c = self.chosen
        return Rules(
            c["Difficulty"], [s.title for s in Game.STYLES].index(
                c["Opponent"]), c["Moves"] == "advanced", int(c["Bouts"]),
            float(c["Seconds in a bout"]))

    def doing_text(self):
        return f"{super().doing_text()} {self.energy_text()}"

    def more_items(self):
        return [("Both at once: no point", "result", "clash", (), 0),
                ("Someone left the mat", "arcade", "warning", (), 0)]


if __name__ == "__main__":
    shell.main(App)
