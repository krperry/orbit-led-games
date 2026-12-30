"""Keys, words and picture of the original game. See classic.py."""
import pygame

from cards import names, rank_name, ranks_name
from classic import (ASK, ASKED, FISHED, MACHINE, READY, YOU, GoDraw, shown)
from players import OVER, Play
from shell import plural


def hand_words(hand) -> str:
    """A hand by rank: 2 kings, 1 seven."""
    found = {}
    for one in shown(hand):
        found[one.rank] = found.get(one.rank, 0) + 1
    return ", ".join(rank_name(r) if n == 1 else f"{n} {ranks_name(r)}"
                     for r, n in found.items()) or "no cards"


class PlayGoDraw(Play):
    TOPIC, RECORD = "The original game", "original"
    HINT = ("N: deal   Space: select   D: draw   X: discard   C: comp   "
            "K: score   H: hand   T: table   F1: help")
    HELP = [
        "This plays the game Go Draw of Mattel's Computer Gin of 1979. "
        "Collect sets of all four cards of one rank. You play against the "
        "machine.",
        "Press N for DEAL. You both get ten cards. Space or Right Arrow is "
        "SELECT: it goes to your next card, which flashes.",
        "Press D for DRAW to ask the machine for all cards of that rank. If "
        "it has some, you get them all. If not, it says GO DRAW, and you "
        "draw a card. Then press X for DISCARD to end your turn. There is "
        "one ask in each turn.",
        "The machine asks with an asterisk and a question mark. If you have "
        "that rank, press X for DISCARD to give the cards. If you have "
        "none, press D for DRAW, and the machine draws.",
        "Four cards of a rank are laid down by themselves. The game ends "
        "when somebody has no cards, or when the deck is empty. Most sets "
        "win.",
        "After a game, C is COMP and shows the machine's cards, K is SCORE "
        "and shows the sets, and N deals again. The handheld made no "
        "sounds, so all the sounds are help for blind players."]
    KEYS = [("N", "DEAL/GIN: deal"),
            ("Space or Right Arrow", "SELECT: the next card"),
            ("D", "DRAW: ask, or say go draw"),
            ("X", "DISCARD: give the cards, or end your turn"),
            ("C", "COMP: the machine's cards, after a game"),
            ("K", "SCORE: the sets, after a game"),
            ("Left Arrow", "Back to the card before (added)"),
            ("H", "Your cards"), ("T", "The table"), ("S", "The sets")]

    def setup(self):
        self.game = GoDraw(self.seed, self.pace)

    def questions(self):
        return {pygame.K_h: self.hand_text, pygame.K_t: self.table_text,
                pygame.K_s: self.sets_text}

    def game_key(self, key):
        """After a game the buttons still work, so it does not leave."""
        g = self.game
        if g.state == OVER and key in (pygame.K_n, pygame.K_c, pygame.K_k):
            self.press(key)
            self.show_events()
        else:
            super().game_key(key)

    def press(self, key):
        g = self.game
        self.app.play("keys", "step")
        if key == pygame.K_n:
            g.deal()
        elif key in (pygame.K_SPACE, pygame.K_RIGHT):
            g.select()
        elif key == pygame.K_LEFT:
            g.select(-1)
        elif key == pygame.K_d:
            g.draw()
        elif key == pygame.K_x:
            g.discard()
        elif key in (pygame.K_c, pygame.K_k):
            g.look("comp" if key == pygame.K_c else "score")

    # ---- what happened ---------------------------------------------------
    def sound(self, name, *how):
        self.app.play("keys", name, *how)

    def refuse(self, text):
        self.sound("refused")
        self.say(text)

    def on_dead(self):
        self.refuse(f"That button does nothing now. {self.what_to_do()}")

    def on_you_have_it(self, rank):
        self.refuse(f"You have {ranks_name(rank)}. Press X to give them.")

    def on_you_have_none(self, rank):
        self.refuse(f"You have no {ranks_name(rank)}. Press D, so the "
                    "machine draws.")

    def on_dealt(self):
        self.sound("shuffle")
        self.after = 0.4
        self.note(f"Dealt. {self.hand_text()}", log=False)

    def on_selected(self, one):
        self.say(one.name)

    def on_got(self, got):
        self.sound("point")
        self.note(f"You get the {names(got)}.")

    def on_go_draw(self, rank):
        self.sound("go_fish")
        self.after = 0.45
        self.note(f"Go draw. The machine has no {ranks_name(rank)}.")

    def on_drew(self, who, one):
        self.sound("draw_card")
        self.note(f"You draw the {one.name}." if one else
                  "The machine draws a card.")

    def on_set(self, who, rank):
        self.sound("book", who == YOU)
        self.after = 0.6
        self.note(f"{'You have' if who == YOU else 'The machine has'} all "
                  f"four {ranks_name(rank)}!")

    def on_turn_ends(self):
        self.sound("mark")

    def on_asks(self, rank):
        self.sound("asks")
        self.after = 0.35
        count = len(self.game.has(YOU, rank))
        self.note(f"The machine asks for {ranks_name(rank)}. " + (
            f"You have {count}: press X to give." if count else
            "You have none: press D."))

    def on_machine_draws(self, rank): ...

    def on_given(self, got):
        self.sound("trick", False)
        self.note(f"You give the {names(got)}. Thanks!")

    def on_your_turn(self):
        self.note(f"Your turn, at the {self.game.at.name}.", log=False)

    def on_shown(self, what):
        self.say(self.sets_text() if what == "score" else
                 "The machine had " + hand_words(self.game.hands[MACHINE])
                 + ".")

    def on_game_over(self, empty):
        g = self.game
        mine, its = map(len, g.sets)
        self.sound("win" if mine > its else "lose" if mine < its else "tie")
        self.after = 0.9
        best = self.keep(mine) if mine > its else ""
        self.note(("The deck is empty. " if empty else "") + (
            "You win" if mine > its else "The machine wins"
            if its > mine else "Nobody wins") + f", {mine} to {its}.{best} "
            "Press N to deal again, or Enter for the menu.")

    # ---- words -----------------------------------------------------------
    def hand_text(self):
        g = self.game
        if g.state == READY:
            return "No cards yet. Press N to deal."
        return (f"{plural(len(g.hands[YOU]), 'card')}: "
                f"{hand_words(g.hands[YOU])}.")

    def sets_text(self):
        def words(sets):
            return f"{plural(len(sets), 'set')}" + (
                ": " + ", ".join(map(ranks_name, sets)) if sets else "")
        g = self.game
        return f"You have {words(g.sets[YOU])}. " \
               f"The machine has {words(g.sets[MACHINE])}."

    def table_text(self):
        g = self.game
        return (f"The machine has {plural(len(g.hands[MACHINE]), 'card')}. "
                f"{plural(len(g.deck), 'card')} in the deck. "
                f"{self.what_to_do()}")

    def what_to_do(self):
        g = self.game
        if g.state == READY:
            return "Press N to deal."
        if g.state == ASK:
            return (f"The {g.at.name} flashes. Space goes on, D asks for "
                    f"{ranks_name(g.at.rank)}.")
        if g.state == FISHED:
            return "Press X to end your turn."
        if g.state == ASKED:
            return (f"The machine wants {ranks_name(g.asking)}. X gives "
                    "them, and D says go draw.")
        if g.state == OVER:
            return "Press N to deal again, or Enter for the menu."
        return "The machine thinks."

    go_on_text = what_to_do
    prompt = what_to_do

    def tell_notes(self):
        if self.notes and self.game.state == FISHED:
            self.note("Press X.", log=False)
        super().tell_notes()

    def ready_text(self): return "Go Draw. Press N to deal."

    def score_line(self):
        g = self.game
        return f"You {len(g.sets[0])}   Machine {len(g.sets[1])}"

    # ---- picture ---------------------------------------------------------
    def busy(self): return self.game.moving

    def board_view(self):
        g = self.game
        flash = self.blink() if g.state in (ASK, ASKED, FISHED) else True
        return (g.state, g.at, g.message, g.shows, flash, g.asking,
                tuple(map(tuple, g.hands)), self.app.message, len(g.deck))

    def blink(self):
        return pygame.time.get_ticks() // 350 % 2 == 0

    def draw(self, panel, surface):
        g = self.game
        cells, flash = {}, set()
        if g.state == OVER and g.shows == "score":
            for who, suit in ((YOU, "S"), (MACHINE, "D")):
                for i in range(len(g.sets[who])):
                    cells[suit, i] = True
        elif g.state != READY:
            who = MACHINE if g.shows == "comp" else YOU
            cells = {(c.suit, c.rank % 14): True for c in g.hands[who]}
            cells = {(s, r - 1 if r else 0): True for s, r in cells}
        if g.state in (ASK, FISHED):
            flash = {(g.at.suit, max(0, g.at.rank % 14 - 1))}
        elif g.state == ASKED:           # it shows a card of that rank
            flash = {("S", max(0, g.asking % 14 - 1))}
        if self.blink():
            cells.update({one: True for one in flash})
        else:
            cells = {c: True for c in cells if c not in flash}
        machine = g.state == ASKED or g.state not in (
            READY, ASK, FISHED, OVER) or g.message == "NO GIN"
        panel.gin(surface, cells, "" if g.message == "?" else g.message,
                  machine, g.message == "?")

    @classmethod
    def learn_items(cls):
        return [("A button", "keys", "step", (), 0),
                ("This cannot be done", "keys", "refused", (), 0),
                ("You get cards", "keys", "point", (), 0),
                ("Go draw", "keys", "go_fish", (), 0),
                ("The machine asks you", "keys", "asks", (), 0),
                ("You give cards", "keys", "trick", (False,), 0),
                ("You have a set", "keys", "book", (True,), 0),
                ("The machine has a set", "keys", "book", (False,), 0),
                ("You win", "keys", "win", (), 0),
                ("You lose", "keys", "lose", (), 0)]

    def try_out(self):
        g = self.game
        g.deal()
        if g.state == ASK:
            g.draw()
        if g.state == FISHED:
            g.discard()
