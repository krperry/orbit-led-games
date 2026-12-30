"""Keys, words and sounds of the extended puzzles. See game.py."""
import pygame

from game import (BigLine, LightSwitch, Paths, Recall, SumGrid, Target,
                  TonePad)
from players import ACT, OVER, Play
from shell import plural

ARROWS = {pygame.K_UP: (-1, 0), pygame.K_DOWN: (1, 0),
          pygame.K_LEFT: (0, -1), pygame.K_RIGHT: (0, 1)}
DIGITS = {getattr(pygame, f"K_{pad}{n}"): n for n in range(1, 10)
          for pad in ("", "KP")}
SPEED, SIGNAL_SPEEDS = "Signal speed", {
    "slow": 0.9, "regular": 0.6, "fast": 0.4}
SIZE, LINE_SIZE = "Size of the light and path puzzles", "Size of the line game"
TEMPO, TEMPOS = "Tempo of the tone pad", {
    "slow": 0.6, "regular": 0.4, "fast": 0.25}
GRID_KEYS = [("Arrows", "Go to another square"),
             ("Enter or Space", "Press this square"),
             ("Home", "Go to the first square"),
             ("G", "The whole grid, row by row"),
             ("L", "This square"), ("S", "Score or moves")]


class Puzzle(Play):
    @classmethod
    def learn_items(cls): return lessons()


class GridPlay(Puzzle):
    HINT = ("Arrows: move   Enter: press the square   G: whole grid   "
            "L: this square   S: moves   F1: help   Esc: menu")
    KEYS = GRID_KEYS
    AT = (0, 0)

    @property
    def size(self) -> int:
        return int(self.app.chosen[SIZE])

    def questions(self):
        return {pygame.K_g: self.grid_text, pygame.K_s: self.score_text,
                pygame.K_l: lambda: self.at_text(self.at)}

    def press(self, key):
        g = self.game
        if key in ARROWS or key == pygame.K_HOME:
            dy, dx = ARROWS.get(key, (0, 0))
            at = (self.at[0] + dy, self.at[1] + dx)
            if key == pygame.K_HOME:
                at = (0, 0)
            ok = at in g.cells
            self.at = at if ok else self.at
            self.app.play("keys", "step" if ok else "edge")
            self.say(self.at_text(self.at))
        elif key in ACT:
            g.press(self.at)
        else:
            self.other_key(key)

    def other_key(self, key): ...

    def at_text(self, at) -> str:
        return f"{self.cell_text(at)}, row {at[0] + 1}, column {at[1] + 1}"

    def cell_text(self, at) -> str: return ""

    def grid_text(self) -> str:
        size = range(self.game.size)
        return " ".join(f"Row {row + 1}: " + ", ".join(
            self.cell_text((row, column)) for column in size) + "."
            for row in size)

    def score_text(self):
        return f"{plural(self.game.moves, 'move')}."

    score_line = score_text

    def board_view(self):
        return (*super().board_view(), self.at,
                tuple(self.game.cells.values()), self.game.moves)

    def draw(self, panel, surface):
        g = self.game
        panel.grid(surface, g.size, self.at, self.look)

    def look(self, at) -> tuple:
        """(shape, colour name, text) of a square, for the picture."""
        raise NotImplementedError


