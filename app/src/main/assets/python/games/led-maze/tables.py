"""The mazes with walls: explore, doors, treasures, map and race."""
import datetime

import pygame

from game import KEYS, STUDY, TURN_STEPS, WALK, Run
from handheld import ARROWS, COMPUTER, PERSON
from players import ACT, OVER, Play
from shell import plural

SIZE, LOOPS, CLOCK, EXIT, SAY, OTHER = (
    "Size", "Ways around", "Time limit", "Exit", "Open sides",
    "Other player")
CLOCKS = {"none": 0, "1 minute": 60, "3 minutes": 180, "5 minutes": 300}
AROUND = {"none": 0.0, "some": 0.12, "many": 0.3}
OPTIONS = {SIZE: (("5", "7", "9", "12"), "7"),
           LOOPS: (tuple(AROUND), "some"), CLOCK: (tuple(CLOCKS), "none"),
           EXIT: (("told", "hidden"), "told"),
           SAY: (("words and notes", "words", "notes"), "words and notes"),
           OTHER: ((COMPUTER, PERSON), COMPUTER)}
SIDE = {"west": -2.0, "east": 2.0}
AGAIN = 3.0                              # seconds to press Home twice


def name(cell) -> str:
    """Letters go from west to east, and numbers from north to south."""
    return f"{'ABCDEFGHIJKL'[cell[0]]} {cell[1] + 1}"


