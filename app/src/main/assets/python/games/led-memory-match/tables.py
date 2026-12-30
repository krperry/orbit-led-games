"""The games with pictures, cards and sounds, for one or two people."""
import datetime
import random

from cards import Card
from game import PICK, SHOW, Pairs, deal, grid
from handheld import PlayPanels, place_name
from picture import SHAPES, Word
from players import OVER
from shell import plural
from sounds import NAMES

SIZE, BEHIND, WHO, OPEN = ("Size of the board", "Behind the panels",
                           "Who plays", "Wrong panels stay open")
SIZES = {"4 by 4": (4, 4), "4 by 6": (4, 6), "6 by 6": (6, 6)}
ALONE, COMPUTER, PEOPLE = "alone", "against the computer", "two people"
OPTIONS = {SIZE: (tuple(SIZES), "4 by 4"),
           BEHIND: (("shapes", "cards", "sounds"), "shapes"),
           WHO: ((ALONE, COMPUTER, PEOPLE), ALONE),
           OPEN: (("until Enter", "3 seconds", "1 second"), "until Enter")}
CLOSE = {"until Enter": None, "3 seconds": 3.0, "1 second": 1.0}


class PlayMemory(PlayPanels):
    TOPIC, RECORD, LESS = "Memory", "moves", True
    HINT = ("Arrows: go   Enter: open, go on   W: where   O: open panels   "
            "B: board   S: score   F1: help")
    HELP = [
        "Each panel hides something, and everything is there twice. Open two "
        "panels. If they are the same, they are gone and you go on. If not, "
        "they stay open until you press Enter, and then close again.",
        "Go to a panel with the arrow keys and press Enter. You hear its "
        "place: a letter for the column and a number for the row. What is "
        "behind it is told only when it is open.",
        "Behind the panels can be shapes, cards or sounds. Two cards of the "
        "same rank and colour are a pair. In the bigger boards "
        "a sound can be there four times. The option Sounds or words turns "
        "the sounds into words, such as bird.",
        "Alone you try to need few moves. With two players, a pair brings a "
        "point and another turn. Most pairs win.",
        "Time challenge: find all pairs in two minutes. The time starts "
        "with your first panel. Together: you and the computer take turns "
        "and help each other. Too many misses end the game.",
        "The daily puzzle is the same all day for everybody, with 24 panels "
        "and shapes."]

    def setup(self, daily=False, seconds=0, together=False, practice=False):
        chosen = self.app.chosen
        rows, columns = SIZES["4 by 6" if daily else chosen[SIZE]]
        self.kind = "shapes" if daily else chosen[BEHIND]
        if practice:
            rows, columns = 2, 4
        self.SOUNDS = self.kind == "sounds"
        who = ALONE if daily or seconds or together or practice \
            else chosen[WHO]
        if daily:
            self.seed = datetime.date.today().toordinal()
        dice = random.Random(self.seed)
        places = grid(rows, columns)
        count = len(places)
        self.faces = {}
        if self.kind == "sounds":
            kinds = list(range(len(NAMES)))
            dice.shuffle(kinds)
        elif self.kind == "shapes":
            kinds = dice.sample(sorted(SHAPES), count // 2)
        else:
            kinds = dice.sample([(rank, suits) for rank in range(2, 15)
                                 for suits in ("SC", "HD")], count // 2)
        hides = deal(dice, count, kinds)
        if self.kind == "cards":         # the two cards differ in suit
            used = {}
            for place, (rank, suits) in zip(places, hides):
                number = used.get((rank, suits), 0)
                used[rank, suits] = number + 1
                self.faces[place] = Card(rank, suits[number])
        names = {ALONE: ("You",), COMPUTER: ("You", "Ada"),
                 PEOPLE: ("Player 1", "Player 2")}[who]
        computer = 1 if who == COMPUTER or together else None
        if together:
            names = "You", "Ada"
        self.game = Pairs(
            places, hides, names, computer, self.seed, self.level,
            self.pace * 1.6, 1.5 if seconds else CLOSE[chosen[OPEN]],
            count if together else 0, seconds, together)
        self.cursors = [(0, 0), (0, 0)]
        self.together, self.practice = together, practice
        self.RECORD = "" if who != ALONE or together or practice else (
            "time" if seconds else "daily" if daily else
            f"moves{count}")
        self.LESS = not seconds
        if practice:
            self.note(self.all_text(), log=False)
        if daily:
            today = datetime.date.today()
            self.note(f"The puzzle for {today:%B} {today.day}.")
        self.game.begin(0)

    # ---- faces -----------------------------------------------------------
    def face(self, place):
        if self.kind == "cards":
            return self.faces[place].name
        if self.kind == "shapes":
            return self.game.hides[place]
        return super().face(place)

    def panel_sound(self, place, what):
        if self.SOUNDS:
            super().panel_sound(place, what)
        else:
            self.app.play("arcade", "turn_over")
            self.after = 0.12

    def all_text(self):
        return "The panels, once: " + " ".join(
            f"{place_name(p)} {self.face(p) or NAMES[what]}."
            for p, what in self.game.hides.items())

    # ---- what happened ---------------------------------------------------
    def on_begin(self, seat):
        self.app.play("arcade", "melody")
        self.after = 0.6
        size = plural(len(self.game.places), "panel")
        self.note(f"{size}. " + (self.turn_text() if len(self.game.names) > 1
                                 else "Open one."), log=False)

    def on_match(self, seat, pair):
        self.app.play("keys", "match", seat != self.game.computer)
        self.after = 0.5
        text = "A pair" + (f" for {self.who(seat).replace('You', 'you')}"
                           if len(self.game.names) > 1 else "") + "!"
        self.log.append(text)
        if seat == self.game.computer and self.game.state != OVER:
            self.game.wait += 1.0
            self.app.announce(self.after, f"{self.place_and_face(pair[1])} "
                              f"{text}", needed=True)
        else:
            self.note(text, log=False)

    def on_miss(self, seat):
        self.log.append("No pair.")
        if not self.hears:               # those sounds should be heard
            self.app.play("keys", "miss")
        if seat == self.game.computer:
            return
        if self.game.close is None:
            self.note("No pair. Enter goes on.", log=False)
        else:
            self.notes.clear()
            self.tell_now(f"{self.own_face()}No pair.")

    def busy(self):
        return super().busy() or (self.game.timed
                                  and self.game.state != OVER)

    def tell_notes(self):
        """The time goes on, but words come at once."""
        g = self.game
        if g.timed and g.moving:
            wait, g.wait = g.wait, 0.0
            super().tell_notes()
            g.wait = wait
        else:
            super().tell_notes()

    def on_time_left(self, seconds):
        self.app.play("keys", "tick")
        if seconds >= 10:
            self.note(f"{seconds} seconds.", log=False)

    def on_game_over(self, why, winner):
        g = self.game
        alone = len(g.names) == 1
        good = why == "all" and (alone or self.together or winner == 0
                                 or g.computer is None)
        self.app.play("arcade", "win" if good else "tie"
                      if why == "all" and winner is None else "lose")
        self.after = 1.1
        if why == "misses":
            text = (f"{g.misses} misses: the game is over. "
                    f"{plural(len(g.owner) // 2, 'pair')} found.")
        elif why == "time":
            text = f"Time is over. {plural(len(g.owner) // 2, 'pair')} found."
        elif self.together:
            text = f"You found all pairs together with {g.misses} misses."
        elif alone:
            value = round(g.left) if g.timed else g.turns
            text = f"All pairs found in {plural(g.turns, 'move')}." + (
                f" {value} seconds were left." if g.timed else "")
            text += self.keep(value)
        else:
            text = ("Nobody wins." if winner is None else
                    f"{self.who(winner)} "
                    f"{'win' if self.who(winner) == 'You' else 'wins'}.") \
                + f" {self.score_text()}"
        self.note(text)

    # ---- words -----------------------------------------------------------
    def owned(self, place):
        return "gone"

    def score_text(self):
        g = self.game
        left = plural((len(g.places) - len(g.owner)) // 2, "pair")
        if len(g.names) == 1 or self.together:
            text = f"{plural(g.turns, 'move')}, {g.misses} without a pair. " \
                   f"{left} left."
            if g.limit:
                text += f" {g.limit - g.misses} more misses end the game."
            if g.timed:
                text += f" {round(g.left)} seconds left."
            return text
        return " ".join(f"{self.who(s)}: {g.points(s) // 2}."
                        for s in (0, 1)) + f" {left} left."

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == SHOW:
            return ("No pair. Enter goes on." if g.close is None
                    and g.actor != g.computer else "The panels close.")
        if not g.human_turn:
            return "Ada plays."
        return f"{self.turn_text()} Open " \
               f"{'the second' if g.open else 'a'} panel with Enter."

    def score_line(self):
        g = self.game
        if len(g.names) > 1 and not self.together:
            return "   ".join(f"{n} {g.points(s) // 2}"
                              for s, n in enumerate(g.names))
        return f"Moves {g.turns}   Pairs {len(g.owner) // 2} of " \
               f"{len(g.places) // 2}" + (
                   f"   Time {round(g.left)}" if g.timed else "")

    def board_view(self):
        return (*super().board_view(), round(self.game.left))

    def draw(self, panel, surface):
        g = self.game
        faces = {}
        for place in (*g.open, *g.owner):
            what = g.hides[place]
            faces[place] = (self.faces[place] if self.kind == "cards" else
                            what if self.kind == "shapes" else
                            Word(NAMES[what]) if self.names_shown else
                            what + 1)
        panel.board(surface, g, faces, self.at
                    if g.state in (PICK, SHOW) else None)

    @classmethod
    def learn_items(cls):
        return [("A panel opens", "arcade", "turn_over", (), 0),
                *((f"Behind a panel: {name}", "arcade", "panel", (i,), 0)
                  for i, name in enumerate(NAMES)),
                ("A pair for you", "keys", "match", (True,), 0),
                ("A pair for somebody else", "keys", "match", (False,), 0),
                ("No pair", "keys", "miss", (), 0),
                ("The game begins", "arcade", "melody", (), 0),
                ("Time is short", "keys", "tick", (), 0),
                ("The cursor moves", "keys", "step", (), 0),
                ("The edge", "keys", "edge", (), 0),
                ("This cannot be done", "keys", "refused", (), 0),
                ("You win", "arcade", "win", (), 0),
                ("You lose", "arcade", "lose", (), 0)]

    def try_out(self):
        for place in self.game.places[:2]:
            self.game.pick(place)