class PlayLine(GridPlay):
    TOPIC, RECORD = "Four in a line", "line"
    HELP = [
        "Two players take turns to mark a square. The first with four in a "
        "line wins: across, down or slanting. The grid is 5 by 5, or 4 by "
        "4.",
        "Go to a square with the arrows and press Enter. G reads the grid, "
        "and R tells the last moves. You play X, and the computer plays O. "
        "With two players, X starts."]
    MARKS = ("empty", "X", "O")

    def setup(self, two=False):
        self.game = BigLine(self.seed, int(self.app.chosen[LINE_SIZE]),
                            self.level, two)
        self.game.pace = self.pace
        self.at = (1, 1)

    def cell_text(self, at):
        return self.MARKS[self.game.cells[at]]

    def on_taken(self):
        self.app.play("keys", "refused")
        self.say("That square is taken.")

    def on_marked(self, at, who):
        self.app.play("arcade", "place" if who == 1 else "place_other")
        self.note(f"{self.MARKS[who]} at row {at[0] + 1}, column "
                  f"{at[1] + 1}.")

    def on_ended(self, winner):
        g, self.after = self.game, 0.9
        self.app.play("arcade", "tie" if not winner else
                      "win" if winner == 1 or g.two else "lose")
        self.note("The grid is full. A tie." if not winner else
                  f"Four in a line! {self.MARKS[winner]} wins."
                  if g.two else "Four in a line! You win."
                  if winner == 1 else "Four in a line. The computer wins.")
        if winner == 1 and not g.two:
            wins = self.app.records.get("line", 0) + 1
            self.note(f"That makes {plural(int(wins), 'win')}.")
            self.app.keep_record("line", wins)

    def ready_text(self):
        g = self.game
        return (f"Four in a line, on {g.size} by {g.size} squares. "
                f"{self.what_to_do()}")

    def what_to_do(self):
        return (f"{self.MARKS[self.game.turn]} to move. Choose a square "
                "with the arrows and press Enter.")

    def look(self, at):
        return (("off", "red", ""), ("cross", "red", ""),
                ("ring", "yellow", ""))[self.game.cells[at]]

    def prompt(self):
        return ("Enter: menu" if self.game.state == OVER else
                f"{self.MARKS[self.game.turn]} to move")

    def try_out(self):
        self.game.press((1, 1))


class PlayLights(GridPlay):
    TOPIC, RECORD, LESS = "Light switch", "lights", True
    HELP = [
        "Make all squares dark. A press turns over that square and the ones "
        "above, below, left and right of it: on becomes off, and off becomes "
        "on.",
        "Every puzzle can be solved, because it was made by pressing "
        "squares. The order never matters, and pressing a square twice "
        "changes nothing. X starts the same puzzle again."]
    KEYS = [*GRID_KEYS, ("X", "The same puzzle from the start")]

    def setup(self, size=0, name=""):
        self.game, self.at = LightSwitch(self.seed, size or self.size), (0, 0)
        self.name = name or "Light switch"

    def cell_text(self, at):
        return "on" if self.game.cells[at] else "off"

    def other_key(self, key):
        if key == pygame.K_x:
            self.game.restart()

    def on_restarted(self):
        self.say(f"The same puzzle. {self.grid_text()}")

    def on_turned(self, at):
        g = self.game
        on = g.cells[at]
        self.app.play("arcade", "turned", on)
        lit = sum(g.cells.values())
        self.note(f"{'On' if on else 'Off'}. {lit} lit.")

    def on_ended(self, moves):
        self.app.play("arcade", "win")
        self.after = 0.9
        best = self.keep(moves) if self.game.size == 4 else ""
        self.note(f"All dark, in {plural(moves, 'move')}!{best}")

    def ready_text(self):
        return f"{self.name}. {self.what_to_do()} {self.grid_text()}"

    def what_to_do(self):
        return "Make all squares dark. Enter turns a square."

    def look(self, at):
        return (("square", "yellow", "") if self.game.cells[at]
                else ("off", "red", ""))


