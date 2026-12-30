"""Keys, words and sounds of the six original games. See classic.py."""
import pygame

from classic import (BLINK, DONE, SETUP, STEADY, Blackjack13, Echo,
                     MagicSquare, Mindbender, MusicMachine, TicTacToe)
from players import ACT, Play
from shell import plural

BUTTONS = {getattr(pygame, f"K_{pad}{n}"): n for n in range(10)
           for pad in ("", "KP")}
BUTTONS |= {pygame.K_MINUS: 10, pygame.K_KP_PERIOD: 10, pygame.K_t: 10}
del BUTTONS[pygame.K_KP0]                # screen readers use it
NUMBERS = ("Tic-Tac-Toe", "Music Machine", "Echo", "Blackjack 13",
           "Magic Square", "Mindbender")
SPEED = "Speed of the machine"
SPEEDS = {"regular": 1.0, "slow": 0.7, "slowest": 0.5}
LESSON = "How the machine works"
MACHINE = [
    "This plays like Parker Brothers' Merlin of 1978. It has eleven buttons, "
    "and each has a light. 0 is at the top, 1 to 9 are in three rows, with 1 "
    "2 3 at the top, and 10 is at the bottom.",
    "The number keys press the buttons. The minus key, next to 0, is button "
    "10, and so is T.",
    "Below them are four keys. N is New Game: press it, then 1 to 6 for "
    "another game. M is Same Game, which starts this one again. H is Hit Me, "
    "and C is Computer Turn.",
    "A light is off, steady or blinking. L tells all the lights, and S tells "
    "where you are in the game.",
]
KEYS = [("0 to 9", "Press that button"),
        ("Minus or T", "Press button 10"),
        ("N, then 1 to 6", "New Game: choose another of the six"),
        ("M", "Same Game: start this one again"), ("H", "Hit Me"),
        ("C", "Computer Turn"), ("L", "The lights"),
        ("S", "Where you are in the game")]


def list_text(numbers) -> str:
    return ", ".join(map(str, sorted(numbers))) or "none"


class Merlin(Play):
    """What all six have in common: the buttons and the lights."""
    HINT = ("0 to 9, minus is 10: buttons   N: new   M: same   H: hit me   "
            "C: computer turn   L: lights   F1: help")
    KEYS, RULES = KEYS, None

    def setup(self):
        self.game = self.RULES(self.seed)
        self.choosing = False

    def questions(self):
        return {pygame.K_l: self.lights_text, pygame.K_s: self.score_text}

    def advance(self, seconds):
        super().advance(seconds * SPEEDS[self.app.chosen[SPEED]])

    def press(self, key):
        g = self.game
        if self.choosing:
            self.choosing = False
            if BUTTONS.get(key) in range(1, 7):
                self.app.start_play(NUMBERS[BUTTONS[key] - 1])
            else:
                self.say("The same game goes on.")
        elif key == pygame.K_n:
            self.choosing = True
            self.say("New game. Press a number. " + " ".join(
                f"{i}, {name}." for i, name in enumerate(NUMBERS, 1)))
        elif key == pygame.K_m or (key == pygame.K_RETURN
                                   and g.state == DONE):
            self.same()
        elif g.moving:
            return                       # the lights are busy
        elif key in BUTTONS:
            g.press(BUTTONS[key])
        elif key == pygame.K_h:
            g.hit_me()
        elif key == pygame.K_c or key in ACT:
            g.computer_turn()

    def same(self):
        g = self.game
        g.show.clear()
        g.flash, g.waiting_words = None, []
        self.notes = []
        g.new()
        self.say(f"The same game. {self.start_text()}")

    # ---- what happened ---------------------------------------------------
    def on_note(self, button):
        self.app.play("arcade", "note", button)

    def on_nothing(self):
        self.app.play("keys", "edge")

    def end(self, sound, text):
        self.app.play("arcade", sound)
        self.after = 0.9
        self.note(f"{text} M plays the same game again.")

    # ---- words -----------------------------------------------------------
    def lights_text(self):
        lights = self.game.steady
        return " ".join(
            f"{kind.capitalize()}: {list_text(found)}."
            for kind in (BLINK, STEADY)
            if (found := [n for n, light in lights.items()
                          if light == kind])) or "All lights are off."

    def start_text(self): return ""
    def score_text(self): return self.lights_text()

    def ready_text(self):
        return f"{self.app.line}. {self.start_text()}"

    def what_to_do(self):
        return ("Press M to play again, or N for another game."
                if self.game.state == DONE else self.start_text())

    def prompt(self):
        return ("New Game: 1 to 6" if self.choosing else
                "M: same game" if self.game.state == DONE else "")

    def board_view(self):
        g = self.game
        blinks = BLINK in g.lights.values()
        return (tuple(g.lights.items()), g.ticks // 25 % 2 if blinks else 0,
                g.state, self.choosing, self.app.indicators)

    def draw(self, panel, surface):
        panel.merlin(surface, self.game.lights, self.game.ticks // 25 % 2,
                     self.app.line, self.app.indicators)

    @classmethod
    def learn_items(cls):
        return [(f"Button {n}", "arcade", "note", (n,), 0)
                for n in range(11)] + [
            ("You win", "arcade", "win", (), 0),
            ("You lose", "arcade", "lose", (), 0),
            ("A tie", "arcade", "tie", (), 0),
            ("Wrong button", "arcade", "bad", (), 0),
            ("A light goes on", "arcade", "tick_on", (), 0),
            ("A light goes off", "arcade", "tick_off", (), 0),
            ("That button does nothing now", "keys", "edge", (), 0)]


