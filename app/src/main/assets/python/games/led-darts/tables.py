"""Darts on a full board: keys, words and sounds."""
import pygame

from board import BULL, NUMBERS, finish, name, short, worth
from game import CLOCK, CRICKET, SWEEP, WOBBLE, Darts
from players import ACT, OVER, Play
from shell import plural

FINISH, SPEED, HAND, HELPS = ("Finish", "Swing of the mark",
                              "Shaking hand", "Help to finish")
OPTIONS = {FINISH: (("on a double", "on any number"), "on a double"),
           SPEED: (tuple(SWEEP), "regular"), HAND: (tuple(WOBBLE), "off"),
           HELPS: (("off", "on"), "off")}
RINGS = {pygame.K_s: 1, pygame.K_d: 2, pygame.K_t: 3}
ARROWS = (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT)


class PlayDarts(Play):
    TOPIC = "The new games"
    HINT = ("Arrows, or T 20: target   Enter: aim, stop, throw   Delete: "
            "cancel   W: turn   P: scores   F1: help")
    HELP = [
        "Here you throw three darts a turn at a full board with 20 numbers. "
        "The thin outer ring counts double, the thin ring half way counts "
        "triple. The bull in the middle is 50, and the ring around it 25.",
        "Choose a target. Left and Right go around the board, Up goes out "
        "to the double and Down in to the triple and the bull. Or type it: "
        "S, D or T for single, double or triple, a number, or B for the "
        "bull.",
        "Enter begins to aim. A mark swings from left to right, and its "
        "tone gets higher near the middle. A bell rings right over the "
        "target: press Enter then. After that a mark goes from low to "
        "high. Press Enter at the bell again, and the dart flies.",
        "The bell always comes at the same time after you start, so you "
        "can learn the rhythm. If you miss, the game tells to which side. "
        "Delete cancels, and the dart stays in your hand. The option "
        "Shaking hand adds chance; without it, only you decide.",
        "301 and 501 count down to exactly zero, and the last dart must be "
        "a double or the bull. If you go below, or to one, you are bust: "
        "your turn ends and its points come back. An option allows any last "
        "dart.",
        "Cricket uses 20 to 15 and the bull. Three marks close a number; a "
        "double is two marks and a triple three. More hits are points until "
        "the others close it too. Close all and have the most points.",
        "Around the clock: hit 1, 2, 3 and so on to 20, and then the bull. "
        "Any ring counts."]
    KEYS = [("Left and Right Arrow", "The next number around the board"),
            ("Up and Down Arrow", "Out to the double, in to the bull"),
            ("S, D, T", "Single, double, triple"),
            ("0 to 9", "Type a number"), ("B", "The bull, then the ring "
                                          "around it"),
            ("Enter or Space", "Aim, stop the mark, and throw"),
            ("Delete", "Stop aiming, and keep the dart"),
            ("W", "Whose turn it is, and the target"),
            ("P", "All scores"), ("L", "The last dart"),
            ("M", "The marks in cricket"),
            ("H", "How to finish, if the help is on")]
    number, times = 20, 1
    typed, typing = "", 0.0
    beat = 0.0
    last = ""

    def setup(self, kind="301", people=1):
        chosen = self.app.chosen
        self.game = Darts(
            kind, self.seed, computer=1 if people == 1 else -1,
            double=chosen[FINISH] == "on a double", sweep=chosen[SPEED],
            wobble=chosen[HAND], skill=self.level, pace=self.pace)
        self.RECORD, self.LESS = "", True
        if people == 1 and not self.game.practice:
            self.RECORD = kind + ("" if self.game.double
                                  or not kind.isdigit() else " any")
        if kind == "clock":
            self.number = 1

    def questions(self):
        return {pygame.K_w: self.what_to_do, pygame.K_p: self.points_text,
                pygame.K_l: lambda: self.last or "No dart yet.",
                pygame.K_m: self.marks_text, pygame.K_h: self.finish_text}

    @property
    def target(self) -> tuple[int, int]:
        g = self.game
        return g.wanted if g.practice else (self.number, self.times)

    # ---- words -----------------------------------------------------------
    def name(self, who: int) -> str:
        if self.game.computer >= 0:
            return ("You", "The computer")[who]
        return "You" if self.game.practice else f"Player {who + 1}"

    def score_text(self, who: int) -> str:
        g, value = self.game, self.game.left[who]
        if g.kind == "clock":
            return "done" if value == len(CLOCK) else \
                f"next {self.number_name(CLOCK[value])}"
        return plural(value, "point") if g.kind == "cricket" else \
            f"{value} left"

    @staticmethod
    def number_name(number: int) -> str:
        return "the bull" if number == BULL else str(number)

    def points_text(self) -> str:
        g = self.game
        if g.practice:
            return f"{g.good} hits, {plural(g.darts, 'dart')} left."
        return " ".join(f"{self.name(i)}: {self.score_text(i)}."
                        for i in range(len(g.left)))

    def marks_text(self) -> str:
        if self.game.kind != "cricket":
            return "Marks are for cricket."
        parts = []
        for who, marks in enumerate(self.game.marks):
            closed = [self.number_name(n) for n in CRICKET if marks[n] == 3]
            some = [f"{self.number_name(n)} has {marks[n]}" for n in CRICKET
                    if 0 < marks[n] < 3]
            parts.append(f"{self.name(who)}: closed "
                         f"{', '.join(closed) or 'nothing'}"
                         f"{'; ' if some else ''}{', '.join(some)}.")
        return " ".join(parts)

    def finish_text(self) -> str:
        g = self.game
        if not g.kind.isdigit():
            return "This is for 301 and 501."
        if self.app.chosen[HELPS] == "off":
            return "Help to finish is off. You can change it in Options."
        way = finish(g.left[g.now], g.darts, g.double)
        if not way:
            return f"{g.left[g.now]} cannot be finished with " \
                   f"{plural(g.darts, 'dart')}."
        return f"{g.left[g.now]}: {', '.join(map(name, way))}."

    # ---- keys ------------------------------------------------------------
    def press(self, key):
        g = self.game
        if key in ACT:
            if g.press(self.target):
                self.typed = ""
        elif key == pygame.K_DELETE:
            if not g.cancel():
                self.app.play("keys", "refused")
        elif g.aim or g.practice or not g.mine:
            return
        elif key in ARROWS:
            self.turn(key)
        elif key in RINGS:
            self.times = RINGS[key]
            if self.number == BULL:
                self.number = 20
            self.tell_target()
        elif key == pygame.K_b:
            self.times = 1 if (self.number, self.times) == (BULL, 2) else 2
            self.number = BULL
            self.tell_target()
        elif pygame.K_0 <= key <= pygame.K_9:
            self.type(str(key - pygame.K_0))
        elif pygame.K_KP1 <= key <= pygame.K_KP0:
            self.type(str((key - pygame.K_KP1 + 1) % 10))

    def let_go(self):
        """The window lost the keys: the dart stays in the hand."""
        self.game.cancel()

    def turn(self, key):
        """The rings from inside: bull, outer bull, triple, single, double.
        """
        rings = [(BULL, 2), (BULL, 1), 3, 1, 2]
        if key in (pygame.K_LEFT, pygame.K_RIGHT):
            if self.number == BULL:
                self.app.play("keys", "edge")
                return
            step = 1 if key == pygame.K_RIGHT else -1
            self.number = NUMBERS[(NUMBERS.index(self.number) + step) % 20]
        else:
            here = rings.index((BULL, self.times) if self.number == BULL
                               else self.times)
            here += 1 if key == pygame.K_UP else -1
            if not 0 <= here < 5:
                self.app.play("keys", "edge")
                return
            if self.number != BULL:
                self.outside = self.number
            ring = rings[here]
            self.number, self.times = ring if here < 2 else (
                self.outside, ring)
        self.tell_target()

    outside = 20                         # the number before the bull

    def type(self, digit):
        text = self.typed + digit if self.typing > 0 else digit
        if not 0 < int(text) <= 20:
            text = digit
        self.typed, self.typing = text, 1.5
        if int(text):
            self.number = int(text)
            self.tell_target()

    def tell_target(self):
        kind = self.times if self.number != BULL else 3 + self.times
        self.app.play("keys", "target", kind)
        text = name(self.target)
        self.say(text[0].upper() + text[1:] + ".")

    # ---- aiming ----------------------------------------------------------
    def busy(self): return self.game.moving or bool(self.game.aim)

    def listen(self, seconds):
        self.typing = max(0.0, self.typing - seconds)
        g = self.game
        if not g.aim:
            return
        self.beat -= seconds
        if self.beat <= 0:
            self.beat = 0.1
            place = g.place()
            if g.aim == "side":
                self.app.play("arcade", "swing", round(
                    8 * (1 - abs(place))), side=place * 1.8)
            else:
                self.app.play("arcade", "lift", round(8 + 8 * place))

    def on_aims(self, way):
        self.app.be_quiet()
        self.beat = 0.0

    def on_middle(self): self.app.play("arcade", "middle")

    def on_cancelled(self):
        self.app.play("keys", "unmark")
        self.note("The dart stays in your hand.", log=False)

    # ---- what happened ---------------------------------------------------
    @staticmethod
    def side_text(x, y) -> str:
        """To which side did the dart go?"""
        parts = []
        if abs(x) >= 4:
            parts.append("left" if x < 0 else "right")
        if abs(y) >= 4:
            parts.append("low" if y < 0 else "high")
        return " and ".join(parts)

    def on_lands(self, who, target, found, x, y):
        number, times = found
        if number == BULL:
            self.app.play("arcade", "bullseye")
        elif not number:
            self.app.play("arcade", "miss")
        else:
            self.app.play("arcade", "lands", times)
        self.after = 0.4
        what = name(found)
        mine = who != self.game.computer
        self.last = f"{self.name(who)}: {what}, {worth(found)}."
        if mine and found != target:
            side = self.side_text(x, y)
            text = f"{what}, not {name(target)}" + (
                f", too far {side}" if side else "")
        else:
            text = what if mine else f"The computer: {what}"
        self.note(f"{text[0].upper()}{text[1:]}.",
                  short=f"{short(found) if number else 'No score'}.")

    def on_left(self, who, left):
        if left:
            self.note(f"{left} left.", log=False)

    def on_bust(self, who, before):
        self.app.play("arcade", "bust")
        self.after = 0.7
        self.note(f"Bust! Back to {before}.")

    def on_marks(self, who, number, marks, points):
        what = self.number_name(number)
        if points:
            self.note(f"{points} points.")
        elif marks == 3:
            self.note(f"{what[0].upper()}{what[1:]} is closed.")
        else:
            self.note(f"{plural(marks, 'mark')} on {what}.")

    def on_no_mark(self, who): self.note("No mark.", needed=False)

    def on_clock(self, who, right, step):
        self.note(f"Next: {self.number_name(step)}.", log=False)

    def on_turn_begins(self, who):
        if self.game.kind == "clock" and who != self.game.computer:
            self.number = CLOCK[self.game.left[who]]
            self.times = 2 if self.number == BULL else 1
        if who != self.game.computer:
            self.app.play("keys", "your_turn")
            self.note(f"{self.whose(who)}. {self.points_text()}", log=False)

    def on_practised(self, right, found):
        if right:
            self.app.play("arcade", "point")
            self.after = 0.7

    def on_wanted(self, target):
        self.number, self.times = target
        self.note(f"Now {name(target)}.", log=False)

    def on_practice_over(self, good):
        self.app.play("arcade", "win")
        self.after = 1.0
        self.note(f"The end. {good} of {self.game.count} darts hit.")

    def on_game_over(self, winner):
        g = self.game
        mine = winner != g.computer
        self.app.play("arcade", "win" if mine else "lose")
        self.after = 1.0
        who = self.name(winner)
        text = f"{who} win{'' if who == 'You' else 's'} with " \
               f"{plural(g.thrown[winner], 'dart')}!"
        if mine and self.RECORD:
            text += self.keep(g.thrown[winner])
        self.note(text)

    # ---- the rest --------------------------------------------------------
    def whose(self, who: int) -> str:
        name_ = self.name(who)
        return "Your turn" if name_ == "You" else f"{name_}'s turn"

    def ready_text(self): return f"{self.app.line}. {self.what_to_do()}"

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if not g.mine:
            return "The computer throws."
        if g.aim:
            return "Press Enter at the bell."
        if g.practice:
            return f"{plural(g.darts, 'dart')}. Target: " \
                   f"{name(self.target)}. Enter aims."
        text = f"{self.whose(g.now)}, {plural(g.darts, 'dart')}. " \
               f"{self.score_text(g.now)[0].upper()}" \
               f"{self.score_text(g.now)[1:]}. Target: {name(self.target)}."
        if self.app.chosen[HELPS] == "on" and g.kind.isdigit() \
                and finish(g.left[g.now], g.darts, g.double):
            text += f" Finish {self.finish_text()}"
        return text

    def prompt(self):
        g = self.game
        if g.mine and not g.aim:
            return f"Target: {name(self.target)}. Enter aims."
        return self.what_to_do()

    def score_line(self):
        g = self.game
        if g.practice:
            return f"Hits {g.good}   Darts {g.darts}"
        return "   ".join(f"{self.name(i)}: {self.score_text(i)}"
                          for i in range(len(g.left)))

    def board_view(self):
        g = self.game
        return (*super().board_view(), self.target, g.aim, g.darts, g.now,
                tuple(g.left), g.ticks // 3 if g.aim else 0)

    def draw(self, panel, surface): panel.modern(surface, self)

    @classmethod
    def learn_items(cls):
        return [("A single is chosen", "keys", "target", (1,), 0),
                ("A double is chosen", "keys", "target", (2,), 0),
                ("A triple is chosen", "keys", "target", (3,), 0),
                ("The bull is chosen", "keys", "target", (5,), 0),
                ("The mark swings, far from the middle", "arcade", "swing",
                 (1,), 0),
                ("The mark swings, near the middle", "arcade", "swing",
                 (7,), 0),
                ("The mark goes up, low", "arcade", "lift", (2,), 0),
                ("The mark goes up, high", "arcade", "lift", (14,), 0),
                ("Right over the target", "arcade", "middle", (), 0),
                ("A single", "arcade", "lands", (1,), 0),
                ("A double", "arcade", "lands", (2,), 0),
                ("A triple", "arcade", "lands", (3,), 0),
                ("The bull", "arcade", "bullseye", (), 0),
                ("Off the board", "arcade", "miss", (), 0),
                ("Bust", "arcade", "bust", (), 0),
                ("You win", "arcade", "win", (), 0),
                ("You lose", "arcade", "lose", (), 0)]

    def try_out(self): self.game.press(self.target)
