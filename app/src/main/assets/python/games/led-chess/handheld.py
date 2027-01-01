"""Keys, words and sounds of chess, and of the original."""
import pygame

from game import Chess
from players import ACT, OVER, Play
from rules import (BLACK, KING, NAMES, PAWN, QUEEN, SQUARES, WHITE,
                   is_light, name_of)

STRENGTH, FILES = "Level of play", "Names of the files"
PLAIN, WORDS = "letters", "Anna, Bella, Cesar"
CALLED = ("Anna", "Bella", "Cesar", "David", "Eva", "Felix", "Gustav",
          "Hector")
# each key stands for a letter and for a number, as on the handheld
DATA = {**{pygame.K_a + i: i for i in range(8)},
        **{pygame.K_1 + i: i for i in range(8)},
        **{pygame.K_KP1 + i: i for i in range(8)}}
ARROWS = {pygame.K_UP: 10, pygame.K_DOWN: -10, pygame.K_LEFT: -1,
          pygame.K_RIGHT: 1}
COLORS = {WHITE: "white", BLACK: "black"}
# the handheld showed a piece as a sign: pawn 2, knight 4 and so on
SIGNS = " 2468AC"
CLEAR = (pygame.K_DELETE, pygame.K_MINUS, pygame.K_KP_MINUS)
CORNERS = {pygame.K_HOME: pygame.K_UP, pygame.K_END: pygame.K_DOWN}


def far_ways(key) -> list[int]:
    """The arrows that a jump follows to the edge: Control with an arrow
    follows one, Home and End two, into a corner."""
    control = pygame.key.get_mods() & pygame.KMOD_CTRL
    if key in CORNERS:
        return [CORNERS[key], pygame.K_RIGHT if control else pygame.K_LEFT]
    return [key] if control and key in ARROWS else []


