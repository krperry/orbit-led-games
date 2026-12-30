"""The extended games: other boards, a time limit, undo and hints."""
import math

import pygame

from boards import COLUMNS, RECTANGLES, ROWS, SHAPES, place_name
from classic import NO_CLOCK, PegGame
from handheld import DIRECTIONS, PlayPegs
from panel import RED, WHITE
from shell import plural

SIZE, CORNERS, LIMIT = ("Size of the rectangle", "Jumps across the corners",
                        "Time limit")
HOLE, UNDO, HINTS = "First hole", "Undo", "Hints"
BY_BOARD, RECTANGLE = "by the board", "Rectangle"
LIMITS = {"off": 0, "10 minutes": 600, "5 minutes": 300, "3 minutes": 180,
          "2 minutes": 120, "1 minute": 60}
OPTIONS = {
    SIZE: (tuple(RECTANGLES), "7 by 6"),
    CORNERS: ((BY_BOARD, "on", "off"), BY_BOARD),
    LIMIT: (tuple(LIMITS), "off"),
    HOLE: (("the usual one", "a new one each time"), "the usual one"),
    UNDO: (("on", "off"), "on"), HINTS: (("on", "off"), "off")}
ANGLES = {"up": -90, "up right": -45, "right": 0, "down right": 45,
          "down": 90, "down left": 135, "left": 180, "up left": -135}


def record_name(board, corners: bool) -> str:
    """Games with other jumps are other games, and have their own record."""
    return f"{board.name}{', corners' * (corners and not board.six)}"


def records() -> dict[str, str]:
    found = {}
    for board in (*RECTANGLES.values(), *SHAPES.values()):
        for corners in (False,) if board.six else (False, True):
            how = "" if board.six else (
                " with jumps across the corners" if corners
                else " with straight jumps")
            found[record_name(board, corners)] = (
                f"{board.name}{how}: lights left, {{}}")
    return found


def clock_text(seconds: int) -> str:
    minutes, seconds = divmod(seconds, 60)
    return " ".join([plural(minutes, "minute")] * (minutes > 0)
                    + [plural(seconds, "second")]
                    * (seconds > 0 or not minutes))


