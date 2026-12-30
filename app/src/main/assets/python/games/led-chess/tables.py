"""Chess with clocks, more levels, replay and notation, and the practice."""
import datetime
import random

import pygame

from game import Chess, Ending, Puzzles
from handheld import COLORS, PlayBoard
from players import ACT, OVER, Play, Turns
from rules import (BISHOP, BLACK, KNIGHT, NAMES, QUEEN, ROOK, SQUARES, WHITE,
                   is_light, name_of)
from shell import plural

LEVEL, COLOR, CLOCK, BACK, SHOW = ("Computer's level", "Your colour",
                                   "Clock", "Taking back", "Show moves")
CLOCKS = {"none": (0, 0), "5 minutes": (300, 0), "10 minutes": (600, 0),
          "3 minutes and 2 seconds a move": (180, 2),
          "15 minutes and 10 seconds a move": (900, 10)}
OPTIONS = {LEVEL: (tuple("12345678"), "2"),
           COLOR: (("white", "black", "by chance"), "white"),
           CLOCK: (tuple(CLOCKS), "none"),
           BACK: (("allowed", "not allowed"), "allowed"),
           SHOW: (("off", "on"), "off")}
NEW = {pygame.K_1: QUEEN, pygame.K_2: ROOK, pygame.K_3: BISHOP,
       pygame.K_4: KNIGHT, pygame.K_RETURN: QUEEN}


def minutes(seconds: float) -> str:
    return f"{int(seconds) // 60}:{int(seconds) % 60:02}"