class PlayBoard(Play):
    """The board, the four digits and the words that all games share."""
    KEYS = [("Arrow keys", "Look at the squares"),
            ("Control with an arrow key",
             "Go to the end of the row or column"),
            ("Home and End", "The top left corner, and the bottom left corner"),
            ("Control with Home and End",
             "The top right corner, and the bottom right corner"),
            ("A to H and 1 to 8", "Type a move, such as E 2 E 4"),
            ("Space", "Pick up a piece, and on another square put it down"),
            ("Enter", "Play the move that is typed"),
            ("Delete or Minus", "Clear what is typed"),
            ("W", "Who moves, and what is typed"), ("L", "The last move"),
            ("P and O", "Your men, and the other side's men"),
            ("T", "The men that were taken"),
            ("K", "Both kings, and check")]
    typed: list[int] = []
    cursor = 25                          # e1
    seen = -1                            # a position of the past, or -1
    back = 0                             # where a refused piece stands again

    def questions(self):
        return {pygame.K_w: self.turn_text, pygame.K_l: self.last_text,
                pygame.K_p: lambda: self.men_text(self.near),
                pygame.K_o: lambda: self.men_text(-self.near),
                pygame.K_t: self.taken_text, pygame.K_k: self.kings_text}

    @property
    def near(self) -> int:
        """The side at the bottom of the picture."""
        return self.game.human or self.game.side

    @property
    def p(self):
        """The position that is looked at."""
        return self.game.p if self.seen < 0 else self.past

    # ---- words -----------------------------------------------------------
    def at(self, square: int) -> str:
        """The name of a square, also with a word for its letter."""
        name = name_of(square)
        if self.app.chosen[FILES] == WORDS:
            return f"{CALLED[square % 10 - 1]} {name[1]}"
        return name

    def owner(self, side: int) -> str:
        if self.game.human:
            return "your" if side == self.game.human else "computer's"
        return COLORS[side]

    def side_name(self, side: int) -> str:
        if self.game.human:
            return "You" if side == self.game.human else "The computer"
        return COLORS[side].capitalize()

    def square_text(self, square: int) -> str:
        piece = self.p.b[square]
        if not piece:
            return f"{self.at(square)}, empty."
        side = WHITE if piece > 0 else BLACK
        return f"{self.at(square)}, {self.owner(side)} {NAMES[abs(piece)]}."

    def move_text(self, move, piece, taken) -> str:
        """Knight g1 to f3, takes pawn."""
        start, to, new = move
        if piece == KING and abs(to - start) == 2:
            return "Castles " + ("short" if to > start else "long")
        text = f"{NAMES[piece].capitalize()} {self.at(start)} to " \
               f"{self.at(to)}"
        if taken:
            text += f", takes {NAMES[taken]}"
        if new:
            text += f", and becomes a {NAMES[new]}"
        return text

    def men_text(self, side: int) -> str:
        """All men of a side, the king first."""
        parts = []
        for kind in range(KING, 0, -1):
            found = [self.at(s) for s in SQUARES
                     if self.p.b[s] == kind * side]
            if found:
                name = NAMES[kind] + ("s" if len(found) > 1 else "")
                parts.append(f"{name} {', '.join(found)}")
        name = COLORS[side].capitalize()
        return f"{name}: " + "; ".join(parts) + "."

    def last_text(self) -> str:
        g = self.game
        if not g.record:
            return "There was no move yet."
        move, short, taken = g.record[-1]
        piece = PAWN if move[2] else abs(g.p.b[move[1]])
        return f"{self.side_name(-g.side)}: " \
               f"{self.move_text(move, piece, taken)}{self.check_text()}."

    def check_text(self) -> str:
        g = self.game
        if not g.p.in_check():
            return ""
        return ", check" if g.legal else ", checkmate"

    def kings_text(self) -> str:
        p = self.p
        check = f"{COLORS[p.side].capitalize()} is in check." \
            if p.in_check() else "No check."
        return f"White king {self.at(p.kings[WHITE])}, black king " \
               f"{self.at(p.kings[BLACK])}. {check}"

    def taken_text(self) -> str:
        g = self.game
        parts = []
        for side in (self.near, -self.near):
            men = [NAMES[kind] for kind in g.taken(side)]
            verb = "have" if self.side_name(side) == "You" else "has"
            parts.append(f"{self.side_name(side)} {verb} taken "
                         f"{', '.join(men) or 'nothing'}.")
        return " ".join(parts)

    def typed_text(self) -> str:
        """What the four digits show."""
        signs = [("abcdefgh" if i % 2 == 0 else "12345678")[key]
                 for i, key in enumerate(self.typed)]
        return " ".join(signs)

    def turn_text(self) -> str:
        g = self.game
        text = f"Typed: {self.typed_text()}. " if self.typed else ""
        number = f"Move {g.p.full}. " if g.state != OVER else ""
        return number + text + self.what_to_do()

    # ---- keys ------------------------------------------------------------
    def press(self, key):
        g = self.game
        if ways := far_ways(key):
            self.jump(ways)
        elif key in ARROWS:
            self.look(ARROWS[key])
        elif self.thinking():
            return
        elif key in CLEAR:
            self.typed = []
            self.app.play("keys", "unmark")
            self.say("Clear.")
        elif key in DATA:
            self.type(DATA[key])
        elif key == pygame.K_SPACE:
            self.take_square()
        elif key == pygame.K_RETURN:
            self.enter()
        elif g.state != OVER:
            self.more_keys(key)

    def more_keys(self, key): ...

    def thinking(self) -> bool:
        return self.game.moving or self.game.side == self.game.computer

    def look(self, step):
        """The arrows follow the picture, also if black is at the bottom."""
        new = self.cursor + step * self.near
        if new not in SQUARES:
            self.app.play("keys", "edge")
            return
        self.show_square(new)

    def jump(self, ways):
        """As far as the board goes, in each of these ways."""
        new = self.cursor
        for way in ways:
            while new + ARROWS[way] * self.near in SQUARES:
                new += ARROWS[way] * self.near
        if new == self.cursor:
            self.app.play("keys", "edge")
            self.say(self.square_text(new))
            return
        self.show_square(new)

    def show_square(self, new):
        self.cursor = new
        self.app.play("keys", "square", is_light(new),
                      side=(new % 10 - 4.5) / 1.8 * self.near)
        self.say(self.square_text(new))

    def type(self, value):
        if len(self.typed) == 4:         # as on the handheld
            self.app.play("keys", "refused")
            self.say("Enter plays, Delete clears.")
            return
        self.typed = [*self.typed, value]
        self.app.play("keys", "typed")
        count = len(self.typed)
        if count % 2:
            self.say("abcdefgh"[value])
        else:
            self.typed_square()

    def take_square(self):
        """Space picks a piece up and puts it down. Putting it down plays
        the move, exactly as if both squares were typed."""
        g = self.game
        if self.seen >= 0:
            self.app.play("keys", "refused")
            self.say(self.what_to_do())
            return
        file, rank = self.cursor % 10 - 1, self.cursor // 10 - 2
        if len(self.typed) not in (0, 2):
            self.typed = []
        if len(self.typed) == 2 and self.square(0) == self.cursor:
            self.typed = []              # the same one again: put it back
            self.app.play("keys", "unmark")
            self.say("Put back.")
            return
        if not self.typed and g.p.b[self.cursor] * g.side <= 0:
            self.app.play("keys", "refused")
            self.say(self.no_piece(self.cursor))
            return
        self.typed = [*self.typed, file, rank]
        if len(self.typed) == 2:
            self.app.play("keys", "mark")
            self.typed_square()
            return
        start = self.square(0)
        if not self.enter():
            self.cursor = self.back = start

    def back_text(self) -> str:
        """After a refused move with Space the cursor is at the start."""
        start, self.back = self.back, 0
        return f" Back on {self.at(start)}." if start else ""

    def square(self, which: int) -> int:
        """The first or the second square that is typed."""
        file, rank = self.typed[which * 2:which * 2 + 2]
        return 21 + file + 10 * rank

    def typed_square(self):
        if len(self.typed) == 2:
            self.say(f"From {self.square_text(self.square(0))}")
        else:
            piece = self.game.p.b[self.square(1)]
            there = "" if not piece else \
                f", {NAMES[abs(piece)]} there"
            self.say(f"To {self.at(self.square(1))}{there}. Enter plays.")

    def enter(self) -> bool:
        """True if the move was accepted."""
        if len(self.typed) == 4:
            return self.send(self.square(0), self.square(1))
        elif self.typed:
            self.app.play("keys", "refused")
            self.say("The move is not complete.")
        else:
            self.app.play("keys", "refused")
            self.say("Type a move first, such as E 2 E 4.")
        return False

    def send(self, start, to) -> bool:
        """Play from square to square. A new queen, unless told else."""
        g = self.game
        moves = [m for m in g.legal if m[:2] == (start, to)]
        if len(moves) > 1:
            self.new_piece(moves)
            return True
        self.typed = []
        self.cursor = to if moves else self.cursor
        self.app.be_quiet()
        return g.play(moves[0] if moves else (start, to, 0))

    def new_piece(self, moves):
        self.typed = []
        self.game.play(next(m for m in moves if m[2] == QUEEN))

    # ---- what happened ---------------------------------------------------
    def on_illegal(self, move):
        self.app.play("arcade" if self.SOUNDS else "keys", "refused")
        self.after = 0.2
        self.note(self.why_not(move) + self.back_text(), log=False)

    SOUNDS = True                        # the original has none

    def no_piece(self, square) -> str:
        return f"No {COLORS[self.game.side]} piece on {self.at(square)}."

    def why_not(self, move) -> str:
        """A short reason, without giving anything away."""
        g = self.game
        piece = g.p.b[move[0]] * g.side
        if piece <= 0:
            return self.no_piece(move[0])
        check = g.p.in_check()
        for attempt in g.p.tries():
            if attempt[:2] == move[:2]:
                return "Your king would " + (
                    "still be" if check else "be") + " in check."
        return f"The {NAMES[piece]} cannot go from {self.at(move[0])} to " \
               f"{self.at(move[1])}."

    def noise(self, name, *details):
        if self.SOUNDS:
            self.app.play("arcade", name, *details)

    def on_moved(self, side, move, piece, taken, check):
        g = self.game
        self.seen = -1
        mine = side == (g.human or WHITE)
        if move[2]:
            self.noise("crown")
        elif piece == KING and abs(move[1] - move[0]) == 2:
            self.noise("castle")
        elif taken:
            self.noise("take", mine)
        else:
            self.noise("put", mine)
        self.after = 0.3
        if check and g.legal:
            self.noise("check")
            self.after = 0.5
        end = "" if g.state == OVER else self.check_text()
        text = f"{self.move_text(move, piece, taken)}{end}."
        short = f"{g.record[-1][1]}."
        if side == g.computer or not g.human:
            self.cursor = move[1]
        self.note(text, short=short)

    REASONS = {"time": "The time is up."}

    def on_game_over(self, winner, reason):
        g = self.game
        good = winner == g.human or not g.human
        if reason == "checkmate":
            self.noise("mate" if good else "lose")
        else:
            self.noise("win" if winner and good else "lose" if winner
                       else "tie")
        self.after = 1.0
        text = self.REASONS.get(reason, reason.capitalize() + ".")
        if winner:
            name = self.side_name(winner)
            text += f" {name} win." if name == "You" else f" {name} wins."
        else:
            text += " A draw."
        self.note(text + self.end_words(winner))

    def end_words(self, winner) -> str: return ""

    # ---- the rest --------------------------------------------------------
    def ready_text(self): return f"{self.app.line}."

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if self.thinking():
            return "The computer thinks."
        if len(self.typed) == 4:
            return "Enter plays the move."
        if len(self.typed) == 2:
            return "Go to the new square and press Space, or type it."
        who = f"You have {COLORS[g.side]}" if g.human else \
            f"{COLORS[g.side].capitalize()} moves"
        return f"{who}. Type a move, or choose with arrows and Space."

    def prompt(self): return self.what_to_do()

    def score_line(self):
        g = self.game
        last = g.record[-1][1] if g.record else "none"
        return f"Move {g.p.full}   {COLORS[g.side].capitalize()} to move" \
               f"   Last: {last}"

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.p.key, self.cursor, self.seen,
                tuple(self.typed), g.moving, int(g.clock[WHITE]),
                int(g.clock[BLACK]))

    @classmethod
    def learn_items(cls):
        return [("A light square", "keys", "square", (True,), 0),
                ("A dark square", "keys", "square", (False,), 0),
                ("The edge of the board", "keys", "edge", (), 0),
                ("A letter or number is typed", "keys", "typed", (), 0),
                ("A square is chosen", "keys", "mark", (), 0),
                ("Clear", "keys", "unmark", (), 0),
                ("Not possible", "keys", "refused", (), 0)]

    def try_out(self):
        self.typed = [4, 1, 4, 3]
        self.enter()


