"""Keys, words and sounds of all games with panels, and the original."""
import pygame

from classic import BRIDGE, GREEN, MATCHING, READY, RED, SANDWICH, PairMatch
from game import PICK, SHOW
from players import ACT, OVER, Play
from shell import plural
from sounds import NAMES

TWO, SKILL, TELL = "People", "Skill level", "Sounds or words"
SOUND, WORD, BOTH = "sounds", "words", "sounds and words"
TELL_OPTION = {TELL: ((SOUND, WORD, BOTH), SOUND)}


def place_name(place) -> str:
    """The column is a letter and the row is a number: B 3."""
    return f"{'ABCDEFGH'[place[1]]} {place[0] + 1}"


class PlayPanels(Play):
    """Going over the panels and opening them."""
    KEYS = [("Arrow keys", "Go to another panel"),
            ("Home, End", "The start or the end of the row"),
            ("Enter or Space", "Open this panel, or go on"),
            ("W", "Where you are"), ("O", "The open panels"),
            ("B", "The whole board"), ("S", "Score"), ("T", "Whose turn")]
    SOUNDS = True                        # is a sound behind each panel?

    def questions(self):
        return {pygame.K_w: self.where_text, pygame.K_o: self.open_text,
                pygame.K_b: self.board_text, pygame.K_s: self.score_text,
                pygame.K_t: self.what_to_do}

    @property
    def at(self) -> tuple:
        return self.cursors[self.hand]

    @property
    def hand(self) -> int:
        """Whose cursor moves: that of the person whose turn it is."""
        g = self.game
        return g.actor if g.actor != g.computer else 1 - g.actor

    # ---- keys ------------------------------------------------------------
    def press(self, key):
        g = self.game
        if key in ACT:
            if g.state == SHOW:
                self.app.be_quiet()
                g.go_on()
            elif g.human_turn:
                self.app.be_quiet()
                g.pick(self.at)
            else:
                self.app.play("keys", "edge")
            return
        row, column = self.at
        steps = {pygame.K_LEFT: (0, -1), pygame.K_RIGHT: (0, 1),
                 pygame.K_UP: (-1, 0), pygame.K_DOWN: (1, 0)}
        if key in steps:
            new = row + steps[key][0], column + steps[key][1]
        elif key in (pygame.K_HOME, pygame.K_END):
            line = [p for p in g.places if p[0] == row]
            new = line[0] if key == pygame.K_HOME else line[-1]
        else:
            return
        if new not in g.hides:
            new = self.at
        self.app.play("keys", "edge" if new == self.at else "step",
                      side=new[1] - self.width / 2 + 0.5, reach=3)
        self.cursors[self.hand] = new
        self.say(self.where_text())

    @property
    def width(self) -> int:
        return max(p[1] for p in self.game.places) + 1

    # ---- what happened ---------------------------------------------------
    @property
    def hears(self) -> bool:
        """Do the panels play sounds? Or are there only words or pictures?"""
        return self.SOUNDS and self.app.chosen.get(TELL) != WORD

    @property
    def names_shown(self) -> bool:
        """Is each sound also a word, spoken and in the picture?"""
        return self.SOUNDS and self.app.chosen.get(TELL, SOUND) != SOUND

    def face(self, place) -> str:
        """What an open panel shows, in words. Empty: listen."""
        return NAMES[self.game.hides[place]] if self.names_shown else ""

    def panel_sound(self, place, what):
        if self.hears:
            self.app.play("arcade", "panel", what)
            self.after = 0.6
        else:
            self.app.play("arcade", "turn_over")
            self.after = 0.12

    def on_open(self, seat, place, what):
        self.panel_sound(place, what)
        face = self.face(place)
        if seat == self.game.computer:
            self.tell_now(self.place_and_face(place))
        elif face:
            self.note(f"{face[:1].upper()}{face[1:]}.", log=False)
        self.log.append(f"{self.who(seat)} opened "
                        f"{self.place_and_face(place)}")

    def place_and_face(self, place) -> str:
        face = self.face(place)
        return f"{place_name(place)}{', ' * bool(face)}{face}."

    def tell_now(self, text):
        """The computer's panels are told while it plays."""
        self.app.announce(self.after, text, needed=True)
        self.app.message = text

    def own_face(self) -> str:
        """The second panel, for words that come before it closes."""
        face = self.face(self.game.open[-1])
        return f"{face[:1].upper()}{face[1:]}. " if face else ""

    def on_same(self, place):
        self.app.play("keys", "refused")
        self.say("This panel is open already. Choose another one.")

    def on_taken(self, place):
        self.app.play("keys", "refused")
        self.say(f"{place_name(place)} is gone already.")

    def who(self, seat) -> str:
        g = self.game
        return "You" if g.computer is not None and seat != g.computer \
            or len(g.names) == 1 else g.names[seat]

    def tell_notes(self):
        g = self.game
        if self.notes and g.state == PICK and g.human_turn \
                and self.new_turn:
            self.new_turn = False
            self.note(self.turn_text(), log=False)
            self.notes = [text for text in self.notes if text]
        super().tell_notes()

    new_turn = False

    def on_closed(self):
        self.new_turn = True
        if self.game.actor == self.game.computer or \
                len(self.game.names) > 1:
            self.app.play("keys", "unmark")
        self.notes.append("")

    def turn_text(self) -> str:
        g = self.game
        who = self.who(g.actor)
        return "Your turn." if who == "You" else f"{who}'s turn."

    # ---- words -----------------------------------------------------------
    def state_of(self, place) -> str:
        g = self.game
        if place in g.open:
            return "open" + (f", {self.face(place)}" if self.face(place)
                             else "")
        if place in g.owner:
            return self.owned(place)
        return ""

    def owned(self, place) -> str:
        return self.game.names[self.game.owner[place]].lower()

    def where_text(self):
        state = self.state_of(self.at)
        return place_name(self.at) + (f", {state}" if state else "") + "."

    def open_text(self):
        g = self.game
        if g.open and self.hears:       # hear the last one again
            self.app.play("arcade", "panel", g.hides[g.open[-1]])
        return " ".join(map(self.place_and_face, g.open)) or \
            "No panel is open."

    def board_text(self):
        """Row by row, without what is still hidden."""
        g, words = self.game, []
        for row in sorted({p[0] for p in g.places}):
            found = [f"{'ABCDEFGH'[p[1]]} {self.state_of(p)}"
                     for p in g.places if p[0] == row and self.state_of(p)]
            words.append(f"Row {row + 1}: {', '.join(found) or 'all dark'}.")
        return " ".join(words)

    def score_text(self): return ""

    def ready_text(self): return f"{self.app.line}."

    def prompt(self):
        g = self.game
        if g.state == PICK and g.human_turn:
            return f"{self.turn_text()} {place_name(self.at)}"
        return self.what_to_do()

    def board_view(self):
        g = self.game
        return (*super().board_view(), tuple(self.cursors), tuple(g.open),
                tuple(sorted(g.owner.items())), g.actor,
                pygame.time.get_ticks() // 350 % 2)


class PlayPairMatch(PlayPanels):
    TOPIC, RECORD = "The original game", "original"
    HINT = ("Arrows: cursor   Enter: set   W: where   O: open panels   "
            "B: board   S: score   T: turn   F1: help")
    HELP = [
        "This plays like Bandai's Pair Match of 1984. 32 dark panels hide "
        "eight sounds, and each sound is there four times. The panels are in "
        "six rows, 1 to 6, and six columns, A to F. The four corners have no "
        "panel.",
        "Go to a panel with the arrow keys and press Enter for START/SET. "
        "You hear its sound. Then open another one. If both have the same "
        "sound, they stay lit in your colour, and you go on. If not, they "
        "go dark and the other player has the turn.",
        "You are red. Alone you play against the machine, which is green and "
        "goes first. With two people, press Enter to let red begin, or G "
        "for green.",
        "Pair Matching: most panels win. Pair Sandwich: panels of the other "
        "colour between two of yours, in any straight line, become yours.",
        "Pair Bridge: the first unbroken bridge of panels side by side, from "
        "left to right or from top to bottom, wins at once. Pair Square: the "
        "first square of two by two panels wins, but no other panel of your "
        "colour may be beside it. Without a winner, most panels win.",
        "On your turn, W tells where you are, O the open panel with its "
        "sound, B the lit panels, and S the score.",
        "Would you like words better? The option Sounds or words lets each "
        "panel say a word, such as bird, in place of its sound or after it. "
        "The word is in the picture too."]
    KEYS = [*PlayPanels.KEYS, ("G", "Green begins, with two people")]

    def setup(self, kind=MATCHING):
        self.game = PairMatch(kind, self.app.chosen[TWO] == "2", self.seed,
                              int(self.app.chosen[SKILL]) - 1,
                              2.2 if self.names_shown else 1.2)
        self.cursors = [(5, 2), (0, 3)]
        if self.game.computer is None:
            self.RECORD = ""
            self.note("Two players. Press Enter for red to begin, or G for "
                      "green.", log=False)

    def press(self, key):
        g = self.game
        if g.state == READY:
            if key in ACT or key == pygame.K_g:
                g.start(GREEN if key == pygame.K_g else RED)
        else:
            super().press(key)

    def on_begin(self, seat):
        self.app.play("arcade", "melody")
        self.after, self.new_turn = 0.6, True
        if seat == self.game.computer:
            self.game.wait = 2.0         # after the melody and the words
            self.log.append("The machine begins.")
        else:
            self.notes.append("")

    def on_match(self, seat, pair):
        self.after = 0.7
        mine = seat != self.game.computer
        text = (f"A pair for {self.who(seat).lower()}!"
                if self.game.computer is not None else
                f"A pair for {self.who(seat)}!")
        self.log.append(text)
        if mine or self.game.state == OVER:
            self.note(text, log=False)
        else:
            self.game.wait += 1.0
            self.app.announce(self.after, self.place_and_face(pair[1])
                              + " A pair for the machine.", needed=True)

    def on_miss(self, seat):
        self.log.append("No pair.")
        if self.game.computer is None or seat != self.game.computer:
            self.notes.clear()
            self.tell_now(f"{self.own_face()}No pair.")

    def on_sandwich(self, seat, taken):
        self.app.play("keys", "flip")
        self.note(f"{self.who(seat)} sandwiched {len(taken)}: "
                  f"{', '.join(map(place_name, taken))}.")

    def on_game_over(self, why, winner):
        g = self.game
        alone = g.computer is not None
        self.app.play("keys", "win" if winner == RED or
                      winner is not None and not alone else
                      "tie" if winner is None else "lose")
        self.after = 1.3
        score = f"Red {g.points(RED)}, green {g.points(GREEN)}."
        best = self.keep(g.points(RED)) if winner == RED and \
            why == "all" else ""
        self.note((f"A {why}! " if why != "all" else "") + (
            "Nobody wins." if winner is None else
            f"{'You' if alone and winner == RED else g.names[winner]} "
            f"{'win' if alone and winner == RED else 'wins'}.")
            + f" {score}{best}")

    def who(self, seat):
        name = super().who(seat)
        return "The machine" if seat == self.game.computer else name

    def score_text(self):
        g = self.game
        return (f"Red {g.points(RED)}, green {g.points(GREEN)}. "
                f"{plural(32 - len(g.owner), 'dark panel')}.")

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == READY:
            return "Enter: red begins. G: green begins."
        if g.state == SHOW:
            return "The panels go dark."
        if not g.human_turn:
            return "The machine plays."
        return (f"{self.turn_text()} Open "
                f"{'the second' if g.open else 'a'} panel with Enter.")

    def score_line(self):
        g = self.game
        return f"Red {g.points(RED)}   Green {g.points(GREEN)}"

    def draw(self, panel, surface):
        g = self.game
        panel.pyramid(surface, g, self.at if g.human_turn else None,
                      pygame.time.get_ticks() // 350 % 2 == 0,
                      g.kind, {p: self.face(p) for p in g.open}
                      if self.names_shown else {})

    @classmethod
    def learn_items(cls):
        return [*((f"Behind a panel: {name}", "arcade", "panel", (i,), 0)
                  for i, name in enumerate(NAMES)),
                ("The game begins", "arcade", "melody", (), 0),
                ("Panels change their colour", "keys", "flip", (), 0),
                ("The cursor moves", "keys", "step", (), 0),
                ("The edge", "keys", "edge", (), 0),
                ("This cannot be done", "keys", "refused", (), 0),
                ("You win", "keys", "win", (), 0),
                ("You lose", "keys", "lose", (), 0)]

    def try_out(self):
        self.game.start(GREEN)


KINDS = {"Pair Matching": MATCHING, "Pair Sandwich": SANDWICH,
         "Pair Bridge": BRIDGE, "Pair Square": "4"}