class Lesson(Merlin):
    TOPIC, HELP = LESSON, MACHINE


class PlayTicTacToe(Merlin):
    RULES, TOPIC = TicTacToe, "Tic-Tac-Toe"
    HELP = [
        "Your squares are the buttons 1 to 9. Get three in a row before "
        "Merlin does. Your squares blink, and Merlin's are steady.",
        "Press a square, then press C for Merlin's turn. To let Merlin "
        "start, press C first. Button 10 blinks while the board is empty."]

    def on_marked(self, button, kind):
        self.app.play("arcade", "note", button)
        self.note(f"You, {button}." if kind == BLINK
                  else f"Merlin, {button}.")

    def on_taken(self):
        self.app.play("keys", "refused")
        self.say("That square is taken.")

    def on_not_your_turn(self):
        self.app.play("keys", "refused")
        self.say("It is Merlin's turn. Press C.")

    def on_ended(self, winner):
        self.end(*{"you": ("win", "You win!"), "merlin": (
            "lose", "Merlin wins."), "tie": ("tie", "A tie.")}[winner])

    def score_text(self):
        g = self.game
        return (f"You: {list_text(g.marks(BLINK))}. Merlin: "
                f"{list_text(g.marks(STEADY))}. Free: "
                f"{list_text(g.free())}.")

    def start_text(self):
        return ("Press Computer Turn, C." if self.game.turn == "merlin" else
                "Press a square, 1 to 9, or C to let Merlin start."
                if not self.game.turn else "Your turn: press a square.")


class PlayMusic(Merlin):
    RULES, TOPIC = MusicMachine, "Music Machine"
    HELP = [
        "Play a tune of up to 48 notes, and Merlin plays it back. Buttons 2 "
        "to 9 are do, re, mi, fa, sol, la, ti, do. Button 1 is a low sol, "
        "10 is a high re, and 0 is a rest.",
        "Press C to hear your tune, as often as you like. After that you can "
        "play along, but nothing more is learned. M clears the tune."]

    def on_full(self):
        self.app.play("arcade", "lose")
        self.note("48 notes. That is all it can learn. Press C to hear "
                  "them.")

    def on_played(self):
        self.note("That was your tune.")

    def score_text(self):
        return f"{plural(len(self.game.tune), 'note')} learned, of 48."

    def start_text(self):
        return ("Press C to hear your tune again, or M for a new one."
                if self.game.closed else
                "Play notes with 0 to 9 and minus, then press C to hear "
                "them.")