class PlayModern(PlayBoard):
    TOPIC = "The new games"
    HINT = ("Type a move and Enter, or arrows and Space   V: moves   "
            "I: attackers   U: take back   N: all moves   F1: help")
    HELP = [
        "Chess by the rules of FIDE. You type and choose moves as in the "
        "original: four keys and Enter, or the arrows, with Space to pick "
        "a piece up and Space to put it down. A "
        "pawn at the other end asks for its new piece.",
        "The computer has eight levels. 1 is for beginners. 8 may think for "
        "ten seconds or more. You can choose your colour and a clock.",
        "V tells where the piece under the cursor can go. I tells who "
        "attacks this square. L tells the last move, and N all moves in "
        "short notation.",
        "U takes your last move back, if the option allows it. Then the "
        "game does not count for the high scores. Page Up and Page Down go "
        "back and forward in the game, and the arrows look at that board.",
        "Checkmate wins. Stalemate, or too few men to mate, is a draw. If "
        "the same board comes for the third time, or 50 moves go by without "
        "a capture or a pawn move, J claims a draw. After five times or 75 "
        "moves the game ends by itself.",
        "Q pressed twice resigns. X saves the game as a PGN file, which "
        "other chess programs can read. The option Names of the files says "
        "Anna, Bella, Cesar and so on, which are easy to tell apart.",
        "In the puzzles you mate in one or two moves; H shows the move. In "
        "the endings you mate a lonely king within 50 moves."]
    KEYS = [*PlayBoard.KEYS,
            ("V", "Where this piece can go"),
            ("I", "Who attacks this square"),
            ("U", "Take back"), ("N", "All moves in short notation"),
            ("Page Up and Page Down", "Go through the game"),
            ("J", "Claim a draw"), ("Q, twice", "Resign"),
            ("X", "Save the game as a PGN file"),
            ("1 to 4", "New piece for a pawn: queen, rook, bishop, knight"),
            ("H", "In the puzzles: show the move")]
    choice: list | None = None           # the new pieces to choose from
    quits = 0.0
    helped = False                       # a move was taken back
    past = None

    def setup(self, people=1):
        chosen = self.app.chosen
        color = {"white": WHITE, "black": BLACK}.get(
            chosen[COLOR], random.Random(self.seed).choice((WHITE, BLACK)))
        clock, bonus = CLOCKS[chosen[CLOCK]]
        self.game = Chess(self.seed, int(chosen[LEVEL]),
                          color if people == 1 else 0, clock=clock,
                          bonus=bonus, pace=self.pace)
        self.RECORD = "modern" if people == 1 else ""
        self.cursor = 25 if self.near == WHITE else 95

    def busy(self):
        return super().busy() or self.game.clocked and bool(
            self.game.record) and self.game.state != OVER

    def questions(self):
        return {**super().questions(), pygame.K_v: self.legal_text,
                pygame.K_i: self.attack_text,
                pygame.K_n: lambda: self.game.moves_text()
                or "There was no move yet.",
                pygame.K_x: self.save_game}

    def turn_text(self):
        g = self.game
        text = super().turn_text()
        if g.clocked:
            text += " " + " ".join(
                f"{COLORS[s].capitalize()} {minutes(g.clock[s])}."
                for s in (WHITE, BLACK))
        return text

    # ---- keys ------------------------------------------------------------
    def press(self, key):
        if self.choice:
            if key in NEW:
                moves, self.choice = self.choice, None
                self.game.play(next(m for m in moves if m[2] == NEW[key]))
            else:
                self.say(self.what_to_do())
        elif key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            self.replay(-1 if key == pygame.K_PAGEUP else 1)
        else:
            if self.seen >= 0 and key == pygame.K_RETURN:
                self.seen = -1
                self.say("Back in the game.")
                return
            super().press(key)

    def new_piece(self, moves):
        self.typed, self.choice = [], moves
        self.app.play("keys", "your_turn")
        self.say(self.what_to_do())

    def more_keys(self, key):
        g = self.game
        if key == pygame.K_u:
            self.take_back()
        elif key == pygame.K_j:
            g.claim()
        elif key == pygame.K_q:
            if self.quits > 0:
                g.resign()
            else:
                self.quits = 3.0
                self.say("Press Q again to resign.")

    def listen(self, seconds):
        self.quits = max(0.0, self.quits - seconds)

    def take_back(self):
        if self.app.chosen[BACK] != "allowed":
            self.say("Taking back is not allowed.")
        elif not self.game.undo():
            self.app.play("keys", "refused")

    def replay(self, way):
        """Look at the past. The game itself does not change."""
        g = self.game
        now = len(g.record) if self.seen < 0 else self.seen
        new = now + way
        if not 0 <= new <= len(g.record):
            self.app.play("keys", "edge")
            return
        self.seen, self.past = new, g.at(new)
        self.app.play("keys", "typed")
        if new == 0:
            self.say("The start.")
            return
        move, short, _ = g.record[new - 1]
        number, side = self.past.full, -self.past.side
        number -= side == BLACK
        self.cursor = move[1]
        end = " The game is here." if new == len(g.record) else ""
        self.say(f"{number}, {COLORS[side]}: {short}.{end}")

    # ---- words -----------------------------------------------------------
    def goals(self):
        """Squares where the piece under the cursor can go."""
        g = self.game
        if self.seen >= 0 or self.thinking():
            return []
        return list(dict.fromkeys(m[1] for m in g.legal
                                  if m[0] == self.cursor))

    def legal_text(self):
        goals = self.goals()
        if not goals:
            return "It cannot move."
        b = self.game.p.b
        return "It can go to " + ", ".join(
            self.at(s) + (f" takes {NAMES[abs(b[s])]}" if b[s] else "")
            for s in goals) + "."

    def attack_text(self):
        """Men that could go to the square of the cursor, or guard it."""
        p, parts = self.p, []
        for side in (self.near, -self.near):
            found = [f"{NAMES[abs(p.b[s])]} {self.at(s)}" for s in SQUARES
                     if p.b[s] * side > 0 and self.guards(p, s)]
            parts.append(f"{COLORS[side].capitalize()}: "
                         f"{', '.join(found) or 'nothing'}.")
        return f"{self.at(self.cursor)}. " + " ".join(parts)

    def guards(self, p, square):
        """Does the piece there attack the cursor? Try it alone."""
        side = WHITE if p.b[square] > 0 else BLACK
        kept = [(s, p.b[s]) for s in SQUARES
                if p.b[s] * side > 0 and s != square]
        # men of one side do not see through each other
        for s, _ in kept:
            p.b[s] = -side * 7           # a stone that attacks nothing
        found = square != self.cursor and p.attacked(self.cursor, side)
        for s, piece in kept:
            p.b[s] = piece
        return found

    def save_game(self):
        """A file in the folder of the high scores."""
        g = self.game
        if not g.record:
            return "There is nothing to save yet."
        names = {0: "Player 2" if not g.human else f"LED Chess level "
                 f"{self.app.chosen[LEVEL]}"}
        human = g.human or WHITE
        white, black = ("Player", names[0]) if human == WHITE else (
            names[0], "Player")
        now = datetime.datetime.now()
        folder = self.app.folder / "games"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"chess-{now:%Y-%m-%d-%H-%M-%S}.pgn"
        path.write_text(g.pgn(white, black, now.date()), encoding="ascii")
        return f"Saved as {path.name} in the folder {folder}."

    def what_to_do(self):
        if self.choice:
            return "New piece: 1 queen, 2 rook, 3 bishop, 4 knight."
        if self.seen >= 0:
            return "You look at the past. Enter goes back to the game."
        return super().what_to_do()

    # ---- what happened ---------------------------------------------------
    def on_undone(self):
        self.helped, self.typed = True, []
        self.app.play("keys", "unmark")
        self.note("Taken back. " + self.last_text(), log=False)

    def on_no_claim(self):
        self.app.play("keys", "refused")
        self.note(f"No draw. This board came {plural(self.game.times, 'time')}"
                  f", and {self.game.p.half // 2} moves were quiet.",
                  log=False)

    def on_time_left(self, side, seconds):
        if side == self.game.computer:
            return
        self.app.play("arcade", "clock")
        if seconds >= 10:
            self.app.announce(0.1, f"{seconds} seconds.", needed=True)

    def end_words(self, winner):
        if winner != self.game.human or not winner or self.helped:
            return ""
        return self.keep(int(self.app.chosen[LEVEL]))

    def draw(self, panel, surface):
        g = self.game
        show = self.app.chosen[SHOW] == "on"
        last = g.record[-1][0][:2] if g.record and self.seen < 0 else ()
        panel.modern(surface, self.p, self.cursor, self.near,
                     self.square(0) if len(self.typed) >= 2 else 0,
                     self.goals() if show else (), last,
                     g.clock if g.clocked else {},
                     {s: g.taken(s) for s in (WHITE, BLACK)})

    @classmethod
    def learn_items(cls):
        return [*super().learn_items(),
                ("You put a piece down", "arcade", "put", (True,), 0),
                ("The computer puts a piece down", "arcade", "put",
                 (False,), 0),
                ("A piece is taken", "arcade", "take", (True,), 0),
                ("Castling", "arcade", "castle", (), 0),
                ("Check", "arcade", "check", (), 0),
                ("Checkmate", "arcade", "mate", (), 0),
                ("A pawn gets a new piece", "arcade", "crown", (), 0),
                ("The clock runs out soon", "arcade", "clock", (), 0),
                ("A draw", "arcade", "tie", (), 0)]