class PlayBoard(PlayPegs):
    TOPIC = "The extended boards"
    HINT = ("Letter and number: a light   Arrows, Home, End, Page Up, Page "
            "Down: jump   S: shape   O: holes   U: undo   F1: help")
    HELP = [
        "The game is the same as the original: jump over a light into a "
        "hole, and leave a single light. But here you choose the board, and "
        "there are undo and hints.",
        "The rectangle can be 6 by 5, as in the original, up to 10 by 9, "
        "with columns A to J and rows 1 to 9. The plus is the well-known "
        "English board. The big plus has longer arms. The uneven plus has "
        "two long arms and two short ones. The French board and the diamond "
        "are old boards too.",
        "On the triangles, the hexagon and the star, each light touches six "
        "others. There lights jump left, right and across the corners, with "
        "Home, Page Up, End and Page Down, but not straight up or down. In "
        "a triangle, row 1 has only A, row 2 has A and B, and so on.",
        "By the board, lights jump across the corners on the rectangles and "
        "the diamond, and only straight on the others. In the options you "
        "can turn this on or off for all boards but the ones with six ways.",
        "A time limit is set in the options, from ten minutes down to one. "
        "The first hole is always one from which a single light can be left. "
        "A perfect game leaves it where the first hole was.",
        "S tells the shape of the board, and O the holes. L, M and T work "
        "as in the original. U takes a jump back, K gives a hint, and X "
        "starts the same board again. The time goes on. A game with undo or "
        "a hint does not count for the high scores."]
    KEYS = [("A to J and 1 to 9", "Choose a light"),
            ("Arrow keys", "Jump up, down, left or right"),
            ("Home, Page Up, End, Page Down", "Jump across the corners"),
            ("S", "The shape of the board"), ("O", "The holes"),
            ("L", "The lights, row by row"),
            ("M", "The lights that can jump"),
            ("T", "The time, and how many are left"),
            ("U", "Undo"), ("K", "Hint"),
            ("X", "The same board again")]

    def setup(self, shape=RECTANGLE, help_=False):
        chosen = self.app.chosen
        board = (RECTANGLES[chosen[SIZE]] if shape == RECTANGLE
                 else SHAPES[shape])
        corners = (board.corners if chosen[CORNERS] == BY_BOARD
                   else chosen[CORNERS] == "on") and not board.six
        self.hints = help_ or chosen[HINTS] == "on"
        self.practice = help_
        self.game = PegGame(
            self.seed, NO_CLOCK, board, corners,
            limit=0 if help_ else LIMITS[chosen[LIMIT]],
            undo=help_ or chosen[UNDO] == "on",
            hole=board.usual_hole(corners)
            if chosen[HOLE] == "the usual one" else None)
        self.RECORD = record_name(board, corners)

    # ---- keys ------------------------------------------------------------
    def questions(self):
        found = {pygame.K_l: self.lights_text, pygame.K_o: self.holes_text,
                 pygame.K_m: self.moves_text, pygame.K_t: self.time_text,
                 pygame.K_s: self.shape_text}
        return found

    def press(self, key):
        g, board = self.game, self.game.board
        if pygame.K_a <= key <= pygame.K_j:
            if key - pygame.K_a < board.wide:
                g.letter(key - pygame.K_a)
            else:
                self.no_button(f"The last column is {COLUMNS[board.wide - 1]}"
                               ".")
        elif pygame.K_1 <= key <= pygame.K_9:
            if key - pygame.K_1 < board.high:
                g.number(key - pygame.K_1)
            else:
                self.no_button(f"The last row is {board.high}.")
        elif key in DIRECTIONS:
            g.go(DIRECTIONS[key])
        elif key == pygame.K_u:
            g.undo()
        elif key == pygame.K_x:
            g.again()
        elif key == pygame.K_k:
            if self.hints:
                g.ask_hint()
            else:
                self.no_button("Hints are off. You can turn them on in the "
                               "options.")

    def no_button(self, why):
        self.app.play("arcade", "bad")
        self.say(why)

    # ---- what happened ---------------------------------------------------
    def no_such_way(self):
        return ("On this board, lights jump left, right and across the "
                "corners." if self.game.board.six else
                "Lights do not jump across the corners in this game.")

    def on_undone(self, start, over, end, left):
        self.app.play("arcade", "back")
        self.note(f"Taken back. {place_name(start)} and {place_name(over)} "
                  f"are on again, and {place_name(end)} is a hole. {left} "
                  "left.", short=f"Taken back. {left} left.")

    def on_no_undo(self, off):
        self.no_button("Undo is off in the options." if off else
                       "There is no jump to take back.")

    def on_again(self):
        self.app.play("arcade", "back")
        self.note(f"The same board again. {self.holes_text()}")

    def on_hint(self, path, left):
        if not path:
            self.note("No light can jump.")
            return
        place, way = path[0]
        self.note(f"{place_name(place)} could jump {way}. "
                  + ("From here a single light can be left." if left == 1
                     else "The best way that was found from here leaves "
                     f"{left}."))

    def on_stuck(self, left):
        self.app.play("arcade", "lose")
        self.after = 0.9
        self.note(f"No light can jump any more. {plural(left, 'light')} "
                  f"left.{self.keep_left(left)} U takes a jump back, X "
                  "starts this board again, and Escape opens the menu.")

    def on_time(self, time):
        left = self.game.most - time
        if left in (60, 30, 10):
            self.app.play("keys", "step")
            self.note(f"{clock_text(left)} left.", log=False, needed=False)
        elif 0 < left <= 5:
            self.app.play("keys", "step")

    def on_game_over(self, left, why):
        g = self.game
        self.app.play("arcade", "win" if why == "win" else "lose")
        self.after = 0.9
        best = self.keep_left(left)
        if why == "win":
            perfect = (" It is where the first hole was. A perfect game!"
                       if g.dots == {g.hole} else "")
            self.note(f"Only one light is left. You did it!{perfect}{best}")
        else:
            self.note(("The time is over." if why == "time" else
                       "No light can jump any more.")
                      + f" {plural(left, 'light')} left.{best}")

    def keep_left(self, left):
        return ("" if self.practice or self.game.helped
                else self.keep(left))

    # ---- words -----------------------------------------------------------
    def shape_text(self):
        """Rows that are alike are told together."""
        board, parts = self.game.board, []
        for y in range(board.high):
            row = [x for x, other in board.places if other == y]
            if parts and parts[-1][2] == row:
                parts[-1][1] = y
            else:
                parts.append([y, y, row])
        words = []
        for first, last, row in parts:
            name = (f"Row {ROWS[first]}" if first == last else
                    f"Rows {ROWS[first]} to {ROWS[last]}")
            words.append(f"{name}: {COLUMNS[row[0]]}" + (
                f" to {COLUMNS[row[-1]]}" if len(row) > 1 else "") + ".")
        ways = ("Lights jump left, right and across the corners."
                if board.six else "Lights jump straight and across the "
                "corners." if self.game.corners else
                "Lights jump only straight.")
        return (f"{self.title()}, {len(board.places)} places. "
                f"{' '.join(words)} {ways}")

    def title(self):
        name = self.game.board.name
        return f"{RECTANGLE}, {name}" if name in RECTANGLES else name

    def time_text(self):
        g = self.game
        time = (f"{clock_text(g.most - g.time)} to go. " if g.unit
                else "There is no time limit. ")
        return f"{time}{plural(len(g.dots), 'light')} left."

    def ready_text(self):
        return f"{self.shape_text()} {self.holes_text()} {self.what_to_do()}"

    def what_to_do(self):
        if self.game.stuck:
            return ("No light can jump. U takes a jump back, and X starts "
                    "this board again.")
        return super().what_to_do()

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (*super().board_view(), g.jumps, g.stuck)

    def spots(self, box):
        """Where each place is drawn, and how far apart they are."""
        board = self.game.board
        lean = 0.5 if board.six else 0
        flat = {(x, y): (x - y * lean, y * (0.87 if board.six else 1))
                for x, y in board.places}
        lows = [min(p[i] for p in flat.values()) for i in (0, 1)]
        highs = [max(p[i] for p in flat.values()) for i in (0, 1)]
        gap = min(84, box.w / (highs[0] - lows[0] + 1),
                  box.h / (highs[1] - lows[1] + 1))
        return {place: (round(box.centerx + (x - (lows[0] + highs[0]) / 2)
                              * gap),
                        round(box.centery + (y - (lows[1] + highs[1]) / 2)
                              * gap))
                for place, (x, y) in flat.items()}, gap

    def draw(self, panel, surface):
        g, board = self.game, self.game.board
        shell_, dark = (226, 222, 210), (52, 50, 54)
        panel.body(surface, (52, 138, 1096, 548), shell_, radius=26)
        lens = pygame.Rect(72, 154, 690, 514)
        panel.lens(surface, lens)
        spots, gap = self.spots(lens.inflate(-70, -50).move(12, 10))
        blink = g.ticks // 25 % 2
        size = int(min(17, gap * 0.27))
        for place, spot in spots.items():
            on = place in g.dots
            if place == g.chosen or g.jump and place in g.jump[::2]:
                on = blink
            if on:
                panel.light(surface, spot, "dot", RED, size)
            else:
                pygame.draw.circle(surface, WHITE if panel.contrast
                                   else (120, 52, 58), spot, size, 2)
            if board.six:
                panel.text(surface, place_name(place),
                           (spot[0], spot[1] + size + 9), 13)
        if not board.six:                # the names of columns and rows
            left = min(x for x, _ in spots.values()) - gap * 0.62
            top = min(y for _, y in spots.values()) - gap * 0.58
            for (x, y), spot in spots.items():
                panel.text(surface, COLUMNS[x], (spot[0], top), 17)
                panel.text(surface, ROWS[y], (left, spot[1]), 17)
        ink = WHITE if panel.contrast else dark
        panel.text(surface, self.title(), (954, 168), 22, ink)
        left = g.most - g.time
        for x, name, text in (
                (870, "TIME", f"{left // 60}:{left % 60:02}" if g.unit
                 else "--"), (1050, "LIGHTS", f"{len(g.dots):2}")):
            panel.lens(surface, (x - 74, 188, 148, 62))
            panel.segments_at(surface, (x, 219), text, 17)
            panel.text(surface, name, (x, 264), 14, ink)
        for row, names, count, chosen in (
                (0, COLUMNS, board.wide, g.column),
                (2, ROWS, board.high, g.row)):
            for i, name in enumerate(names[:count]):
                panel.key(surface, (
                    806 + i % 5 * 62, 284 + (row + i // 5) * 44, 36, 34),
                    name, getattr(pygame, f"K_{name.lower()}"), dark, WHITE,
                    17, lit=i == chosen, round_=True)
        keys = {way: key for key, way in DIRECTIONS.items()}
        for way in g.directions:
            angle = math.radians(ANGLES[way])
            x, y = 900 + 74 * math.cos(angle), 566 + 74 * math.sin(angle)
            panel.key(surface, (x - 20, y - 20, 40, 40), "", keys[way], dark,
                      round_=True)
            pygame.draw.line(surface, WHITE, (x, y), (
                x + 13 * math.cos(angle), y + 13 * math.sin(angle)), 4)
        panel.text(surface, "JUMP", (900, 566), 15, ink)
        for i, (name, key, on) in enumerate((
                ("UNDO", pygame.K_u, g.can_undo),
                ("HINT", pygame.K_k, self.hints),
                ("AGAIN", pygame.K_x, True))):
            if on:
                panel.key(surface, (1020, 496 + i * 50, 100, 38), name, key,
                          dark, WHITE, 16)

    @classmethod
    def learn_items(cls):
        return [*(item for item in super().learn_items()
                  if item[0] != "Ten more on the clock"),
                ("A jump is taken back", "arcade", "back", (), 0),
                ("The time runs out", "keys", "step", (), 0)]