class PlayEcho(Merlin):
    RULES, TOPIC, RECORD = Echo, "Echo", "echo"
    HELP = [
        "Merlin plays a tune, and you play it back. First press 1 to 9 for "
        "the number of notes. Press C to hear the tune.",
        "Then press the same buttons in the same order. A wrong button "
        "buzzes, and you go on with the next note. At the end you see how "
        "many you got wrong.",
        "C plays the tune again and lets you start over. Learn the sounds, "
        "in Help, has the note of each button."]

    def on_size(self, size):
        self.app.play("arcade", "note", size)
        self.note(f"{plural(size, 'note')}. Press C to hear the tune.")

    def on_your_turn(self):
        self.after = 0.05
        self.note("Your turn.")

    def on_wrong(self, button):
        self.app.play("arcade", "bad")

    def on_ended(self, errors):
        g = self.game
        best = "" if errors else self.keep(g.size)
        self.end("lose" if errors else "win", (
            f"{plural(errors, 'error')}." if errors else
            f"No errors in {plural(g.size, 'note')}!") + best)

    def score_text(self):
        g = self.game
        return {SETUP: "No tune yet.", "repeat":
                f"Note {g.at + 1} of {g.size}. "
                f"{plural(g.errors, 'error')}."}.get(
                    g.state, f"{plural(g.size, 'note')}.")

    def start_text(self):
        return {SETUP: "Press 1 to 9 for the number of notes.",
                "repeat": "Play the tune back. C plays it again."}.get(
                    self.game.state, "Press C to hear the tune.")


class PlayBlackjack(Merlin):
    RULES, TOPIC = Blackjack13, "Blackjack 13"
    HELP = [
        "Get closer to 13 than Merlin, but not over it. There are ten "
        "cards, 1 to 10, and each is there only once. You both start with "
        "one card. Yours blinks, and Merlin's is steady.",
        "H is Hit Me: one more card. C is Computer Turn: you stay, and "
        "Merlin draws until it has 10 or more. Over 13 is a bust, and that "
        "loses at once.",
        "You start with 5 chips, and each hand is worth one. M deals the "
        "next hand and first shows your chips. With 10 chips you have "
        "broken the bank. With none, Merlin has."]

    def on_dealt(self):
        self.note(f"You have {plural(self.game.chips, 'chip')}. Your card: "
                  f"{self.game.you[0]}. Merlin: {self.game.merlin[0]}.")

    def on_card(self, card, total):
        self.app.play("arcade", "note", card)
        self.note(f"{card}. You have {total}.")

    def on_ended(self, winner, why):
        g = self.game
        text = (f"Over 13. You are bust. Merlin had {list_text(g.merlin)}."
                if why == "bust" else
                f"Merlin has {sum(g.merlin)}, from {list_text(g.merlin)}. "
                f"You have {sum(g.you)}. " + {
                    "you": "You win.", "merlin": "Merlin wins.",
                    "tie": "A tie."}[winner])
        chips = {0: "You have no more chips. M starts with 5 again.",
                 10: "10 chips! You win the game. M starts with 5 again."
                 }.get(g.chips, f"{plural(g.chips, 'chip')}.")
        self.end({"you": "win", "merlin": "lose", "tie": "tie"}[winner],
                 f"{text} {chips}")

    def score_text(self):
        g = self.game
        return (f"You have {sum(g.you)}, from {list_text(g.you)}. Merlin: "
                f"{list_text(g.merlin)}. {plural(g.chips, 'chip')}.")

    def start_text(self):
        return "H: one more card. C: stay, and Merlin plays."


