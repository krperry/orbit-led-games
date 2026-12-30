"""Keys, words, sounds and picture of the original peg game."""
import math

import pygame

from boards import COLUMNS, ROWS, WAYS, place_name
from classic import AMATEUR, NO_CLOCK, PROFESSIONAL, PegGame, everywhere
from panel import BLACK, RED, WHITE
from players import OVER, Play
from shell import plural

CLOCK = "Clock"
OPTIONS = {CLOCK: ((AMATEUR, PROFESSIONAL, NO_CLOCK), AMATEUR)}
DIRECTIONS = {
    pygame.K_UP: "up", pygame.K_DOWN: "down", pygame.K_LEFT: "left",
    pygame.K_RIGHT: "right", pygame.K_HOME: "up left",
    pygame.K_PAGEUP: "up right", pygame.K_END: "down left",
    pygame.K_PAGEDOWN: "down right"}


class PlayPegs(Play):
    TOPIC, RECORD, LESS = "The original peg game", "pegs", True
    HINT = ("A to F and 1 to 5: a light   Arrows, Home, End, Page Up, Page "
            "Down: jump   L: the lights   M: moves   F1: help")
    HELP = [
        "This plays Grandstand's Electronic Solitaire, a peg game of "
        "lights from about 1980. There are six columns, A to F, and five "
        "rows, 1 to 5. 29 lights are on, and one place is a hole.",
        "A light jumps over a light beside it, into a hole right behind it. "
        "The light in the middle goes out. It can jump up, down, left, right "
        "and across the corners. Try to leave a single light.",
        "Press the letter and the number of a light, in any order. It "
        "blinks. Then press an arrow key for the way to jump. Home, Page "
        "Up, End and Page Down jump across the corners.",
        "The clock counts to 99, and then the game is over. With the "
        "professional setting it runs twice as fast. You can also turn it "
        "off.",
        "L reads all lights, row by row. H or O tells the holes. M tells "
        "which lights can jump, and T the time and how many lights are left."]
    KEYS = [("A to F and 1 to 5", "Choose a light"),
            ("Arrow keys", "Jump up, down, left or right"),
            ("Home, Page Up, End, Page Down", "Jump across the corners"),
            ("L", "The lights, row by row"), ("H or O", "The holes"),
            ("M", "The lights that can jump"),
            ("T", "The time, and how many are left")]

    def setup(self):
        self.game = PegGame(self.seed, self.app.chosen[CLOCK])

    def questions(self):
        return {pygame.K_l: self.lights_text, pygame.K_h: self.holes_text,
                pygame.K_o: self.holes_text,
                pygame.K_m: self.moves_text, pygame.K_t: self.time_text}

    def press(self, key):
        g = self.game
        if pygame.K_a <= key <= pygame.K_f:
            g.letter(key - pygame.K_a)
        elif pygame.K_1 <= key <= pygame.K_5:
            g.number(key - pygame.K_1)
        elif key in DIRECTIONS:
            g.go(DIRECTIONS[key])

    # ---- what happened ---------------------------------------------------
    def on_half(self, column, row):
        self.app.play("arcade", "key_tone")
        self.say(COLUMNS[column] if column is not None else ROWS[row])

    def on_chosen(self, place):
        ways = self.game.ways(place)
        self.app.play("arcade", "dot")
        self.say(f"{place_name(place)}. " + (
            f"Can jump {', '.join(ways)}." if ways else "Cannot jump."))

    def on_error(self, why, place):
        self.app.play("arcade", "bad")
        self.say({"hole": lambda: f"{place_name(place)} is a hole.",
                  "outside": lambda: f"{place_name(place)} is not on this "
                  "board.",
                  "no such way": lambda: self.no_such_way(),
                  "no jump": lambda: f"{place_name(place)} cannot jump "
                  "there.", "choose first": lambda: "First choose a light "
                  "with a letter and a number."}[why]())

    def no_such_way(self):
        return "Lights do not jump that way on this board."

    def on_jumped(self, start, over, end, left):
        self.app.play("arcade", "jump")
        self.note(f"{place_name(start)} jumps to {place_name(end)}. "
                  f"{place_name(over)} goes out. {left} left.",
                  short=f"{place_name(end)}. {left} left.")

    def on_time(self, time):
        if time % 10 == 0 and time < 99 and time >= 50:
            self.app.play("keys", "step")
            self.note(f"Time {time}.", log=False, needed=False)

    def on_game_over(self, left, why):
        g = self.game
        self.app.play("arcade", "win" if why == "win" else "lose")
        self.after = 0.9
        if why == "win":
            best = self.keep(g.time) if g.unit else ""
            self.note(f"Only one light is left. You did it"
                      f"{f' in {g.time}' * bool(g.unit)}!{best}")
        else:
            self.note(("The time is over." if why == "time" else
                       "No light can jump any more.")
                      + f" {plural(left, 'light')} left.")

    # ---- words -----------------------------------------------------------
    def lights_text(self):
        g, words = self.game, []
        for y in range(g.board.high):
            row = [x for x, other in g.board.places if other == y]
            on = [COLUMNS[x] for x in row if (x, y) in g.dots]
            words.append(f"Row {ROWS[y]}: " + (
                "all" if len(on) == len(row) else ", ".join(on) or "none")
                + ".")
        return " ".join(words)

    def holes_text(self):
        holes = [place_name(p) for p in self.game.board.places
                 if p not in self.game.dots]
        return f"{plural(len(holes), 'hole')}: {', '.join(holes)}."

    def moves_text(self):
        found = [f"{place_name(p)} {' or '.join(ways)}"
                 for p, ways in self.game.all_moves().items()]
        return f"{'; '.join(found)}." if found else "No light can jump."

    def time_text(self):
        g = self.game
        time = f"Time {g.time} of 99. " if g.unit else "The clock is off. "
        return f"{time}{plural(len(g.dots), 'light')} left."

    def ready_text(self):
        return f"Peg Jump. {self.holes_text()} {self.what_to_do()}"

    def what_to_do(self):
        if self.game.chosen:
            return "Press an arrow key for the way to jump."
        return "Choose a light with a letter and a number."

    def prompt(self):
        return ("Press Enter for the menu." if self.game.state == OVER
                else self.what_to_do())

    def score_line(self):
        return f"{len(self.game.dots)} left"

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (g.state, g.time, g.column, g.row, len(g.dots),
                g.ticks // 25 % 2 if g.chosen or g.jump else 0)

    def draw(self, panel, surface):
        g = self.game
        shell_, dark = (226, 222, 210), (52, 50, 54)
        panel.body(surface, (420, 372, 360, 324), shell_, radius=26)
        panel.body(surface, (370, 136, 460, 246), shell_, radius=22)
        panel.lens(surface, (392, 148, 416, 220))
        panel.segments_at(surface, (600, 176), f"{g.time:2}" if g.unit
                          else "--", 15)
        panel.text(surface, "TIME", (668, 176), 14)
        pygame.draw.rect(surface, WHITE, (450, 200, 300, 160), 2,
                         border_radius=6)
        for side in (404, 756):          # the grille of the speaker
            for i in range(27):
                pygame.draw.circle(surface, (110, 108, 112), (
                    side + 6 + i % 3 * 14, 214 + i // 3 * 17), 3)
        blink = g.ticks // 25 % 2
        for x, y in everywhere():
            place = (482 + x * 47, 230 + y * 28)
            on = (x, y) in g.dots
            if (x, y) == g.chosen or g.jump and (x, y) in g.jump[::2]:
                on = blink
            if on:
                panel.light(surface, place, "dot", RED, 7)
            else:
                pygame.draw.circle(surface, (70, 30, 34), place, 3)
        for x, letter in enumerate(COLUMNS[:6]):
            panel.text(surface, letter, (482 + x * 47, 211), 13)
        for y, digit in enumerate(ROWS[:5]):
            for x in (460, 740):
                panel.text(surface, digit, (x, 230 + y * 28), 13)
        keys = [(c, getattr(pygame, f"K_{c.lower()}")) for c in COLUMNS[:6]] + [
            (r, getattr(pygame, f"K_{r}")) for r in ROWS[:5]]
        for i, (label, key) in enumerate(keys):
            x, y = 452 + i % 6 * 56, 398 + i // 6 * 46
            panel.key(surface, (x, y, 32, 32), label, key, dark, WHITE, 15,
                      lit=i == g.column or i - 6 == g.row, round_=True)
        pygame.draw.circle(surface, WHITE if panel.contrast else BLACK,
                           (600, 594), 92, 4)
        panel.text(surface, "PEG JUMP", (600, 594), 13,
                   WHITE if panel.contrast else BLACK)
        ways = {way: key for key, way in DIRECTIONS.items()}
        for i, way in enumerate(WAYS):
            angle = math.radians(i * 45 - 90)
            x = 600 + 66 * math.cos(angle)
            y = 594 + 66 * math.sin(angle)
            panel.key(surface, (x - 18, y - 18, 36, 36), "", ways[way], dark,
                      round_=True)

    @classmethod
    def learn_items(cls):
        return [("A button", "arcade", "key_tone", (), 0),
                ("A light is chosen", "arcade", "dot", (), 0),
                ("A light jumps", "arcade", "jump", (), 0),
                ("A mistake", "arcade", "bad", (), 0),
                ("Only one light is left", "arcade", "win", (), 0),
                ("The game is over", "arcade", "lose", (), 0),
                ("Ten more on the clock", "keys", "step", (), 0)]

    def try_out(self):
        g = self.game
        place, ways = next(iter(g.all_moves().items()))
        g.letter(place[0])
        g.number(place[1])
        g.go(ways[0])