class PlayPaths(GridPlay):
    TOPIC, RECORD = "Signal paths", ""
    HELP = [
        "Walk from the top left corner to the bottom right corner. Each "
        "square has a number from 1 to 3. You start on a 1, and your steps "
        "must go on 2, 3, 1, 2, 3 and so on.",
        "Go to a square next to the end of your path and press Enter. You "
        "cannot use a square twice. Pressing the square before the end takes "
        "one step back. There is always a way, but there are dead ends.",
        "P tells your path and the number you need."]
    KEYS = [*GRID_KEYS, ("P", "Your path and the next number")]

    def setup(self, size=0, name=""):
        self.game, self.at = Paths(self.seed, size or self.size), (0, 0)
        self.name = name or "Signal paths"

    def questions(self):
        return {**super().questions(), pygame.K_p: self.path_text}

    def cell_text(self, at):
        g = self.game
        return str(g.cells[at]) + (" end of path" if at == g.path[-1] else
                                   " used" if at in g.path else "")

    def path_text(self):
        g = self.game
        end = g.path[-1]
        return (f"{plural(len(g.path) - 1, 'step')}. You are at row "
                f"{end[0] + 1}, column {end[1] + 1}. Next number: "
                f"{g.wanted}.")

    score_text = path_text

    def score_line(self): return self.path_text()

    def refuse(self, text):
        self.app.play("keys", "refused")
        self.say(text)

    def on_too_far(self):
        self.refuse("That square is not next to the end of your path.")

    def on_used(self):
        self.refuse("Your path was there already.")

    def on_wrong_number(self, number, wanted):
        self.app.play("arcade", "bad")
        self.say(f"That is a {number}. You need a {wanted}.")

    def on_walked(self, at):
        self.app.play("arcade", "tick_on")
        self.note(f"Step. Next, a {self.game.wanted}.")

    def on_back(self, at):
        self.app.play("arcade", "tick_off")
        self.note(f"One step back. Next, a {self.game.wanted}.")

    def on_ended(self, steps):
        self.app.play("arcade", "win")
        self.notes, self.after = [], 0.9
        self.note(f"You are through, in {plural(steps, 'step')}!")

    def ready_text(self):
        return f"{self.name}. {self.what_to_do()} {self.grid_text()}"

    def what_to_do(self):
        size = self.game.size
        return (f"Go to row {size}, column {size}, over 1, 2, 3, 1, 2, 3. "
                f"Next number: {self.game.wanted}.")

    def look(self, at):
        g = self.game
        color = ("yellow" if at == g.path[-1] else
                 "green" if at in g.path else "red")
        return ("frame" if at in g.path else "none", color, str(g.cells[at]))


class PlaySums(GridPlay):
    TOPIC, RECORD = "Sum grid", ""
    HELP = [
        "This puzzle is new. Every square has a number from 1 to 9, and all "
        "are on. Switch some off, until the numbers that are on give the sum "
        "that is asked for in every row and every column.",
        "Enter switches a square off or on again. T tells the sums, and what "
        "you have now."]
    KEYS = [*GRID_KEYS, ("T", "The sums of the rows and columns")]

    def setup(self, size=3, name=""):
        self.game, self.at = SumGrid(self.seed, size), (0, 0)
        self.name = name or "Sum grid"

    def questions(self):
        return {**super().questions(), pygame.K_t: self.sums_text}

    def cell_text(self, at):
        g = self.game
        return f"{g.numbers[at]} {'on' if g.cells[at] else 'off'}"

    def sum_text(self, axis, n):
        g = self.game
        now, want = g.now(axis, n), (g.rows, g.columns)[axis][n]
        return (f"{('Row', 'Column')[axis]} {n + 1}: {now} of {want}"
                + (", right" if now == want else ""))

    def sums_text(self):
        return ". ".join(self.sum_text(axis, n) for axis in (0, 1)
                         for n in range(self.game.size)) + "."

    def on_switched(self, at):
        on = self.game.cells[at]
        self.app.play("arcade", "turned", on)
        self.note(f"{self.cell_text(at)}. {self.sum_text(0, at[0])}. "
                  f"{self.sum_text(1, at[1])}.")

    def on_ended(self, moves):
        self.app.play("arcade", "win")
        self.after = 0.9
        self.note(f"All sums are right, in {plural(moves, 'move')}!")

    def ready_text(self):
        return f"{self.name}. {self.what_to_do()} {self.grid_text()}"

    def what_to_do(self):
        return f"Switch numbers off to get these sums. {self.sums_text()}"

    def look(self, at):
        g = self.game
        return ("frame" if g.cells[at] else "none",
                "yellow" if g.cells[at] else "dim", str(g.numbers[at]))

    def draw(self, panel, surface):
        super().draw(panel, surface)
        panel.sums(surface, self.game)


