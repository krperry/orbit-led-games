"""Keys, words and sounds of checkers, and of the original."""
import pygame

from game import Checkers
from players import ACT, OVER, Play
from rules import BLACK, KING, MAN, WHITE, place
from shell import plural

STRENGTH, NAMING = "Level of play", "Names of the squares"
NUMBERS, ROWS = "numbers", "rows and columns"
COLORS = {BLACK: "black", WHITE: "white"}
KINDS = {MAN: "man", KING: "king"}
CLEAR = (pygame.K_DELETE,)
TO = (pygame.K_t, pygame.K_MINUS, pygame.K_KP_MINUS)
DIGITS = {**{pygame.K_0 + i: i for i in range(10)},
          **{key: i for i, key in enumerate((
              pygame.K_KP0, pygame.K_KP1, pygame.K_KP2, pygame.K_KP3,
              pygame.K_KP4, pygame.K_KP5, pygame.K_KP6, pygame.K_KP7,
              pygame.K_KP8, pygame.K_KP9))}}
ARROWS = {pygame.K_UP: (1, 0), pygame.K_DOWN: (-1, 0),
          pygame.K_LEFT: (0, -1), pygame.K_RIGHT: (0, 1)}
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
    KEYS = [("Arrow keys", "Go one square, also over the blank ones"),
            ("Control with an arrow key",
             "Go to the end of the row or column"),
            ("Home and End", "The top left corner, and the bottom left corner"),
            ("Control with Home and End",
             "The top right corner, and the bottom right corner"),
            ("0 to 9", "Type the numbers of the squares"),
            ("T or Minus", "To: after a number with one digit"),
            ("Space", "Pick up a man, and on another square put it down"),
            ("Enter", "Play the move that is typed"),
            ("Delete", "Clear what is typed"),
            ("W", "Who moves, and what is typed"), ("L", "The last move"),
            ("P and O", "Your men, and the other side's men"),
            ("C", "Count the men")]
    typed = ("", "")                     # the numbers under FROM and TO
    part = 0                             # which of them is typed
    focus = (0, 1)                       # row and column, as place() has them
    seen = -1                            # a position of the past, or -1
    past = None
    back = None                          # where a refused man stands again
    SOUNDS = True                        # the original has none
    LEAD = True                          # go to a man that must jump
    MAN_FIRST = "Type the number of your man first."
    TWO_SQUARES = "Type the numbers of two squares, such as 11 and 15."
    HOW = "Type two numbers"

    def questions(self):
        return {pygame.K_w: self.turn_text, pygame.K_l: self.last_text,
                pygame.K_p: lambda: self.men_text(self.near),
                pygame.K_o: lambda: self.men_text(-self.near),
                pygame.K_c: self.count_text}

    @property
    def near(self) -> int:
        """The side at the bottom of the picture."""
        return self.game.human or self.game.side

    @property
    def cells(self) -> list[int]:
        """The board that is looked at."""
        return self.game.cells() if self.seen < 0 else self.past.cells

    @property
    def size(self) -> int:
        return self.game.rules.size

    @property
    def cursor(self) -> int | None:
        """The square that is looked at, or None on a blank one."""
        return self.square_there(*self.turned(*self.focus))

    @cursor.setter
    def cursor(self, square: int) -> None:
        self.focus = place(square, self.size)

    # ---- words -----------------------------------------------------------
    def name(self, square: int) -> str:
        """What a player types for a square."""
        return str(square + 1)

    def named(self, text: str) -> int | None:
        """The square with this name."""
        if text.isdigit() and 1 <= int(text) <= self.size ** 2 // 2:
            return int(text) - 1
        return None

    def written(self, text: str) -> str:
        """Moves of the record, with the names that the player types."""
        return text

    def at(self, square: int) -> str:
        """The number of a square, or its row and column from the player's
        left corner."""
        if self.app.chosen[NAMING] == NUMBERS:
            return self.name(square)
        row, column = self.spot(square)
        return f"row {row + 1} column {column + 1}"

    def blank_text(self) -> str:
        """The cursor is on a light square. Nothing ever stands there."""
        if self.app.chosen[NAMING] == NUMBERS:
            return "Blank."
        row, column = self.turned(*self.focus)
        return f"Row {row + 1} column {column + 1}, blank."

    def turned(self, row: int, column: int) -> tuple[int, int]:
        """From the board to the picture, and also the way back."""
        last = self.size - 1
        return (row, last - column) if self.near == BLACK else (
            last - row, column)

    def spot(self, square: int) -> tuple[int, int]:
        """Row from the bottom of the picture, and column from the left."""
        return self.turned(*place(square, self.size))

    def owner(self, side: int) -> str:
        if self.game.human:
            return "your" if side == self.game.human else "computer's"
        return COLORS[side]

    def side_name(self, side: int) -> str:
        if self.game.human:
            return "You" if side == self.game.human else "The computer"
        return COLORS[side].capitalize()

    def square_text(self, square: int) -> str:
        piece = self.cells[square]
        if not piece:
            return f"{self.at(square)}, empty."
        side = BLACK if piece > 0 else WHITE
        return f"{self.at(square)}, {self.owner(side)} {KINDS[abs(piece)]}."

    def move_text(self, move, man=True, crowned=False) -> str:
        """11 to 15. Or: King 10 to 17 to 26, takes 2."""
        path, taken = move
        text = " to ".join(self.at(s) for s in path)
        if not man:
            text = f"King {text}"
        if taken:
            text += f", takes {len(taken)}"
        if crowned:
            text += ", and is a king now"
        return text[0].upper() + text[1:]

    def men_text(self, side: int) -> str:
        parts = []
        for kind, name in ((KING, "king"), (MAN, "man")):
            found = [self.at(s) for s, piece in enumerate(self.cells)
                     if piece == kind * side]
            if found:
                if len(found) > 1:
                    name = {"king": "kings", "man": "men"}[name]
                parts.append(f"{name} {', '.join(found)}")
        return f"{COLORS[side].capitalize()}: " \
               f"{'; '.join(parts) or 'nothing'}."

    def count_text(self) -> str:
        parts = []
        for side in (self.near, -self.near):
            men = self.cells.count(side)
            kings = self.cells.count(KING * side)
            name = self.side_name(side)
            text = f"{name} {'have' if name == 'You' else 'has'} " \
                   f"{men} {'man' if men == 1 else 'men'}"
            if kings:
                text += f" and {plural(kings, 'king')}"
            parts.append(text + ".")
        return " ".join(parts)

    def last_text(self) -> str:
        g = self.game
        if not g.record:
            return "There was no move yet."
        before = g.at(len(g.record) - 1)
        move = g.record[-1][0]
        man = abs(before.cells[move[0][0]]) == MAN
        crowned = man and before.crowns(move[0][-1], before.side)
        return f"{self.side_name(-g.side)}: " \
               f"{self.move_text(move, man, crowned)}."

    def typed_text(self) -> str:
        start, to = self.typed
        if self.part == 0:
            return start
        return f"{start} to {to}".strip()

    def turn_text(self) -> str:
        text = f"Typed: {self.typed_text()}. " if self.typed[0] else ""
        return text + self.what_to_do()

    # ---- keys ------------------------------------------------------------
    def press(self, key):
        g = self.game
        if ways := far_ways(key):
            self.jump(ways)
        elif key in ARROWS:
            self.look(*ARROWS[key])
        elif self.thinking():
            return
        elif key in CLEAR:
            self.clear()
            self.app.play("keys", "unmark")
            self.say("Clear.")
        elif key in DIGITS:
            self.type(str(DIGITS[key]))
        elif key in TO:
            self.go_to()
        elif key == pygame.K_SPACE:
            self.take_square()
        elif key == pygame.K_RETURN:
            self.enter()
        elif g.state != OVER:
            self.more_keys(key)

    def more_keys(self, key): ...

    def thinking(self) -> bool:
        return self.game.moving or self.game.side == self.game.computer

    def clear(self):
        """In the middle of a jump the start stays."""
        self.typed, self.part = ("", ""), 0
        if self.game.so_far:
            self.typed, self.part = (self.name(self.game.so_far[-1]), ""), 1

    def square_there(self, row: int, column: int) -> int | None:
        """The dark square at a place in the picture."""
        if not (0 <= row < self.size and 0 <= column < self.size):
            return None
        row, column = self.turned(row, column)
        if (row + column) % 2 == 0:
            return None
        return (row * self.size + column) // 2

    def look(self, up, right):
        """One step, over dark and light squares alike, so that the gaps
        between the men can be found."""
        row, column = self.turned(*self.focus)
        row, column = row + up, column + right
        if not (0 <= row < self.size and 0 <= column < self.size):
            self.app.play("keys", "edge")
            return
        self.focus = self.turned(row, column)
        self.show_focus()

    def jump(self, ways):
        """To the edge of the board in each of these ways, also if a blank
        square is there."""
        row, column = here = self.turned(*self.focus)
        last = self.size - 1
        for up, right in (ARROWS[way] for way in ways):
            row = row if not up else last if up > 0 else 0
            column = column if not right else last if right > 0 else 0
        if (row, column) == here:
            self.app.play("keys", "edge")
            self.say(self.blank_text() if self.cursor is None
                     else self.square_text(self.cursor))
            return
        self.focus = self.turned(row, column)
        self.show_focus()

    def show_focus(self):
        half, square = self.size / 2, self.cursor
        side = (self.turned(*self.focus)[1] + 0.5 - half) / half * 1.8
        if square is None:
            self.app.play("keys", "blank", side=side)
            self.say(self.blank_text())
        else:
            self.app.play("keys", "square", self.cells[square], side=side)
            self.say(self.square_text(square))

    def type(self, digit):
        typed = self.typed[self.part]
        if len(typed) == 2:
            self.app.play("keys", "refused")
            self.say("Enter plays, Delete clears.")
            return
        typed += digit
        full = len(typed) == 2
        if full and not self.is_square(typed):
            self.app.play("keys", "refused")
            self.say(self.no_square(typed))
            self.put("")
            return
        self.put(typed)
        self.app.play("keys", "typed")
        if full:
            self.number_typed()
        else:
            self.say(digit)

    def put(self, text):
        self.typed = (text, "") if self.part == 0 else (self.typed[0], text)

    def is_square(self, text) -> bool:
        return self.named(text) is not None

    def no_square(self, typed) -> str:
        return f"There is no square {int(typed)}."

    def number_typed(self):
        """The name of a square is complete."""
        square = self.named(self.typed[self.part])
        if self.part == 0:
            self.part = 1
            self.say(f"From {self.square_text(square)}")
        else:
            self.say(f"To {self.at(square)}. Enter plays.")

    def go_to(self):
        if self.part == 0 and self.is_square(self.typed[0]):
            self.app.play("keys", "typed")
            self.number_typed()
        elif self.part == 0:
            self.app.play("keys", "refused")
            self.say(self.MAN_FIRST)

    def take_square(self):
        """Space picks a man up and puts it down. Putting it down plays the
        move, exactly as if both squares were typed."""
        if self.seen >= 0:
            self.app.play("keys", "refused")
            self.say(self.what_to_do())
            return
        if self.cursor is None:
            self.app.play("keys", "refused")
            self.say("This square is blank. Men only stand on the dark "
                     "squares.")
            return
        if self.part == 1 and self.named(self.typed[0]) == self.cursor \
                and not self.game.so_far:
            self.clear()                 # the same one again: put it back
            self.app.play("keys", "unmark")
            self.say("Put back.")
            return
        g = self.game
        if self.part == 0 and g.p.cells[self.cursor] * g.side <= 0:
            self.app.play("keys", "refused")
            self.say(self.no_man(self.cursor))
            return
        self.put(self.name(self.cursor))
        if self.part == 0:
            self.app.play("keys", "mark")
            self.number_typed()
            return
        start, path = self.named(self.typed[0]), g.so_far
        if not self.enter():
            if path and not g.so_far:    # the whole jump is taken back
                start = path[0]
            self.cursor = self.back = start

    def back_text(self) -> str:
        """After a refused move with Space the cursor is at the start."""
        start, self.back = self.back, None
        return "" if start is None else f" Back on {self.at(start)}."

    def enter(self) -> bool:
        """True if a move was played."""
        if self.part == 1 and self.is_square(self.typed[1]):
            start, to = map(self.named, self.typed)
            self.clear()
            self.app.be_quiet()
            return self.game.play(start, to)
        elif self.part == 0 and self.is_square(self.typed[0]):
            self.go_to()
        else:
            self.app.play("keys", "refused")
            self.say(self.TWO_SQUARES)
        return False

    # ---- what happened ---------------------------------------------------
    def noise(self, name, *details):
        if self.SOUNDS:
            self.app.play("arcade", name, *details)

    def lead(self) -> str:
        """If a man must jump, the cursor goes there. Says so, or nothing."""
        g = self.game
        if not self.LEAD or g.state == OVER or not g.must_jump or g.so_far:
            return ""
        men = sorted({m[0][0] for m in g.legal})
        if self.cursor not in men:
            self.cursor = men[0]
        who = "You" if g.human else COLORS[g.side].capitalize()
        more = f", one of {len(men)} men that can" if len(men) > 1 else ""
        return f" {who} must jump. On {self.at(self.cursor)}{more}."

    def on_illegal(self, start, to, many):
        self.app.play("arcade" if self.SOUNDS else "keys", "refused")
        self.after = 0.2
        why, back = self.why_not(start, to, many), self.back_text()
        g = self.game
        if g.must_jump and all(m[0][0] != start for m in g.legal):
            lead = self.lead()           # another man has to move
            if lead:
                why = "" if why == "You must jump." else why
                back = lead
        self.note((why + back).strip(), log=False)

    def no_man(self, square) -> str:
        return f"No {COLORS[self.game.side]} man on {self.at(square)}."

    def why_not(self, start, to, many) -> str:
        """A short reason, without giving the answer away."""
        g = self.game
        if many:
            return "There are two ways to jump there. Choose the next " \
                   "square only."
        if g.so_far:
            return "Your man must jump on."
        if g.p.cells[start] * g.side <= 0:
            return self.no_man(start)
        if g.must_jump:
            return "You must take the most men." if g.rules.most and any(
                m[0][0] == start for m in g.legal) else "You must jump."
        return f"{self.at(start)} to {self.at(to)} is not possible."

    def on_jump_on(self, to):
        self.noise("jump", 1, True)
        self.cursor = to
        self.clear()
        self.note(f"{self.at(to)}. Jump on.")

    def on_moved(self, side, move, man, crowned, kings):
        g = self.game
        self.seen = -1
        self.clear()
        mine = side == (g.human or BLACK)
        count = len(move[1])
        if count:
            self.noise("jump", count, mine)
        else:
            self.noise("put", mine)
        self.after = 0.2 + 0.13 * count
        if crowned:
            self.noise("crown")
            self.after += 0.3
        self.cursor = move[0][-1]
        text = f"{self.move_text(move, man, crowned)}."
        lead = self.lead() if side == g.computer or not g.human else ""
        self.note(text + lead,
                  short=f"{self.written(g.record[-1][1])}.{lead}")

    def on_game_over(self, winner, reason):
        good = winner == self.game.human or not self.game.human
        self.noise("tie" if not winner else "win" if good else "lose")
        self.after = 1.0
        text = f"{reason[0].upper()}{reason[1:]}."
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
        if g.so_far:
            return f"Jump on from {self.at(g.so_far[-1])}."
        if self.part == 1 and self.typed[1]:
            return "Enter plays the move."
        if self.part == 1:
            return "Go to the new square and press Space, or type it."
        who = f"You have {COLORS[g.side]}" if g.human else \
            f"{COLORS[g.side].capitalize()} moves"
        if g.must_jump:
            return f"{who}. You must jump."
        return f"{who}. {self.HOW}, or choose with arrows and Space."

    def prompt(self): return self.what_to_do()

    def score_line(self):
        g = self.game
        last = self.written(g.record[-1][1]) if g.record else "none"
        return f"Black {len(g.p.men(BLACK))}   White {len(g.p.men(WHITE))}" \
               f"   Last: {last}"

    def board_view(self):
        return (*super().board_view(), tuple(self.cells), self.focus,
                self.seen, self.typed, self.part, self.game.moving)

    @classmethod
    def learn_items(cls):
        return [("A blank square, where no man ever stands", "keys",
                 "blank", (), 0),
                ("An empty dark square", "keys", "square", (0,), 0),
                ("A black man", "keys", "square", (1,), 0),
                ("A white man", "keys", "square", (-1,), 0),
                ("A black king", "keys", "square", (2,), 0),
                ("A white king", "keys", "square", (-2,), 0),
                ("The edge of the board", "keys", "edge", (), 0),
                ("A digit is typed", "keys", "typed", (), 0),
                ("A square is chosen", "keys", "mark", (), 0),
                ("Clear", "keys", "unmark", (), 0),
                ("Not possible", "keys", "refused", (), 0)]

    def try_out(self):
        g = self.game
        path = g.legal[0][0]
        self.typed, self.part = (self.name(path[0]), self.name(path[1])), 1
        self.enter()