class PlayMaze(Play):
    TOPIC = "The mazes with walls"
    HINT = ("Arrows: walk   Space: the open sides   W: where   V: visited   "
            "T: moves   M: the map so far   F1: help")
    HELP = [
        "Here you walk through a maze with walls. North is up. Columns are "
        "letters from west to east, and rows are numbers from north to "
        "south. You start at the west side, and the exit is at the east "
        "side.",
        "Arrow keys walk one cell. After each step you hear the open sides: "
        "one note for each, always in the order north, east, south, west. "
        "North is the highest note and south the lowest; east is higher "
        "than west. The words say the same.",
        "You know only the cells where you have been, by ear and in the "
        "picture. Space tells the open sides again, and which of them you "
        "have not walked yet.",
        "M opens your map: now the arrows only look at cells that you know. "
        "M again closes it. H gives a hint, but then the result is not "
        "kept. Home, pressed twice, starts the same maze again.",
        "Keys and doors: a door needs the key with the same name. You pick "
        "up keys by walking there. There is always a way.",
        "Treasure hunt: you have oil for a number of steps. Bring treasures "
        "to the exit before it runs out. Farther ones are worth more.",
        "Map first: you see the whole maze and look at it with the arrows "
        "as long as you like. Enter hides it, and then you walk.",
        "In the race both players walk through the same maze, but each one "
        "knows only their own cells. A turn is four steps, or ends at a "
        "wall. The maze of the day is the same for everybody."]
    KEYS = [("Arrow keys", "Walk one cell, or look around on the map"),
            ("Space or Enter", "The open sides"),
            ("M", "Your map, and back"), ("W", "Where you and the exit are"),
            ("V", "How many cells you have visited"),
            ("T", "Moves, bumps and time"),
            ("H", "A hint: one step of a good way"),
            ("Home, twice", "The same maze from the start")]

    def setup(self, doors=0, treasures=0, study=False, race=False,
              daily=False, practice=False):
        chosen = self.app.chosen
        size, loops = int(chosen[SIZE]), AROUND[chosen[LOOPS]]
        if daily:
            self.seed = int(datetime.date.today().strftime("%Y%m%d"))
        if daily or practice:
            size, loops = 5 if practice else 9, 0.12
        limit = 0 if daily or practice else CLOCKS[chosen[CLOCK]]
        self.race, self.practice = race, practice
        self.two = race and chosen[OTHER] == PERSON
        told = practice or daily or chosen[EXIT] == "told"
        self.game = Run(size, self.seed, loops, limit, 2 if race else 1,
                        race and not self.two, doors, treasures, study,
                        told, self.pace)
        self.cursor = None
        self.asked = 0.0                 # Home was pressed
        kind = "doors" if doors else "treasure" if treasures else \
            "map" if study else "" if race or practice or daily else \
            "explore"
        usual = size == 7 and not limit
        self.RECORD = kind if usual else ""
        self.LESS = kind != "treasure"

    def questions(self):
        return {pygame.K_w: self.where_text, pygame.K_v: self.seen_text,
                pygame.K_t: self.time_text}

    def busy(self):
        g = self.game
        return g.moving or g.state == WALK and g.limit > 0

    # ---- keys ------------------------------------------------------------
    def press(self, key):
        g = self.game
        if g.moving:
            return
        if g.state == STUDY and self.cursor is None:
            self.cursor = g.maze.start
        if key in ARROWS and self.cursor:
            self.look(ARROWS[key])
        elif key in ARROWS:
            self.app.be_quiet()
            g.go(ARROWS[key])
        elif key in ACT and g.state == STUDY:
            self.cursor = None
            g.begin()
        elif key in ACT and self.cursor and self.cursor not in g.view():
            self.app.play("keys", "refused")
            self.say(f"{name(self.cursor)}, not visited.")
        elif key in ACT:
            self.play_open(self.cursor or g.me.at)
            self.say(self.sides_text(self.cursor or g.me.at, more=True))
        elif key == pygame.K_m and g.state == WALK:
            self.cursor = None if self.cursor else g.me.at
            self.app.play("keys", "mark" if self.cursor else "unmark")
            self.say(f"Your map. You are at {name(g.me.at)}. M closes it."
                     if self.cursor else
                     f"Map closed. You are at {name(g.me.at)}.")
        elif key == pygame.K_h and g.state == WALK:
            way = g.hint()
            self.app.play("keys", "openings", (way,))
            self.say(f"Go {way}.")
        elif key == pygame.K_HOME:
            self.again()

    def look(self, way):
        """The arrows on the map. Unknown cells tell nothing."""
        g = self.game
        new = g.maze.beside(self.cursor, way)
        if new is None:
            self.app.play("keys", "edge")
            return
        self.cursor = new
        if new not in g.view():
            self.app.play("keys", "refused")
            self.say(f"{name(new)}, not visited.")
            return
        self.play_open(new)
        self.say(f"{name(new)}. {self.sides_text(new)}{self.things(new)}")

    def again(self):
        """The same maze from the start."""
        if self.asked <= 0:
            self.asked = AGAIN
            self.say("Press Home again to start this maze again.")
            return
        self.app.start_play(self.app.line, self.seed)

    def listen(self, seconds):
        self.asked = max(0.0, self.asked - seconds)

    # ---- words for cells -------------------------------------------------
    def ways(self, cell, who=None):
        """Open sides in their order, for a cell that the player knows.

        who is the player who went there. In a race their last step also ends
        their turn, so it may be the other one's turn already.
        """
        return tuple(w for w in ("north", "east", "south", "west")
                     if w in self.game.view(who).get(cell, ()))

    def play_open(self, cell, who=None):
        if self.app.chosen[SAY] != "words":
            self.app.play("keys", "openings", self.ways(cell, who))

    def sides_text(self, cell, more=False, who=None):
        g = self.game
        parts = []
        for way in self.ways(cell, who):
            door = g.doors.get((cell, way))
            text = way
            if door is not None and door not in g.mine:
                text += f" with the {KEYS[door]} door"
            elif more and g.state == WALK \
                    and g.maze.beside(cell, way) not in g.me.seen:
                text += ", new"
            parts.append(text)
        return ("Open: " + ("; " if more else ", ").join(parts) + "."
                if parts else "No open side.")

    def things(self, cell):
        g = self.game
        text = ""
        if cell == g.maze.start:
            text += " The start."
        if cell == g.maze.exit and (g.told or g.state == STUDY):
            text += " The exit."
        if cell in g.keys and g.state == STUDY:
            text += f" The {KEYS[g.keys[cell]]} key."
        return text

    # ---- what happened ---------------------------------------------------
    def on_start(self):
        g = self.game
        if g.state == STUDY:
            self.note(f"Start {name(g.maze.start)}, exit "
                      f"{name(g.maze.exit)}. Look at the map with the "
                      "arrows. Enter hides it.")
            return
        where = f", and the exit is {name(g.maze.exit)}" if g.told else ""
        oil = f" Oil for {g.oil} steps." if g.oil else ""
        self.note(f"You are at {name(g.me.at)}{where}.{oil} "
                  + self.sides_text(g.me.at))

    def on_hidden(self):
        self.app.play("arcade", "turn", True)
        self.note(f"The map is hidden. You are at {name(self.game.me.at)}.")

    def on_moved(self, who, way, cell, new):
        g = self.game
        self.app.play("arcade", "walk", new, side=SIDE.get(way, 0))
        if who == g.computer:
            return                       # only its steps can be heard
        self.after = 0.1
        words = "" if self.app.chosen[SAY] == "notes" else \
            self.sides_text(cell, who=who)
        if cell != g.maze.exit:
            self.play_open(cell, who)
            self.note(words, log=False)
        self.log.append(f"{way.capitalize()} to {name(cell)}.")
        self.app.message = f"{name(cell)}. " \
                           + self.sides_text(cell, who=who)

    def on_bump(self, who, way):
        self.app.play("arcade", "bump", side=SIDE.get(way, 0))
        if who != self.game.computer:
            self.note(f"A wall in the {way}.", short="Wall.", log=False)

    def on_locked(self, door):
        self.app.play("arcade", "locked")
        self.note(f"The door needs the {KEYS[door]} key.")

    def on_door(self, door):
        self.app.play("arcade", "door")
        self.log.append(f"Through the {KEYS[door]} door.")

    def on_key(self, number):
        self.app.play("arcade", "key")
        self.note(f"You found the {KEYS[number]} key.")

    def on_treasure(self, worth, left):
        self.app.play("arcade", "treasure")
        self.note(f"A treasure worth {worth}! {left} left.")

    def on_oil(self, left): self.note(f"Oil for {left} steps.")

    def on_time_left(self, seconds):
        self.app.play("menu", "count_in", seconds == 1)
        if seconds >= 10:
            self.app.announce(0.1, f"{seconds} seconds.", needed=False)

    def on_turn(self, who):
        g = self.game
        self.app.play("arcade", "turn", who == 0)
        if self.two:
            self.note(f"Player {who + 1}, at {name(g.me.at)}. "
                      + self.sides_text(g.me.at), log=False)
        elif who == 0:
            self.note(f"Your turn, at {name(g.me.at)}. "
                      + self.sides_text(g.me.at), log=False)

    def on_game_over(self, winner, lost):
        g = self.game
        self.cursor = None
        self.app.play("keys", "lose" if lost or winner == g.computer
                      and self.race else "win")
        self.after = 1.0
        self.notes.clear()
        if lost:
            self.note({"time": "The time is up.",
                       "oil": "The oil has run out."}[lost]
                      + f" The exit was {name(g.maze.exit)}.")
        elif self.race:
            self.note(f"Player {winner + 1} is at the exit and wins!"
                      if self.two else "You are at the exit and win!"
                      if winner == 0 else "The computer is at the exit "
                      "first.")
        else:
            self.note(self.end_text())

    def end_text(self):
        g = self.game
        moves = g.me.moves
        if g.treasures or g.value:
            best = self.keep(g.value) if g.value and not g.hints else ""
            return f"You are out with treasures worth {g.value}, and oil " \
                   f"for {g.oil} steps.{best}"
        best = "" if g.hints else self.keep(moves + g.me.bumps)
        if g.doors:                      # the shortest way needs the keys
            short = ""
        else:
            shortest = len(g.maze.route(g.maze.start, g.maze.exit))
            short = f" The shortest way has {shortest}."
        return f"You are at the exit after {plural(moves, 'move')} and " \
               f"{plural(g.me.bumps, 'bump')}.{short}{best}"

    # ---- words -----------------------------------------------------------
    def where_text(self):
        g = self.game
        if self.cursor:
            return f"On the map: {name(self.cursor)}. You are at " \
                   f"{name(g.me.at)}."
        text = f"You are at {name(g.me.at)}."
        if g.told or g.state == STUDY:
            text += f" The exit is {name(g.maze.exit)}{self.far_text()}."
        if g.mine:
            text += " Keys: " + ", ".join(KEYS[n] for n in sorted(g.mine)) \
                + "."
        return text

    def far_text(self):
        """How far the exit is, as the bird flies."""
        g = self.game
        x, y = (b - a for a, b in zip(g.me.at, g.maze.exit))
        parts = [f"{abs(d)} {way}" for d, way in (
            (y, "south" if y > 0 else "north"),
            (x, "east" if x > 0 else "west")) if d]
        return ", " + " and ".join(parts) if parts else ""

    def seen_text(self):
        g = self.game
        return f"{len(g.me.seen)} of {len(g.maze.cells)} cells visited."

    def time_text(self):
        g = self.game
        text = f"{plural(g.me.moves, 'move')}, {plural(g.me.bumps, 'bump')}."
        if self.race:
            text += f" {TURN_STEPS - g.steps} steps left in this turn."
        if g.oil:
            text += f" Oil for {g.oil} steps. Treasures: {g.value}."
        return text + (f" {round(g.left)} seconds left." if g.limit else
                       f" {round(g.time)} seconds.")

    def ready_text(self): return f"{self.app.line}."

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == STUDY:
            return "Look around with the arrows. Enter hides the map."
        if g.who == g.computer:
            return "The computer walks."
        if self.cursor:
            return "The arrows look at your map. M closes it."
        return self.sides_text(g.me.at)

    def prompt(self): return self.what_to_do()

    def score_line(self):
        g = self.game
        who = f"Player {g.who + 1}   " if self.two else ""
        text = f"{who}{name(g.me.at)}   Moves {g.me.moves}   Bumps " \
               f"{g.me.bumps}"
        if g.oil:
            text += f"   Oil {g.oil}   Treasures {g.value}"
        return text + (f"   Time {round(g.left)}" if g.limit else "")

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.who, g.me.at, self.cursor,
                len(g.me.seen), int(g.left))

    def draw(self, panel, surface):
        panel.maze(surface, self.game, self.cursor, self.shown())

    def shown(self):
        """In a race against the computer the picture stays with the
        person. Two persons see the map of the one who moves."""
        return self.game.who if self.two else 0

    @classmethod
    def learn_items(cls):
        return [
            *((f"Open: {way}", "keys", "openings", ((way,),), 0)
              for way in ("north", "east", "south", "west")),
            ("Open: north and south", "keys", "openings",
             (("north", "south"),), 0),
            ("A step to a new cell", "arcade", "walk", (True,), 0),
            ("A step to a cell that you know", "arcade", "walk", (False,),
             0),
            ("A wall", "arcade", "bump", (), 0),
            ("A door without its key", "arcade", "locked", (), 0),
            ("A door opens", "arcade", "door", (), 0),
            ("A key", "arcade", "key", (), 0),
            ("A treasure", "arcade", "treasure", (), 0),
            ("Your turn", "arcade", "turn", (True,), 0),
            ("The other player's turn", "arcade", "turn", (False,), 0)]

    def try_out(self):
        g = self.game
        for way in ("east", "north", "south"):
            g.go(way)