class PlayRecall(Play):
    TOPIC, RECORD = "Signal recall", "recall"
    HELP = [
        "Five signals come in a row, and you repeat them with the keys 1 to "
        "5. After each right answer the row starts again and is one longer. "
        "One mistake ends the game.",
        "Each signal has its own note and its own number of beats: signal 3 "
        "is three quick beats. The backward game wants the last signal "
        "first."]
    KEYS = [("1 to 5", "Repeat a signal"), ("Enter", "Start"),
            ("S", "How long the row is")]
    HINT = "1 to 5: repeat the signals   S: length   F1: help   Esc: menu"

    def setup(self, backward=False, slow=False):
        beat = SIGNAL_SPEEDS["slow" if slow else self.app.chosen[SPEED]]
        self.game = Recall(self.seed, beat, backward)
        if backward or slow:
            self.RECORD = "backward" if backward else ""

    def questions(self):
        return {pygame.K_s: self.score_line}

    def press(self, key):
        g = self.game
        if g.state == "ready":
            if key in ACT:
                self.app.be_quiet()
                g.go_on()
        elif DIGITS.get(key, 9) <= 5:
            g.press(DIGITS[key] - 1)

    def on_signal(self, number):
        self.app.play("arcade", "signal", number)

    def on_your_turn(self, count):
        self.after = 0.02
        self.note("Backward." if self.game.backward else "Now you.",
                  log=False)

    def on_right(self, count):
        self.app.message = f"Right. {count} signals."

    def on_ended(self, best, wanted):
        self.app.play("arcade", "lose")
        self.after = 0.9
        self.note(f"No, that was signal {wanted + 1}. Your longest row: "
                  f"{best}.{self.keep(best) if best else ''}")

    def score_line(self):
        g = self.game
        return f"{plural(len(g.row), 'signal')} in the row. Best: {g.best}."

    def ready_text(self):
        return ("Signal recall" + (", backward" if self.game.backward else "")
                + f". {self.what_to_do()}")

    def what_to_do(self):
        g = self.game
        return ("Press Enter to hear the first two signals."
                if g.state == "ready" else "Repeat the row with 1 to 5" + (
                    ", the last signal first." if g.backward else "."))

    def prompt(self):
        return {"ready": "Enter: start", "answer": "Repeat the signals",
                OVER: "Enter: menu"}.get(self.game.state, "Listen")

    def board_view(self):
        g = self.game
        return g.state, g.lit, g.wait > g.pace * 0.35, len(g.row)

    def draw(self, panel, surface):
        g = self.game
        panel.signals(surface, 5, g.lit if g.wait > g.pace * 0.35 else None)

    @classmethod
    def learn_items(cls):
        return ([(f"Signal {n + 1}", "arcade", "signal", (n,), 0)
                 for n in range(5)] + lessons())

    def try_out(self):
        self.game.go_on()


class PlayTarget(Puzzle):
    TOPIC, RECORD = "Number target", "target"
    HELP = [
        "Numbers come from a bag that has 1 to 9 twice. Keep a number or "
        "skip it. The numbers you keep are added up. Come as close to the "
        "target as you can, but never go over it.",
        "You see eight numbers at most. Exactly on the target gives 20 "
        "points. One below gives 9, two below 8, and so on. Over it gives "
        "none. A game has five rounds.",
        "K or Enter keeps the number, X skips it, and E ends the round."]
    KEYS = [("K or Enter", "Keep the number"), ("X", "Skip the number"),
            ("E", "End the round"), ("S", "Target, total and score"),
            ("K after a round, or Enter", "Next round")]
    HINT = "K: keep   X: skip   E: end the round   S: score   F1: help"

    def setup(self):
        self.game = Target(self.seed)
        self.game.take_events()

    def questions(self):
        return {pygame.K_s: self.score_text}

    def press(self, key):
        g = self.game
        if g.state == "between":
            if key in (*ACT, pygame.K_k):
                g.go_on()
        elif key in (pygame.K_k, *ACT):
            g.choose(True)
        elif key == pygame.K_x:
            g.choose(False)
        elif key == pygame.K_e:
            g.stop()

    def on_dealt(self):
        self.say(self.what_to_do())

    def on_kept(self, number):
        self.app.play("arcade", "tick_on")
        self.note(f"Total {self.game.total}.")

    def on_skipped(self, number):
        self.app.play("arcade", "tick_off")

    def on_drawn(self, number):
        g = self.game
        self.note(f"Number {g.drawn} of {g.DRAWS}: {number}.")

    def on_round_over(self, short, points):
        g = self.game
        self.app.play("arcade", "bad" if short < 0 else
                      "win" if not short else "point")
        self.after = 0.7
        self.note(("Over the target." if short < 0 else "On the target!"
                   if not short else f"{short} below the target.")
                  + f" {plural(points, 'point')}. Score {g.score}.")
        if g.state == OVER:
            self.note(f"The game is over.{self.keep(g.score)}")
        else:
            self.note("Press Enter for the next round.", log=False)

    def score_text(self):
        g = self.game
        return (f"Round {g.round} of {g.ROUNDS}. Target {g.target}, total "
                f"{g.total}. Score {g.score}.")

    score_line = score_text

    def ready_text(self):
        return f"Number target. {self.what_to_do()}"

    def what_to_do(self):
        g = self.game
        if g.state == "between":
            return "Press Enter for the next round."
        return (f"Target {g.target}, total {g.total}. Number {g.drawn} of "
                f"{g.DRAWS}: {g.number}. K keeps it, X skips it.")

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.number, g.total, g.drawn, g.state)

    def draw(self, panel, surface):
        g = self.game
        panel.windows(surface, (("TARGET", g.target), ("NUMBER", g.number),
                                ("TOTAL", g.total), ("SCORE", g.score)))


