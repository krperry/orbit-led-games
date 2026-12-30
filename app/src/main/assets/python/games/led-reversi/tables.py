"""Other boards, a time limit, analysis and practice."""
import random

import pygame

from brain import EXPERT, NOVICE
from game import Questions, Reversi
from handheld import CLEAR, COLORS, LUCK, PlayBoard
from players import ACT, OVER
from rules import BLACK, WHITE

LEVEL, COLOR, LIMIT, BACK, SHOW = (
    "Computer's level", "Your colour", "Time for a move", "Taking back",
    "Show moves")
LIMITS = {"none": 0, "5 seconds": 5, "10 seconds": 10, "20 seconds": 20}
# the first levels are the novices of the original, the others its experts
GAME_LEVELS = [NOVICE[0], NOVICE[2], NOVICE[4], *EXPERT[2:8]]
OPTIONS = {LEVEL: (tuple("123456789"), "2"),
           COLOR: (("black", "white", "by chance"), "black"),
           LIMIT: (tuple(LIMITS), "none"),
           BACK: (("allowed", "not allowed"), "allowed"),
           SHOW: (("off", "on"), "off")}


class PlayModern(PlayBoard):
    TOPIC = "The new games"
    HINT = ("Arrows or D 3: go   Enter: play   V: moves   Page Down: next "
            "one   U: take back   Q: what is best   F1: help")
    HELP = [
        "The rules are those of the original, but the pieces turn by "
        "themselves, with one bell for each. Black begins.",
        "The computer has nine levels. The first three are novices that "
        "like many pieces. The others know that corners and free moves are "
        "worth more.",
        "The small board has 6 by 6 squares, and the big one 10 by 10. They "
        "keep their own high scores.",
        "V tells all your moves, with the number of pieces that turn. Page "
        "Down and Page Up go from one move to the next. I tells what the "
        "square under the cursor would turn, on boards up to 8 by 8, and "
        "period does it on every board.",
        "Q tells the three moves that the computer thinks are best. Near "
        "the end it plays all to the end and tells the exact result. U "
        "takes back. After either, the game does not count for the high "
        "scores.",
        "With a time limit, the game makes a move by chance for you when "
        "the time is up.",
        "In How many turn, type the number of pieces that a move turns. In "
        "The best end, seven squares are empty, and one move is the best."]
    KEYS = [*PlayBoard.KEYS,
            ("V", "All your moves"),
            ("Page Down and Page Up", "The next or the last move"),
            ("Period or I", "What this square would turn"),
            ("Q", "The best moves"), ("U", "Take back"),
            ("N", "All moves of the game"),
            ("0 to 9", "In How many turn: your answer")]

    def setup(self, people=1, size=8):
        chosen = self.app.chosen
        human = {"black": BLACK, "white": WHITE}.get(
            chosen[COLOR], random.Random(self.seed).choice((BLACK, WHITE)))
        self.game = Reversi(
            self.seed, GAME_LEVELS[int(chosen[LEVEL]) - 1],
            human if people == 1 else 0, size, luck=chosen[LUCK] == "on",
            limit=LIMITS[chosen[LIMIT]], pace=self.pace)
        self.RECORD = f"size {size}" if people == 1 else ""
        self.cursor = self.shape.at(size // 2 - 1, size // 2 - 2)

    def busy(self):
        g = self.game
        return super().busy() or bool(g.limit) and g.mine

    def questions(self):
        return {**super().questions(), pygame.K_v: self.moves_text,
                pygame.K_PERIOD: self.turns_text,
                pygame.K_q: self.best_text,
                pygame.K_n: lambda: self.game.moves_text()
                or "There was no move yet."}

    def more_keys(self, key):
        if key == pygame.K_i:
            self.say(self.turns_text())
        elif key in (pygame.K_PAGEDOWN, pygame.K_PAGEUP):
            self.next_move(1 if key == pygame.K_PAGEDOWN else -1)
        elif key == pygame.K_u:
            if self.app.chosen[BACK] != "allowed":
                self.say("Taking back is not allowed.")
            elif not self.game.undo():
                self.app.play("keys", "refused")

    # ---- words -----------------------------------------------------------
    def moves(self) -> list[int]:
        g = self.game
        return [] if g.state == OVER or g.moving or not g.mine else \
            g.p.moves()

    def next_move(self, way):
        moves = self.moves()
        if not moves:
            self.app.play("keys", "edge")
            return
        later = [s for s in moves if (s - self.cursor) * way > 0]
        self.show_square((min if way > 0 else max)(later or moves))

    def moves_text(self):
        moves = self.moves()
        if not moves:
            return "No move now."
        return "Moves: " + ", ".join(
            f"{self.name(s)} turns {len(self.game.p.flips(s))}"
            for s in moves) + "."

    def turns_text(self):
        flips = self.game.p.flips(self.cursor) if self.moves() else []
        name = self.name(self.cursor)
        return f"{name} turns {self.names(flips)}." if flips else \
            f"{name} turns nothing."

    def best_text(self):
        g = self.game
        if not self.moves():
            return "No move now."
        found = g.analysis()[:3]
        if not g.exact:
            return "The best moves: " + ", ".join(
                self.name(s) for s, _ in found) + "."
        return "To the end: " + ", ".join(
            f"{self.name(s)} " + (
                "draws" if not worth else
                f"{'wins' if worth > 0 else 'loses'} by {abs(worth)}")
            for s, worth in found) + "."

    def square_sound(self, square):
        """A free square sounds different, if moves are shown."""
        if self.app.chosen[SHOW] == "on" and square in self.moves():
            half = self.shape.size / 2
            side = (self.shape.spot(square)[0] + 0.5 - half) / half * 1.8
            self.app.play("keys", "free", side=side)
        else:
            super().square_sound(square)

    # ---- what happened ---------------------------------------------------
    def on_hurry(self): self.app.play("arcade", "hurry")

    def on_too_late(self):
        self.app.play("arcade", "illegal")
        self.after = 0.3
        self.note("Too late.")

    def score_line(self):
        g = self.game
        text = super().score_line()
        return f"{text}   Time: {int(g.left) + 1}" if g.limit and \
            g.state != OVER else text

    def draw(self, panel, surface):
        show = self.app.chosen[SHOW] == "on"
        panel.modern(surface, self, self.moves() if show else ())

    @classmethod
    def learn_items(cls):
        return [*super().learn_items(),
                ("A square where you can move", "keys", "free", (), 0),
                ("Four pieces turn black", "arcade", "turn", (4, True), 0),
                ("Four pieces turn white", "arcade", "turn", (4, False), 0),
                ("The time is almost up", "arcade", "hurry", (), 0)]


class PlayQuestions(PlayModern):
    """How many turn, and The best end."""
    number = ""

    def setup(self, kind="count"):
        self.game, self.RECORD = Questions(kind, 5, self.seed), ""
        self.start_question()

    def busy(self): return super(PlayModern, self).busy()

    def start_question(self):
        g = self.game
        self.number = ""
        self.cursor = g.square if g.square is not None else g.p.moves()[0]

    def questions(self):
        found = super().questions()
        keep = (pygame.K_w, pygame.K_p, pygame.K_o, pygame.K_t)
        return {key: found[key] for key in keep}

    def moves(self): return []

    def press(self, key):
        g = self.game
        if g.kind == "count" and pygame.K_0 <= key <= pygame.K_9 \
                and self.letter < 0:
            if len(self.number) < 2:
                self.number += str(key - pygame.K_0)
            self.app.play("keys", "typed")
            self.say(self.number)
        elif key in ACT and g.kind == "count":
            if self.number:
                text, self.number = self.number, ""
                g.reply(int(text))
            else:
                self.say(self.what_to_do())
        elif key in ACT:
            g.reply(self.cursor)
        elif key in CLEAR:
            self.number = ""
            self.app.play("keys", "unmark")
        else:
            super().press(key)

    def more_keys(self, key): ...

    def on_question(self, number, square):
        self.start_question()
        self.after = 0.3
        p = self.game.p
        self.note(f"Board {number}. {self.what_to_do()} "
                  f"{self.men_text(p.side)} {self.men_text(-p.side)}",
                  log=False)

    def on_wrong(self, value):
        self.app.play("arcade", "illegal")
        self.after = 0.3
        name = str(value) if self.game.kind == "count" else self.name(value)
        self.note(f"Not {name}. Once more.", log=False)

    def on_answered(self, right, answer):
        self.app.play("arcade", "point" if right else "bad")
        self.after = 0.4
        name = str(answer) if self.game.kind == "count" else \
            self.name(answer)
        self.note(f"{'Right' if right else 'No'}, {name}.")

    def on_questions_over(self, good):
        self.app.play("arcade", "win")
        self.after = 0.9
        self.note(f"{good} of {self.game.count} at the first try.")

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        who = COLORS[g.side]
        if g.kind == "count":
            return f"How many pieces turn if {who} goes to " \
                   f"{self.name(g.square)}?"
        return f"{who.capitalize()} moves. Which move is the best to the " \
               "end?"

    def score_line(self):
        g = self.game
        typed = f"   Answer: {self.number}" if self.number else ""
        return f"Board {g.asked} of {g.count}   Right {g.good}{typed}"

    def board_view(self): return (*super(PlayBoard, self).board_view(),
                                  self.game.asked, self.cursor, self.number)

    def try_out(self): self.game.reply(self.game.answer)