class PlayOriginal(PlayBoard):
    TOPIC, RECORD = "The original game", "original"
    SOUNDS = False
    HINT = ("Type two numbers, like 11 and 15, and Enter   Arrows: board   "
            "Space: pick up, put down   Delete: clear   W: turn   F1: help")
    HELP = [
        "This plays like the Checker Challenger by Fidelity of 1978, with "
        "its two levels. You have black and begin.",
        "The dark squares have the numbers 1 to 32. Your men begin on 1 to "
        "12, at the bottom. Number 1 is in the right corner, and each row "
        "counts from right to left, as you see it.",
        "Type the number of your man and then the number of the square "
        "where it goes, such as 11 15. After a number with one digit press "
        "T for To. Enter plays the move, and Delete clears it.",
        "Men go one square forward, corner to corner. They jump over a man "
        "of the other side to the empty square behind it, and take it. Who "
        "can jump must jump, and jump on with the same man. For a long jump "
        "type each square and Enter, or only the last one.",
        "When you must jump, the arrows start from a man that can jump, and "
        "you hear its square.",
        "A man on the last row becomes a king, and its move ends. Kings "
        "also go and jump backward. Who has no man or no move left loses.",
        "The digits show your move, and then the move of the computer. If "
        "the last two blink, the computer jumps more than once. A light "
        "says I WIN or I LOSE; it is the computer that speaks.",
        "Arrow keys go over the whole board, one square at a time. The "
        "light squares between the dark ones are blank: no man ever stands "
        "there. A dark square without a man is empty. Enter alone goes "
        "through all men, as the key PV did.",
        "You can also move without typing. Press Space on your man to pick "
        "it up, go to another square with the arrows, and press Space to put "
        "it down. That plays the move, without Enter. If the move is not "
        "possible, you hear why and are back where the man stands. Space on "
        "the same square puts the man back.",
        "The handheld made no sound, so here you only hear sounds that help "
        "blind players."]
    KEYS = [*PlayBoard.KEYS,
            ("Enter alone", "Go through all men on the board")]
    walking = -1

    def setup(self):
        self.game = Checkers(self.seed, int(self.app.chosen[STRENGTH]),
                             pace=self.pace)
        self.cursor = 8

    def press(self, key):
        if key == pygame.K_v:            # PV on the handheld
            self.walk()
            return
        if key not in ACT:
            self.walking = -1
        super().press(key)

    def enter(self):
        if self.typed[0]:
            self.walking = -1
            return super().enter()
        self.walk()
        return False

    def walk(self):
        men = [s for s, piece in enumerate(self.cells) if piece]
        self.walking = (self.walking + 1) % len(men)
        self.cursor = men[self.walking]
        self.show_focus()

    def digits(self) -> tuple[str, str]:
        """What stands under FROM and TO. How the handheld showed the men
        one by one is not known. Here TO has C for your men and E for the
        others, and an A after it for a king."""
        g = self.game
        if self.walking >= 0:
            piece = g.cells()[self.cursor]
            return f"{self.cursor + 1:2}", (
                "C" if piece > 0 else "E") + " A"[abs(piece) - 1]
        if self.typed[0]:
            return f"{self.typed[0]:>2}", f"{self.typed[1]:>2}"
        if g.record:
            path = g.record[-1][0][0]
            return f"{path[0] + 1:2}", f"{path[-1] + 1:2}"
        return "  ", "  "

    def end_words(self, winner):
        if winner != BLACK:
            return ""
        return self.keep(int(self.app.chosen[STRENGTH]))

    def draw(self, panel, surface):
        g = self.game
        over = g.state == OVER
        double = bool(not self.typed[0] and g.record and g.side == BLACK
                      and len(g.record[-1][0][1]) > 1)
        panel.handheld(surface, self, self.digits(), over and
                       g.winner == WHITE, over and g.winner == BLACK,
                       g.moving, double)