class PlayTones(Play):
    TOPIC = "Tone pad"
    HELP = [
        "An instrument with ten notes. Play with the keys 1 to 9 and 0. It "
        "remembers up to 60 notes.",
        "P plays them back at an even beat, and P again stops. The tempo is "
        "in Options. Delete takes away the last note, and X clears all. "
        "There are no tunes in it, only what you play."]
    KEYS = [("1 to 9, and 0", "Play a note"), ("P or Enter", "Play back"),
            ("Delete", "Take away the last note"), ("X", "Clear all"),
            ("S", "How many notes it has")]
    HINT = ("1 to 9, 0: notes   P: play back or stop   Delete: last note   "
            "X: clear   Esc: menu")

    def setup(self):
        self.game = TonePad(beat=TEMPOS[self.app.chosen[TEMPO]])

    def questions(self):
        return {pygame.K_s: self.score_line}

    def press(self, key):
        g = self.game
        if key in DIGITS or key == pygame.K_0:
            g.press(DIGITS.get(key, 10))
        elif key == pygame.K_p or key in ACT:
            if g.playing:
                g.halt()
            elif g.tune:
                g.play()
            else:
                self.say("There are no notes yet.")
        elif key == pygame.K_x:
            g.clear()
        elif key == pygame.K_DELETE:
            g.rub_out()

    def on_note(self, note):
        self.app.play("arcade", "note", note)

    def on_full(self):
        self.app.play("keys", "refused")
        self.say("60 notes. It cannot learn more.")

    def on_stopped(self): self.note("Stopped.", log=False)
    def on_cleared(self): self.say("Clear.")
    def on_rubbed_out(self): self.say(self.score_line())

    def score_line(self):
        return f"{plural(len(self.game.tune), 'note')}."

    def ready_text(self): return f"Tone pad. {self.what_to_do()}"

    def what_to_do(self):
        return "Play notes with 1 to 9 and 0. P plays them back."

    def board_view(self):
        return self.game.lit, len(self.game.tune), self.game.at

    def draw(self, panel, surface):
        panel.signals(surface, 10, None if self.game.lit is None else
                      self.game.lit - 1)

    @classmethod
    def learn_items(cls):
        return [(f"Note {n}", "arcade", "note", (n,), 0)
                for n in range(1, 11)]

    def try_out(self):
        self.game.press(1)
        self.game.play()


def lessons() -> list[tuple]:
    return [
        ("A step on the grid", "keys", "step", (), 0),
        ("The edge of the grid", "keys", "edge", (), 0),
        ("This cannot be done", "keys", "refused", (), 0),
        ("Your mark", "arcade", "place", (), 0),
        ("The other player's mark", "arcade", "place_other", (), 0),
        ("A light goes on", "arcade", "turned", (1,), 0),
        ("A light goes off", "arcade", "turned", (0,), 0),
        ("A step on the path, or a number is kept", "arcade", "tick_on",
         (), 0),
        ("A step back, or a number is skipped", "arcade", "tick_off", (), 0),
        ("Wrong", "arcade", "bad", (), 0),
        ("Points", "arcade", "point", (), 0),
        ("You win", "arcade", "win", (), 0),
        ("You lose", "arcade", "lose", (), 0),
        ("A tie", "arcade", "tie", (), 0)]
