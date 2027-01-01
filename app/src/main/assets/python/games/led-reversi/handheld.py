"""Keys, words and sounds of Reversi, and of the original."""
import pygame

from brain import EXPERT, NOVICE
from game import Reversi
from players import ACT, OVER, Play
from rules import BLACK, LETTERS, WHITE, bits

GROUP, STRENGTH, SETUP, LUCK, FINISH = (
    "Group of levels", "Level of play", "First four pieces", "Random play",
    "Finish a move")
PRESS, ITSELF = "press it down", "by itself"
COLORS = {BLACK: "black", WHITE: "white"}
CLEAR = (pygame.K_DELETE, pygame.K_MINUS)
ARROWS = {pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1),
          pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0)}
FILES = {pygame.K_a + i: i for i in range(10)}
RANKS = {**{pygame.K_1 + i: i for i in range(9)}, pygame.K_0: 9,
         pygame.K_KP1: 0, pygame.K_KP2: 1, pygame.K_KP3: 2, pygame.K_KP4: 3,
         pygame.K_KP5: 4, pygame.K_KP6: 5, pygame.K_KP7: 6, pygame.K_KP8: 7,
         pygame.K_KP9: 8, pygame.K_KP0: 9}
CORNERS = {pygame.K_HOME: pygame.K_UP, pygame.K_END: pygame.K_DOWN}


def far_ways(key) -> list[int]:
    """The arrows that a jump follows to the edge: Control with an arrow
    follows one, Home and End two, into a corner."""
    control = pygame.key.get_mods() & pygame.KMOD_CTRL
    if key in CORNERS:
        return [CORNERS[key], pygame.K_RIGHT if control else pygame.K_LEFT]
    return [key] if control and key in ARROWS else []


