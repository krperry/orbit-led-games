"""Keys, words and sounds of the hidden path of 1978."""
import pygame

from classic import (BACK, EAST, GREEN, NORTH, PLACE, SOUTH,
                     TICKS, TURN, WEST, Hidden, beside, next_to)
from players import ACT, OVER, Play
from shell import plural

LIMIT, RIVAL, NOTES = "Time for a move", "Red player", "Show tried squares"
TEN, LONG, NEVER = "10 seconds", "30 seconds", "no limit"
SECONDS = {TEN: 10.0, LONG: 30.0, NEVER: 0.0}
PERSON, COMPUTER = "a person", "the computer"
ARROWS = {pygame.K_UP: NORTH, pygame.K_RIGHT: EAST, pygame.K_DOWN: SOUTH,
          pygame.K_LEFT: WEST}
SQUARE = 5_000_000                       # and the number: a mouse click
COLORS = ("Green", "Red")


def place(square: int) -> tuple[int, float]:
    """The row of a square, and its side from left to right."""
    return (square - 1) // 5, ((square - 1) % 5 - 2) * 1.2


class PlayHidden(Play):
    TOPIC = "The original games"
    HINT = ("Arrows: press the square beside you   Space: marker, or back "
            "to the start   W: where   T: time   F1: help")
    HELP = [
        "These play like Coleco's Amaze-A-Tron of 1978. There are 25 "
        "squares, 1 to 5 in the top row and 21 to 25 in the bottom row. The "
        "handheld hides a way from a start square to a finish square, and "
        "you find it by trying.",
        "First the display shows the start, and then the finish. Space puts "
        "your marker there each time. Then a song tells whose turn it is: "
        "green or red.",
        "After the song a clock ticks for ten seconds. Press an arrow to "
        "step to the square beside you. If it is the next square of the "
        "way, your song plays again and you go on. If not, or if you are "
        "late, you hear a raspberry and the turn is over.",
        "Both players look for the same way, so listen to the other one. "
        "The first at the finish wins. Alone, you try to make few mistakes.",
        "A blind alley is a square that seems right, but nothing goes on "
        "from there. Step back to the square before it.",
        "Back to start: after each mistake you go back to the start with "
        "Space, and must remember the way.",
        "Opposite start: red begins, and each player starts where the other "
        "one finishes."]
    KEYS = [("Arrow keys", "Press the square beside you"),
            ("Space or Enter", "Place a marker, or go back to the start"),
            ("W", "Where you are, and the start and finish"),
            ("T", "The time that is left, and the mistakes")]

    def setup(self, program=1):
        chosen = self.app.chosen
        self.game = Hidden(program, self.seed, SECONDS[chosen[LIMIT]],
                           chosen[RIVAL] == COMPUTER, self.pace)
        self.RECORD, self.LESS = {5: "solitaire", 6: "back"}.get(
            program, ""), True
        self.clicked = 0

    @property
    def alone(self): return self.game.rules.people == 1

    def questions(self):
        return {pygame.K_w: self.where_text, pygame.K_t: self.time_text}

    def busy(self):
        g = self.game
        return g.moving or g.state == TURN and g.limit > 0

    def press(self, key):
        g = self.game
        if g.moving:
            return
        if SQUARE < key <= SQUARE + 25:
            g.press(key - SQUARE)
        elif key in ACT and g.state == PLACE:
            g.press(g.marks[g.placed])
        elif key in ACT and g.state == BACK:
            g.press(g.starts[g.who])
        elif key in ARROWS and g.state == TURN:
            self.app.be_quiet()
            g.press(next_to(g.at[g.who], ARROWS[key]))
        elif key in ARROWS or key in ACT:
            self.app.play("keys", "refused")
            self.say(self.what_to_do())

    # ---- what happened ---------------------------------------------------
    def tone(self, square):
        row, side = place(square)
        self.app.play("keys", "square", row, side=side)

    def on_place(self, square, which):
        self.tone(square)
        g = self.game
        name = ("Red", "Green")[which] + " starts" \
            if g.rules.opposite else ("Start", "Finish")[which]
        self.note(f"{name}: {square}. Press Space.")

    def on_wrong_mark(self, square):
        self.app.play("arcade", "raspberry")
        self.note(f"The square is {square}.")

    def on_placed(self, square): self.app.play("arcade", "marker")

    def on_song(self, who):
        self.app.play("arcade", "green_song" if who == GREEN
                      else "red_song")
        if self.game.ticks < 2 or self.last != who:
            at = self.game.at[who]
            self.note(f"{COLORS[who]}, at {at}." if not self.alone
                      else f"Go on from {at}.", log=False)
        self.last = who

    last = None

    def on_right(self, who, square):
        self.tone(square)
        name = "" if who == self.last else f"{COLORS[who]}: "
        self.note(f"{name}{square}.")

    def on_wrong(self, who, square, why):
        self.app.play("arcade", "raspberry")
        what = {"late": "Too late.", "far": "No square there."
                if square is None else f"{square} is not beside you.",
                "wrong": f"Not {square}."}[why]
        self.note(what)
        self.last = None

    def on_go_back(self, who, start):
        self.after = 0.6
        self.note(f"Go back to {start} with Space.")

    def on_home(self, who, square):
        self.app.play("arcade", "marker")

    def on_tick(self, which): self.app.play("arcade", "tick_tock", which)

    def on_game_over(self, who):
        g = self.game
        self.app.play("arcade", "winner")
        self.after = 1.3
        if self.alone:
            count = g.mistakes[GREEN]
            self.note(f"You found the way with "
                      f"{plural(count, 'mistake')}." + self.keep(count))
        else:
            self.note(f"{COLORS[who]} wins!")

    # ---- words -----------------------------------------------------------
    def where_text(self):
        g = self.game
        if g.state == PLACE:
            return self.what_to_do()
        text = f"{COLORS[g.who]} is at {g.at[g.who]}, and goes to " \
               f"{g.goals[g.who]}."
        if not self.alone:
            text += f" {COLORS[1 - g.who]} is at {g.at[1 - g.who]}."
        return text + self.tried_text()

    def tried_text(self):
        """Only with the option, as in the picture."""
        if self.app.chosen[NOTES] != "on":
            return ""
        good, bad = self.tried()
        return "".join(f" {name}: {', '.join(map(str, squares))}."
                       for name, squares in (("Right", good), ("Wrong", bad))
                       if squares)

    def tried(self):
        """The squares beside the player whose step was tried."""
        g = self.game
        at, goal = g.at[g.who], g.goals[g.who]
        known = {s: g.tried.get((goal, at, s)) for s in beside(at)}
        return ([s for s in known if known[s]],
                [s for s in known if known[s] is False])

    def time_text(self):
        g = self.game
        time = f"{round(g.left)} seconds. " if g.limit and g.state == TURN \
            else "The clock does not run. "
        if self.alone:
            return time + f"{plural(g.mistakes[0], 'mistake')}."
        return time + f"Mistakes: green {g.mistakes[0]}, red " \
                      f"{g.mistakes[1]}."

    def ready_text(self): return f"{self.app.line}."

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == PLACE:
            return f"Space puts a marker on {g.marks[g.placed]}."
        if g.state == BACK:
            return f"Go back to {g.starts[g.who]} with Space."
        if g.who == g.computer:
            return "The computer moves."
        return f"{COLORS[g.who]}: press an arrow for the next square."

    def prompt(self): return self.what_to_do()

    def score_line(self):
        g = self.game
        text = f"Program {g.number}   "
        if g.state != PLACE:
            text += f"{COLORS[g.who]} at {g.at[g.who]}, finish " \
                    f"{g.goals[g.who]}   "
        count = sum(g.mistakes) if self.alone else \
            f"{g.mistakes[0]} and {g.mistakes[1]}"
        return text + f"Mistakes: {count}"

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.state, *g.at, g.who,
                int(g.left / TICKS))

    def draw(self, panel, surface):
        tried = self.tried() if self.app.chosen[NOTES] == "on" \
            and self.game.state != PLACE else ((), ())
        panel.handheld(surface, self.game, tried)

    @classmethod
    def learn_items(cls):
        return [("Green's turn", "arcade", "green_song", (), 0),
                ("Red's turn", "arcade", "red_song", (), 0),
                ("Wrong, or too late", "arcade", "raspberry", (), 0),
                ("Tick", "arcade", "tick_tock", (0,), 0),
                ("Tock", "arcade", "tick_tock", (1,), 0),
                ("A marker is placed", "arcade", "marker", (), 0),
                ("Somebody wins", "arcade", "winner", (), 0),
                ("A square in the top row", "keys", "square", (0,), 0),
                ("A square in the middle row", "keys", "square", (2,), 0),
                ("A square in the bottom row", "keys", "square", (4,), 0)]

    def try_out(self):
        g = self.game
        for mark in g.marks:
            g.press(mark)
