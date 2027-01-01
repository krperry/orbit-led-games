"""LED Boxing, for blind and sighted players. Run: uv run main.py"""
import pygame

import handheld
import shell
from bout import AGAIN, CAREER, TWO, Bout
from game import COUNT, OUT, Game, Rules
from gamemenu import (DRILLS, EXTENDED, HOW_EXTENDED, ORIGINAL,
                      THE_ORIGINAL, choices)
from original import (SPEED_OPTION, OriginalFirst, lessons, newer,
                      or_original)
from picture import Ring
from shell import LEARN, ON_OFF, QUIZ

HELP = [
    "Score more points than your opponent. A match has three rounds of one "
    "minute. The side with more points wins the round.",
    "Press the Space bar to start a round. Two low notes say get ready, and "
    "the bell says go.",
    "The arrow keys walk around the ring, which has 7 columns and 7 rows. "
    "Up Arrow goes up in the picture. You always face your opponent.",
    "You hear your opponent breathe. The side tells left or right. If the "
    "note bends up, they are higher up than you, and if it bends down, lower "
    "down. The breath comes faster as you get closer.",
    "When the breath has a double bell in it, you are in reach: right beside "
    "each other, also diagonally.",
    "In reach, the Space bar is a quick touch. It scores 1 point. Z is a "
    "power touch. It scores 2 points, but takes longer and costs more "
    "energy.",
    "Your opponent has the same two. Before each one you hear a rising "
    "sound. It is smooth for a quick touch, and comes in beats for a power "
    "touch. It ends at the moment of the touch.",
    "Hold X to guard. A guard lasts at most 0.8 seconds, so press it just "
    "before the rising sound ends. Two wooden clacks mean that you stopped "
    "it.",
    "After a touch that is blocked or misses, the other side needs a moment "
    "to recover. That is your chance.",
    "C is a quick step away. With an arrow held, it goes that way instead.",
    "Everything costs energy, and standing or walking brings it back. When "
    "you hear your heart, rest.",
    "Every touch also takes balance. Without balance, a boxer goes down, and "
    "a count begins. Wait for a number with a bell: 4, 6 or 8. Then press "
    "the Space bar once, within a second. There is no need to hurry before.",
    f"Someone who is still down at {OUT} loses the match. So does a boxer "
    "who goes down three times.",
    "With the advanced moves, V is a feint: it sounds almost like a quick "
    "touch, but then drops. And a touch while the other side recovers "
    "scores 1 point more. Your opponent knows these too.",
    "To ask: S for the score, D for where your opponent is, E for energy and "
    "balance, G for what both are doing, T for the time, and K for numbers.",
    "Backspace or Grave, the key above Tab, says the last message again. "
    "Escape stops the match. F1 tells you what to do now.",
]
GUIDE = [
    "Start with Learn the sounds. Know the breath, the smooth rise and the "
    "rise in beats.",
    "Moving around: your opponent stands still. Walk until you hear the "
    "double bell. Then walk around them, and hear the breath change sides.",
    "Scoring: walk up to them and press Space.",
    "Reading one windup: the same quick touch, again and again. Press X just "
    "before the sound ends. You hear how early or late you were.",
    "Reading mixed windups: quick and power, in any order. The one in beats "
    "gives you more time.",
    "Getting up: practice the count, without a match.",
    "Sparring: a whole fight with an easy opponent and no clock.",
    "The windups in practice are as fast as the Difficulty in Options. "
    "Choose easy first.",
]