class PlayBoard(Play):
    """The board and the words that all games share."""
    KEYS = [("Arrow keys", "Look at the squares"),
            ("Control with an arrow key",
             "Go to the end of the row or column"),
            ("Home and End", "The top left corner, and the bottom left corner"),
            ("Control with Home and End",
             "The top right corner, and the bottom right corner"),
            ("A letter and a number", "Go to a square, such as D 3"),
            ("Enter or Space", "Press this square, or press the move down"),
            ("Delete", "Clear your move before it is pressed down"),
            ("W", "Who moves, and what waits"), ("L", "The last move"),
            ("P and O", "Your squares, and the other side's squares"),
            ("T", "Count the pieces")]
    cursor = 0
    letter = -1                          # a letter that waits for a number

    def questions(self):
        return {pygame.K_w: self.what_to_do, pygame.K_l: self.last_text,
                pygame.K_p: lambda: self.men_text(self.near),
                pygame.K_o: lambda: self.men_text(-self.near),
                pygame.K_t: self.count_text}

    @property
    def near(self) -> int:
        """Whose pieces does P tell?"""
        return self.game.human or self.game.side

    @property
    def shape(self):
        return self.game.p.shape

    def name(self, square: int) -> str:
        return self.shape.name(square)

    # ---- words -----------------------------------------------------------
    def side_name(self, side: int) -> str:
        if self.game.human:
            return "You" if side == self.game.human else "The computer"
        return COLORS[side].capitalize()

    def square_text(self, square: int) -> str:
        there = self.game.p.at(square)
        text = COLORS[there] if there else "empty"
        if square == self.game.shown:
            text = "lit"
        elif square in self.game.flips:
            text += ", flashes"
        return f"{self.name(square)}, {text}."

    def names(self, squares) -> str:
        return ", ".join(self.name(s) for s in squares)

    def men_text(self, side: int) -> str:
        """Row by row: row 3: c, d, e."""
        rows: dict[int, list[str]] = {}
        for square in bits(self.game.p.men[side]):
            x, y = self.shape.spot(square)
            rows.setdefault(y, []).append(LETTERS[x])
        text = "; ".join(f"row {y + 1}: {self.together(found)}"
                         for y, found in rows.items())
        return f"{COLORS[side].capitalize()}: {text or 'nothing'}."

    def together(self, letters: list[str]) -> str:
        """a, b, c, d and g become: a to d, g."""
        parts, start = [], 0
        places = [LETTERS.index(letter) for letter in letters]
        for i in range(len(places)):
            if i + 1 < len(places) and places[i + 1] == places[i] + 1:
                continue
            run = letters[start:i + 1]
            parts += [f"{run[0]} to {run[-1]}"] if len(run) > 2 else run
            start = i + 1
        return ", ".join(parts)

    def count_text(self) -> str:
        p = self.game.p
        empty = self.shape.size ** 2 - p.count(BLACK) - p.count(WHITE)
        return f"Black {p.count(BLACK)}, white {p.count(WHITE)}, " \
               f"{empty} empty."

    def last_text(self) -> str:
        if not self.game.record:
            return "There was no move yet."
        side, square, flips = self.game.record[-1]
        return f"{self.side_name(side)}: {self.name(square)}, turned " \
               f"{self.names(flips)}."

    # ---- keys ------------------------------------------------------------
    def press(self, key):
        if ways := far_ways(key):
            self.letter = -1
            self.jump(ways)
        elif key in ARROWS:
            self.letter = -1
            self.look(*ARROWS[key])
        elif key in FILES and FILES[key] < self.shape.size:
            self.letter = FILES[key]
            self.app.play("keys", "typed")
            self.say(LETTERS[self.letter])
        elif key in RANKS and self.letter >= 0:
            self.go_to(RANKS[key])
        elif key in ACT:
            self.act()
        elif key in CLEAR:
            self.clear()
        else:
            self.more_keys(key)

    def more_keys(self, key): ...

    def go_to(self, y):
        x, self.letter = self.letter, -1
        if y >= self.shape.size:
            self.app.play("keys", "refused")
            return
        self.show_square(self.shape.at(x, y))

    def look(self, right, down):
        x, y = self.shape.spot(self.cursor)
        x, y = x + right, y + down
        if not (0 <= x < self.shape.size and 0 <= y < self.shape.size):
            self.app.play("keys", "edge")
            return
        self.show_square(self.shape.at(x, y))

    def jump(self, ways):
        """To the edge of the board in each of these ways."""
        x, y = self.shape.spot(self.cursor)
        last = self.shape.size - 1
        for right, down in (ARROWS[way] for way in ways):
            x = x if not right else last if right > 0 else 0
            y = y if not down else last if down > 0 else 0
        new = self.shape.at(x, y)
        if new == self.cursor:
            self.app.play("keys", "edge")
            self.say(self.square_text(new))
            return
        self.show_square(new)

    def show_square(self, square):
        self.cursor = square
        self.square_sound(square)
        self.say(self.square_text(square))

    def square_sound(self, square):
        half = self.shape.size / 2
        side = (self.shape.spot(square)[0] + 0.5 - half) / half * 1.8
        self.app.play("keys", "square", self.game.p.at(square), side=side)

    def clear(self):
        if not self.game.clear():
            self.app.play("keys", "refused")

    def act(self):
        g = self.game
        if g.state == OVER or g.moving:
            return
        self.app.be_quiet()
        # the computer's move waits: Enter presses it, wherever you are
        g.play(self.cursor if g.shown is None or g.mine else g.shown)

    # ---- what happened ---------------------------------------------------
    def on_illegal(self, square):
        self.app.play("arcade", "illegal")
        self.after = 0.3
        taken = self.game.p.at(square)
        self.note(f"{self.name(square)} " + (
            f"has a {COLORS[taken]} piece." if taken
            else "turns no piece."), log=False)

    def on_shown(self, side, square, flips):
        self.app.play("arcade", "pressed", side != self.game.computer)
        self.after = 0.15
        self.note(f"{COLORS[side].capitalize()} {self.name(square)} turns "
                  f"{self.names(flips)}. Enter presses it down.",
                  short=f"{self.name(square)}, turns {len(flips)}.")

    def on_cleared(self):
        self.app.play("keys", "unmark")
        self.note("Cleared.", log=False)

    def on_press_the_light(self):
        self.app.play("arcade", "illegal")
        self.after = 0.3
        self.note(f"Press {self.name(self.game.shown)} first.", log=False)

    def on_moved(self, side, square, flips):
        if self.game.press:
            self.app.play("arcade", "done")
            self.after = 0.15
            self.note(self.after_text(), short="Done.")
            return
        self.app.play("arcade", "pressed", side != self.game.computer)
        self.app.play("arcade", "turn", len(flips), side == BLACK)
        self.after = 0.15 + 0.045 * len(flips)
        self.note(f"{COLORS[side].capitalize()} {self.name(square)} turned "
                  f"{self.names(flips)}.",
                  short=f"{self.name(square)}, {len(flips)}.")

    def after_text(self) -> str:
        p = self.game.p
        return f"Black {p.count(BLACK)}, white {p.count(WHITE)}."

    def on_passes(self, side):
        name = self.side_name(side)
        verb = "have no move. You pass" if name == "You" else \
            "has no move and passes"
        self.after = 0.2
        self.note(f"{name} {verb}.", log=True)

    def on_undone(self):
        self.app.play("keys", "unmark")
        g = self.game
        text = f"Back at move {len(g.record) + 1}. {self.after_text()}"
        self.note(text, log=False)

    def on_swapped(self, human):
        self.app.play("keys", "mark")
        self.note(f"You have {COLORS[human]} now.")

    def on_game_over(self, black, white):
        g = self.game
        winner = (black > white) - (black < white)
        good = winner == g.human or not g.human
        self.app.play("arcade", "tie" if not winner else
                      "melody" if good else "low_melody")
        self.after = 1.0
        text = f"The end. Black {black}, white {white}."
        if winner:
            name = self.side_name(winner)
            text += f" {name} win." if name == "You" else f" {name} wins."
        else:
            text += " A draw."
        if winner and winner == g.human and not g.helped:
            text += self.keep(abs(black - white))
        self.note(text)

    # ---- the rest --------------------------------------------------------
    def ready_text(self): return f"{self.app.line}."

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.moving:
            return "The computer thinks."
        if g.shown is not None:
            who = COLORS[g.side].capitalize()
            return f"{who} {self.name(g.shown)} is lit. Enter presses it " \
                   "down."
        who = f"You have {COLORS[g.side]}" if g.human else \
            f"{COLORS[g.side].capitalize()} moves"
        return f"{who}. Choose a square and press Enter."

    def prompt(self): return self.what_to_do()

    def score_line(self):
        g = self.game
        last = self.name(g.record[-1][1]) if g.record else "none"
        return f"{self.after_text()[:-1].replace(',', '  ')}   Last: {last}"

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.p.key, self.cursor, g.shown,
                g.moving)

    @classmethod
    def learn_items(cls):
        return [("An empty square", "keys", "square", (0,), 0),
                ("A black piece", "keys", "square", (1,), 0),
                ("A white piece", "keys", "square", (-1,), 0),
                ("The edge of the board", "keys", "edge", (), 0),
                ("A letter is typed", "keys", "typed", (), 0),
                ("Cleared", "keys", "unmark", (), 0),
                ("You press a square", "arcade", "pressed", (True,), 0),
                ("The computer lights a square", "arcade", "pressed",
                 (False,), 0),
                ("Not possible", "arcade", "illegal", (), 0),
                ("You win", "arcade", "melody", (), 0),
                ("The computer wins", "arcade", "low_melody", (), 0),
                ("A draw", "arcade", "tie", (), 0)]

    def try_out(self):
        self.cursor = self.game.p.moves()[0]
        self.act()
        self.act()