class PlayOriginal(PlayBoard):
    TOPIC, RECORD = "The original game", "original"
    SOUNDS = False
    HINT = ("Type a move, like E 2 E 4, and Enter   Arrows: the board   "
            "Space: pick up, put down   Delete: clear   W: turn   F1: help")
    HELP = [
        "This plays like the Chess Challenger by Fidelity of 1977, in its "
        "improved form with three levels. You have white and begin.",
        "Type a move with four keys: letter and number of the square your "
        "piece leaves, and of the square where it goes. So E 2 E 4 moves "
        "the pawn before your king. Enter plays it, and Delete clears.",
        "The digits under FROM and TO show your move, and later the move of "
        "the computer. One light says CHECK when your king is attacked, and "
        "the other says I LOSE when you have won.",
        "On the handheld the letter A and the number 1 are the same key, B "
        "and 2 too, and so on to H and 8. That works here as well.",
        "Arrow keys look at the board, square by square. You can also move "
        "without typing. Press Space on your piece to pick it up, go to "
        "another square with the arrows, and press Space to put it down. "
        "That plays the move, without Enter. If the move is not possible, "
        "you hear why and are back where the piece stands. Space on the same "
        "square puts the piece back.",
        "To castle, move the king two squares, like E 1 G 1. M is the key "
        "for a double move: after it you type the king's move, Enter, and "
        "then the rook's move and Enter.",
        "Enter alone goes through all men on the board, one by one. The "
        "digits show the square and a sign: 2 pawn, 4 knight, 6 bishop, 8 "
        "rook, A queen, C king. An E before it means that it is yours.",
        "A pawn at the other end becomes a queen. The handheld made no "
        "sound, so here you only hear sounds that help blind players."]
    KEYS = [*PlayBoard.KEYS,
            ("Enter alone", "Go through all men on the board"),
            ("M", "Double move, for castling")]
    walking = -1                         # going through the men
    double: list | None = None           # the king's move of a double move

    def setup(self):
        self.game = Chess(self.seed, int(self.app.chosen[STRENGTH]),
                          pace=self.pace)

    def press(self, key):
        if key not in ACT:
            self.walking = -1
        super().press(key)

    def enter(self):
        if self.typed:
            self.walking = -1
            return super().enter()
        men = [s for s in SQUARES if self.game.p.b[s]]
        self.walking = (self.walking + 1) % len(men)
        self.cursor = men[self.walking]
        self.app.play("keys", "square", is_light(self.cursor))
        self.say(self.square_text(self.cursor))
        return False

    def more_keys(self, key):
        if key == pygame.K_m:
            self.double = None if self.double is not None else []
            self.app.play("keys", "typed")
            self.say("Double move. Type the king's move."
                     if self.double is not None else "One move.")

    def send(self, start, to):
        if self.double is None:
            return super().send(start, to)
        self.double.append((start, to))
        self.typed = []
        if len(self.double) == 1:
            self.say("Now the rook's move.")
            return True
        king, rook = self.double
        self.double = None
        # is the rook's move the right one for this castling?
        over = (king[0] + king[1]) // 2
        corner = king[0] + (3 if king[1] > king[0] else -4)
        self.app.be_quiet()
        return self.game.play((*king, 0) if abs(king[1] - king[0]) == 2
                              and rook == (corner, over) else (*rook, 0))

    def on_moved(self, side, move, piece, taken, check):
        self.double = None
        super().on_moved(side, move, piece, taken, check)

    def digits(self) -> str:
        """The four digits, as the handheld would show them."""
        g = self.game
        if self.walking >= 0:
            piece = g.p.b[self.cursor]
            sign = SIGNS[abs(piece)]
            return name_of(self.cursor).upper() + (
                "E" if piece > 0 else " ") + sign
        if self.typed:
            return self.typed_text().replace(" ", "").upper().ljust(4)
        if g.record:
            start, to, _ = g.record[-1][0]
            return (name_of(start) + name_of(to)).upper()
        return "    "

    def end_words(self, winner):
        if winner != WHITE:
            return ""
        return self.keep(int(self.app.chosen[STRENGTH]))

    def draw(self, panel, surface):
        g = self.game
        lost = g.state == OVER and g.result == "1-0"
        panel.handheld(surface, self.p, self.cursor, self.digits(),
                       g.p.in_check() and g.side == WHITE, lost, g.moving)