class PlayMagicSquare(Merlin):
    RULES, TOPIC, RECORD = MagicSquare, "Magic Square", "magic"
    LESS = True
    HELP = [
        "Make a square of light: 1, 2, 3, 4, 6, 7, 8 and 9 on, and 5, in the "
        "middle, off. Every button turns some lights over: those that are on "
        "go off, and those that are off go on.",
        "A corner turns its corner of four lights. Button 1 turns 1, 2, 4 "
        "and 5. The middle of a side turns its whole side. Button 2 turns 1, "
        "2 and 3. Button 5 turns a cross: 2, 4, 5, 6 and 8.",
        "The order of the presses never matters, and pressing a button twice "
        "changes nothing. If all lights are off, button 10 blinks."]

    def setup(self, free=False):
        super().setup()
        self.game.free_play = free

    def setup_text(self):
        on = self.game.on
        return f"On: {list_text(on)}. Off: {list_text(set(range(1, 10)) - on)}."

    def on_puzzle(self):
        self.note(self.setup_text())

    def on_turned(self, button):
        self.app.play("arcade", "note", button)
        self.note(f"{button}. On: {list_text(self.game.on)}.")

    def on_ended(self, presses):
        best = "" if self.game.free_play else self.keep(presses)
        self.end("win", f"The magic square, in {plural(presses, 'press')}!"
                 .replace("presss", "presses") + best)

    def score_text(self):
        return f"{self.setup_text()} Presses: {self.game.presses}."

    lights_text = setup_text

    def start_text(self):
        return ("Turn all the outer lights on and 5 off."
                + (" In practice you can go on after that."
                   if self.game.free_play else ""))


class PlayMindbender(Merlin):
    RULES, TOPIC, RECORD = Mindbender, "Mindbender", "mind"
    LESS = True
    HELP = [
        "Merlin hides a number, and you find it. First press 1 to 9 for how "
        "many digits it has. The digits are 1 to 9 and may repeat.",
        "Then type a guess of that length. A blinking light is a digit in "
        "the right place. A steady light is a digit that belongs in another "
        "place. If there are none, button 10 blinks.",
        "The lights start at button 1, so they only count. They do not tell "
        "which digits are right. When all of them blink, you have it.",
        "G tells your last guesses. The machine left it to you to write "
        "them down."]
    KEYS = [*KEYS, ("G", "Your guesses")]

    def questions(self):
        return {**super().questions(), pygame.K_g: self.tries_text}

    def on_size(self, size):
        self.app.play("arcade", "note", size)
        self.note(f"{plural(size, 'digit')}. Type your first guess.")

    def on_typed(self, button):
        self.app.play("arcade", "note", button)
        self.note(str(button), log=False)

    @staticmethod
    def clue_text(right, near):
        return f"{right} in place, {near} in another place."

    def on_clue(self, right, near):
        self.notes = []
        guess = " ".join(map(str, self.game.tries[-1][0]))
        self.note(f"{guess}: {self.clue_text(right, near)}")

    def on_ended(self, tries):
        self.notes = []
        g = self.game
        best = self.keep(tries) if g.size >= 3 else ""
        self.end("win", f"{' '.join(map(str, g.secret))}. You found it with "
                 f"guess number {tries}!{best}")

    def tries_text(self):
        return " ".join(
            f"{' '.join(map(str, guess))}: {self.clue_text(right, near)}"
            for guess, right, near in self.game.tries[-6:]
            ) or "No guesses yet."

    def score_text(self):
        g = self.game
        return (f"Guess number {len(g.tries) + 1}. Typed: "
                f"{' '.join(map(str, g.typed)) or 'nothing'}.")

    def start_text(self):
        return ("Press 1 to 9 for the number of digits."
                if self.game.state == SETUP else
                f"Type a guess of {plural(self.game.size, 'digit')}, from 1 "
                "to 9.")

    def try_out(self):
        self.game.press(3)