class PlayOriginal(PlayBoard):
    TOPIC, RECORD = "The original game", "original"
    HINT = ("Arrows or D 3: go   Enter: press   Delete: clear   M: a move "
            "for you   U: take back   S: sides   V: verify   F1: help")
    HELP = [
        "This plays like the Reversi Sensory Challenger by Fidelity, which "
        "began in 1980. Its board feels each square that you press, and "
        "each square has a light.",
        "You have black and begin. Put a piece where it traps white pieces "
        "in a straight line between two black ones: they turn black. A move "
        "must turn something, and all trapped lines turn. Who cannot move "
        "passes. At the end the most pieces win.",
        "Go to a square with the arrows, or type it, such as D 3. Enter "
        "presses it. Its light goes on, and the pieces that will turn "
        "flash. Enter again presses the move down. The computer lights its "
        "move in the same way, and you press Enter for it. The option "
        "Finish a move can do that by itself.",
        "Delete clears your move before you press it down. U takes moves "
        "back, up to the start. M shows the move that the computer would "
        "make for you.",
        "S changes sides: the computer takes your colour and moves. Before "
        "the first move, it begins the game. While it thinks, S stops it, "
        "and it plays the best move that it has found.",
        "K goes to the next level. There are nine for novices and nine for "
        "experts. Level 9 can think for minutes, until you press S.",
        "V verifies the board: black squares flash, white ones stay lit. V "
        "again is the problem mode. There Enter puts or takes a white "
        "piece, after V once more a black one. Then V ends it, and you "
        "press a piece of the colour that you want to play.",
        "The monitor is for two people. The machine only watches the "
        "rules."]
    KEYS = [*PlayBoard.KEYS,
            ("M", "Show a move for you"), ("U", "Take back"),
            ("S", "Change sides, or stop the computer's thinking"),
            ("K", "The next level"),
            ("V", "Verify the board, then the problem mode")]
    view = ""                            # verify, white, black, choose
    shown_level = 0.0                    # seconds
    advice: tuple = ()                   # lights of a move for you

    def setup(self, people=1):
        chosen = self.app.chosen
        self.number = int(chosen[STRENGTH])
        self.group = EXPERT if chosen[GROUP] == "expert" else NOVICE
        self.game = Reversi(
            self.seed, self.group[self.number - 1],
            BLACK if people == 1 else 0, setup=chosen[SETUP],
            press=chosen[FINISH] == PRESS, luck=chosen[LUCK] == "on",
            pace=self.pace)
        self.RECORD = "original" if people == 1 else ""
        self.cursor = self.shape.square("d3")

    def busy(self):
        return super().busy() or self.shown_level > 0

    def listen(self, seconds):
        self.shown_level = max(0.0, self.shown_level - seconds)

    def act(self):
        g = self.game
        self.advice = ()
        if self.view in ("white", "black"):
            there = g.put(self.cursor, WHITE if self.view == "white"
                          else BLACK)
            self.app.play("arcade", "pressed", True)
            self.say(f"{self.name(self.cursor)} "
                     f"{COLORS.get(there, 'empty')}.")
        elif self.view == "choose":
            there = g.p.at(self.cursor)
            if there:
                self.view = ""
                g.leave_edit(there)
            else:
                self.app.play("arcade", "illegal")
                self.say(self.what_to_do())
        else:
            self.view = ""
            super().act()

    def more_keys(self, key):
        g = self.game
        if key == pygame.K_s:
            if g.moving:
                g.stop()
                self.app.play("arcade", "pressed", True)
            elif self.view or not g.swap():
                self.app.play("arcade", "illegal")
        elif key == pygame.K_v:
            self.verify()
        elif g.moving or self.view in ("white", "black", "choose"):
            self.app.play("arcade", "illegal")
        elif key == pygame.K_k:
            self.number = self.number % 9 + 1
            g.level = self.group[self.number - 1]
            self.shown_level = 2.0
            self.app.play("arcade", "pressed", True)
            self.say(f"Level {self.number}.")
        elif key == pygame.K_u:
            self.advice = ()
            if not g.undo():
                self.app.play("arcade", "illegal")
        elif key == pygame.K_m:
            square = g.hint() if g.state != OVER else None
            if square is None:
                self.app.play("arcade", "illegal")
                return
            self.advice = square, tuple(g.p.flips(square))
            self.cursor = square
            self.app.play("arcade", "pressed", False)
            self.say(f"{self.name(square)} turns "
                     f"{self.names(self.advice[1])}.")

    def verify(self):
        """The key PV: verify, white, black, and out again."""
        g = self.game
        if g.moving or g.shown is not None or g.state == OVER:
            self.app.play("arcade", "illegal")
            return
        self.app.play("arcade", "pressed", True)
        steps = ["", "verify", "white", "black", "choose"]
        if self.view == "choose":
            self.say(self.what_to_do())
            return
        self.view = steps[steps.index(self.view) + 1]
        if self.view == "white":
            g.edit()
        words = {"verify": f"{self.men_text(BLACK)} {self.men_text(WHITE)}",
                 "white": "Problem mode. Enter puts or takes a white piece.",
                 "black": "Now black pieces.",
                 "choose": self.what_to_do()}
        self.say(words[self.view])

    def on_edited(self, side):
        self.app.play("arcade", "done")
        self.note(f"{COLORS[side].capitalize()} moves.", log=False)

    def what_to_do(self):
        if self.view == "choose":
            return "Press a piece of the colour that you want to play."
        if self.view in ("white", "black"):
            return f"Enter puts or takes a {self.view} piece. V goes on."
        return super().what_to_do()

    def lights(self) -> tuple[set, set]:
        """The squares with a steady light, and those that flash."""
        g = self.game
        if self.shown_level > 0:
            squares = [self.shape.at(7, y) for y in range(8)]
            return (set(squares if self.number == 9 else
                        [squares[self.number - 1]]), set())
        black, white = (set(bits(g.p.men[s])) for s in (BLACK, WHITE))
        if self.view in ("verify", "choose"):
            return white, black
        if self.view:
            return (white, set()) if self.view == "white" else (set(), black)
        if g.shown is not None:
            return {g.shown}, set(g.flips)
        if self.advice:
            return {self.advice[0]}, set(self.advice[1])
        return set(), set()

    def on_moved(self, side, square, flips):
        self.advice = ()
        super().on_moved(side, square, flips)

    def board_view(self):
        return (*super().board_view(), self.view, self.advice, self.number,
                self.shown_level > 0)

    def draw(self, panel, surface):
        panel.handheld(surface, self, *self.lights())