class PlayEnding(PlayModern):
    """Mate a king that is alone."""

    def setup(self, kind="queen"):
        self.game = Ending(kind, self.seed, pace=self.pace)
        self.RECORD = ""
        self.cursor = self.game.p.kings[WHITE]

    def on_start(self):
        self.note(f"{self.men_text(WHITE)} {self.men_text(BLACK)} "
                  "Mate the king.")

    def end_words(self, winner):
        if not winner:
            return ""
        return f" You needed {plural(len(self.game.record) // 2 + 1, 'move')}."


class PlayPuzzle(PlayModern):
    def setup(self, moves=1):
        self.game = Puzzles(moves, 5, self.seed)
        self.RECORD = ""

    @property
    def near(self): return self.game.mover

    def side_name(self, side): return COLORS[side].capitalize()

    def on_puzzle(self, number, side):
        self.cursor, self.typed = self.game.p.kings[-side], []
        moves = plural(self.game.need, "move")
        self.after = 0.8 if number > 1 else 0.3
        self.note(f"Puzzle {number}. {COLORS[side].capitalize()} mates in "
                  f"{moves}. {self.men_text(side)} {self.men_text(-side)}",
                  log=False)

    def on_wrong(self, move):
        self.app.play("arcade", "refused")
        self.note(f"{self.at(move[1])} does not mate in time. Try again, or "
                  f"H shows the move.{self.back_text()}", log=False)

    def on_solved(self, tries):
        self.app.play("arcade", "mate")
        self.after = 0.9
        self.note("Checkmate!")

    def on_shown(self, move):
        self.note(f"{self.at(move[0])} to {self.at(move[1])}.", log=False)

    def on_puzzles_over(self, solved):
        self.note(f"You solved {solved} of {self.game.count} at the first "
                  "try.")

    def more_keys(self, key):
        if key == pygame.K_h:
            self.game.show()

    def what_to_do(self):
        g = self.game
        if self.choice or self.seen >= 0 or g.state == OVER or g.moving:
            return super().what_to_do()
        left = g.need - len(g.record) // 2
        return f"{COLORS[g.side].capitalize()} mates in " \
               f"{plural(left, 'move')}."

    def score_line(self):
        g = self.game
        return f"Puzzle {g.asked} of {g.count}   Solved {g.solved}"

    def try_out(self): self.game.show()