class App(OriginalFirst, Bout):
    NAME, VERSION = "LED Boxing", "1.6.0"
    GAME = Game
    CHANNELS = {**Bout.CHANNELS, "yours": "Player volume",
                "theirs": "Opponent volume"}
    ALWAYS = (*Bout.ALWAYS, "yours", "theirs")   # what the original beeps
    HANDHELD = handheld.Handheld
    GAMES = {
        ORIGINAL: (THE_ORIGINAL,),
        EXTENDED: ("Fight the computer", "Easy match", "Challenging match",
                   CAREER, TWO, "Custom match")}
    GAME_OPTIONS = {
        ORIGINAL: [*SPEED_OPTION, *handheld.OPTIONS],
        EXTENDED: ["Difficulty", "Opponent", "Moves", "Rounds",
                   "Seconds in a round", "Knockdowns", "Tied matches",
                   DRILLS]}
    OPTIONS = {
        **choices(GAMES), **SPEED_OPTION,
        **handheld.OPTIONS,
        "Difficulty": (("easy", "standard", "challenging"), "easy"),
        "Opponent": (tuple(style.title for style in Game.STYLES),
                     Game.STYLES[0].title),
        "Moves": (("simple", "advanced"), "simple"),
        "Rounds": (("1", "3", "5"), "3"),
        "Seconds in a round": (("30", "60", "90"), "60"),
        "Knockdowns": (ON_OFF, "on"),
        "Tied matches": (("one more touch", "stay a tie"),
                         "one more touch"),
        **Bout.VOLUME_OPTIONS}
    PAGES = {
        DRILLS: ["Moving around", "Scoring", "Reading one windup",
                 "Reading mixed windups", "Getting up", "Sparring",
                 "Practice guide"],
        "Settings": ["Pulse of the opponent"],
        "Help": [LEARN, QUIZ, "How to play", HOW_EXTENDED,
                 "Full help page", "About"],
        "Game menu": ["Go on with the game", AGAIN, "Settings", "Help",
                      "Leave the game"]}
    AGAIN = (AGAIN,)
    TEXTS = {
        "How to play": handheld.HELP, HOW_EXTENDED: HELP,
        "Practice guide": GUIDE,
        "About": [f"{NAME}, version {VERSION}. It plays like Coleco's Head "
                  "to Head Electronic Boxing of 1981, made again from its "
                  "patent, its manual and videos, and has newer matches too. "
                  "It is fan-made and is not connected with its makers. The "
                  "source code is at github.com/krperry/led-boxing."]}
    RECORDS = {
        **handheld.RECORDS,
        "career": "Most wins in a career: {}",
        "standard": "Best win against the computer: by {} points",
        "challenge": "Best win in a challenging match: by {} points"}
    HINT = ("Arrows: walk   Space: quick   Z: power   X: guard   C: step "
            "away   D: where   F1: help")

    def __init__(self, **more):
        super().__init__(panel=Ring, **more)

    # ---- starting --------------------------------------------------------
    def make_rules(self, **changes):
        return Rules(**changes)

    def custom_rules(self):
        c = self.chosen
        return Rules(
            c["Difficulty"], [s.title for s in Game.STYLES].index(
                c["Opponent"]), c["Moves"] == "advanced", int(c["Rounds"]),
            float(c["Seconds in a round"]),
            extra=c["Tied matches"] == "one more touch",
            knockdowns=c["Knockdowns"] == "on")

    def try_newer(self):
        Bout.try_out(self)

    def newer_actions(self):
        return {**Bout.actions(self), "Getting up": lambda: self.start(
            Rules(drill="count"), "Getting up. You will go down. Wait for a "
            "number with a bell, then press Space once. ")}

    # ---- the count -------------------------------------------------------
    def other_key(self, key):
        if self.game.state != COUNT:
            return False
        if key == pygame.K_SPACE:
            self.game.press_up()
        return True

    def busy(self):
        return super().busy() or bool(
            self.game and self.game.state == COUNT)

    def on_down(self, who):
        self.stop_windup(0)
        self.channels["rival"].stop()
        self.play("result", "down", who)
        self.message = (f"{self.name(who).capitalize()} went down!" if who
                        else "You went down! Wait for the bell, then press "
                             "Space.")

    def on_count(self, number, now):
        self.play("arcade", "count", number, now)

    def on_too_soon(self):
        self.play("player", "locked")

    def on_up(self, who, well):
        self.play("arcade", "up")
        if self.game.rules.drill == "count":
            self.announce(0.5, "You are up! Press Space to try again."
                          if well else "Counted out. Press Space to try "
                          "again.", needed=True)
        elif who:
            self.message = f"{self.game.style.title} is up again."
        else:
            self.message = "You are up again."

    def end_words(self, how):
        g = self.game
        if not how:
            return ""
        who = "You were" if g.winner == 1 else f"{g.style.title} was"
        return (f"{who} counted out. " if how == "counted out" else
                f"{who} down three times. ")

    # ---- words -----------------------------------------------------------
    def energy_text(self):
        text = super().energy_text()
        if self.game.rules.knockdowns:
            a, b = self.game.balance
            text += (f" Your balance: {round(a)}. {self.game.style.title}: "
                     f"{round(b)}.")
        return text

    def start_text(self):
        if self.game.rules.drill == "count":
            return "Press Space to start."
        return super().start_text()

    def what_to_do(self):
        if self.game.state == COUNT:
            return ("You are down. Wait for a number with a bell, then press "
                    "the Space bar once."
                    if self.game.down == 0 else
                    "Your opponent is down. Wait.")
        return super().what_to_do()

    def prompt(self):
        if self.game.state == COUNT:
            return ("Space, when you hear the bell" if self.game.down == 0
                    else "Wait")
        return super().prompt()

    def more_items(self):
        return [("You go down", "result", "down", (0,), 0),
                ("The opponent goes down", "result", "down", (1,), 0),
                ("The count: wait", "arcade", "count", (3, False), 0),
                ("The count, with a bell: get up now", "arcade", "count",
                 (4, True), 0),
                ("Back on your feet", "arcade", "up", (), 0)]

    def more_view(self):
        g = self.game
        return (g.count, g.down, g.bell > 0, *map(round, g.balance))


# While the original is played, its Handheld does all of this instead.
for name in ("game_key", "game_key_up", "let_go", "busy", "advance",
             "show_events", "go_on_text", "score_line", "prompt",
             "what_to_do", "board_view", "draw_board"):
    setattr(App, name, or_original(getattr(App, name)))
App.start = newer(App.start)
App.learn_items = lessons(App.learn_items)


if __name__ == "__main__":
    shell.main(App)