class Colors(Turns):
    """Is a square light or dark? Good for playing without a board."""

    def __init__(self, count=10, seed=0) -> None:
        super().__init__()
        self.dice, self.count = random.Random(seed), count
        self.asked = self.good = 0
        self.ask()

    def ask(self) -> None:
        self.square = self.dice.choice(SQUARES)
        self.asked += 1
        self.tell("asked", self.square)

    def reply(self, light: bool) -> None:
        if self.state == OVER:
            return
        right = light == is_light(self.square)
        self.good += right
        self.tell("checked", right, self.square)
        if self.asked == self.count:
            self.state = OVER
            self.tell("game over", self.good)
        else:
            self.ask()


class PlayColors(Play):
    TOPIC = "The new games"
    HELP = PlayModern.HELP
    HINT = "L: light   D: dark   W: the square again   F1: help"
    KEYS = [("L and D", "In the practice of squares: light and dark")]

    def setup(self): self.game = Colors(10, self.seed)

    def questions(self): return {pygame.K_w: self.what_to_do}

    def press(self, key):
        if key in (pygame.K_l, pygame.K_d):
            self.game.reply(key == pygame.K_l)
        elif key in ACT:
            self.say(self.what_to_do())

    def on_asked(self, square):
        self.note(f"{name_of(square)}?", log=False)

    def on_checked(self, right, square):
        self.app.play("keys", "square", is_light(square))
        self.note(("Yes, " if right else "No, ") + name_of(square) + (
            " is light." if is_light(square) else " is dark."))

    def on_game_over(self, good):
        self.app.play("arcade", "win")
        self.after = 0.9
        self.note(f"{good} of {self.game.count} were right.")

    def ready_text(self): return f"{self.app.line}. L is light, D is dark."

    def what_to_do(self):
        if self.game.state == OVER:
            return "Press Enter for the menu."
        return f"{name_of(self.game.square)}: L light or D dark?"

    def prompt(self): return self.what_to_do()

    def score_line(self):
        g = self.game
        return f"Question {g.asked} of {g.count}   Right {g.good}"

    def draw(self, panel, surface):
        text = "" if self.game.state == OVER else name_of(self.game.square)
        panel.question(surface, text.upper())
