"""Keys, words and sounds of Crazy Eights."""
import random

import pygame

from cardplay import BETWEEN, CardPlay
from cards import SUIT_NAMES, SUITS, names, new_deck, suits_text
from game import DRAWN, NAME, PLAY, Eights, Rules
from players import ACT, OVER, Play, Turns
from shell import plural

OPPONENTS, TARGET = "Opponents", "Points to win"
MANY = "Opponents in extended games"
DRAWING = "Drawing"
UNTIL = "until a card fits"
OPTIONS = {
    OPPONENTS: (("1", "2", "3"), "1"),
    MANY: (("1", "2", "3", "4", "5"), "3"),
    TARGET: (("50", "100", "200"), "100"),
    DRAWING: (("one card", UNTIL), "one card")}
PEOPLE = ("You", "Ada", "Bruno", "Clara", "David", "Emma")
SUIT_KEYS = {pygame.K_s: "S", pygame.K_h: "H", pygame.K_d: "D",
             pygame.K_c: "C"}


class PlayEights(CardPlay):
    TOPIC, RECORD = "Crazy Eights", "eights"
    HINT = ("Arrows: your cards   Enter: play   D: draw   P: pass   H: hand "
            "  T: table   L: what fits   S: score   F1: help")
    HELP = [
        "Be the first to play all your cards. Two players get seven cards "
        "each, more players five. One card is turned up.",
        "Play a card of the same suit or of the same rank as the top card. "
        "Go through your cards with the arrow keys and press Enter.",
        "An eight fits always. After it you name the suit that the next card "
        "must have: press S, H, D or C, or an arrow key, and then Enter.",
        "If no card fits, or if you do not want to play, press D to draw "
        "one card. If it fits, you can play it with Enter, or press P to "
        "keep it. If not, your turn is over.",
        "When the stock is empty, the cards under the top one are shuffled "
        "and used again. If nobody can play or draw, the hand is blocked, "
        "and the player with the lowest cards wins the difference.",
        "The winner gets points for what the others still hold: 50 for an "
        "eight, 10 for a picture or a ten, 1 for an ace, and the number of "
        "all others. 100 points win the game.",
        "H reads your cards, T the top card and how many cards the others "
        "have, L what fits, and S the score."]
    KEYS = [("Left and Right Arrow", "Go through your cards"),
            ("Up and Down Arrow", "Go to another suit"),
            ("Enter or Space", "Play this card, or go on"),
            ("D", "Draw a card"), ("P", "Keep the card you drew"),
            ("S, H, D or C, then Enter", "Name a suit after an eight"),
            ("H", "Your cards"), ("T", "The table"), ("L", "What fits"),
            ("S", "Score")]
    ACTIONS = False

    def setup(self, two=False, actions=False):
        chosen = self.app.chosen
        classic = self.app.game_type == "classic"
        count = int(chosen[OPPONENTS if classic else MANY]) + 1
        rules = Rules() if classic else Rules(
            int(chosen[TARGET]), chosen[DRAWING] == UNTIL, actions)
        self.game = Eights(
            ("Player 1", "Player 2") if two else PEOPLE[:count],
            (0, 1) if two else (0,), self.seed, self.level, self.pace, rules)
        self.picked = 0                  # the suit to name
        if not classic:
            self.RECORD = ""

    def questions(self):
        found = super().questions()
        if self.naming:                  # now these keys are suits
            for key in SUIT_KEYS:
                found.pop(key, None)
        return found

    @property
    def naming(self) -> bool:
        return self.game.state == NAME and self.game.human_turn

    def legal(self):
        g = self.game
        return g.playable(self.seat) if g.actor == self.seat else []

    def command(self, key):
        g = self.game
        if g.state == NAME:
            if key in SUIT_KEYS:
                self.pick(SUITS.index(SUIT_KEYS[key]))
            elif key in ACT:
                g.name(SUITS[self.picked])
        elif key == pygame.K_d:
            g.draw()
        elif key == pygame.K_p:
            g.skip()
        elif key in ACT:
            g.play(self.card)

    def walk(self, key):
        if self.naming and key in (pygame.K_LEFT, pygame.K_RIGHT,
                                   pygame.K_UP, pygame.K_DOWN):
            step = 1 if key in (pygame.K_RIGHT, pygame.K_DOWN) else -1
            self.pick((self.picked + step) % 4)
            return True
        return super().walk(key)

    def pick(self, number):
        self.picked = number
        self.app.play("keys", "mark")
        self.say(f"{SUIT_NAMES[SUITS[number]]}. Enter.")

    # ---- what happened ---------------------------------------------------
    def refuse(self, text):
        self.app.play("keys", "refused")
        self.say(text)

    def on_no_fit(self, one):
        g = self.game
        if g.state == DRAWN:
            self.refuse(f"You can only play the {g.fresh.name} now, with "
                        "Enter on it, or keep it with P.")
        else:
            self.refuse(f"The {one.name} does not fit. {self.top_text()}")

    def on_no_draw(self):
        self.refuse("You have drawn already. Play the card or press P.")

    def on_no_pass(self):
        self.refuse("Play a card, or press D to draw.")

    def on_dealt(self, number, dealer, top):
        self.app.play("arcade", "shuffle")
        self.after, self.at = 0.45, 0
        self.note(f"Hand {number}. {self.verb(dealer, 'deal', 'deals')}. "
                  f"The top card is the {top.name}.")
        if len(self.game.humans) == 1:
            self.note(self.hand_text(), log=False)

    def on_played(self, seat, one, left):
        mine = seat in self.game.humans
        self.app.play("arcade", "eight" if one.rank == 8 else "place",
                      side=0 if mine else 0.5)
        self.at = max(0, min(self.at, len(self.hand()) - 1))
        self.note(f"{self.verb(seat, 'play', 'plays')} the {one.name}.")
        if left == 1:
            self.app.play("arcade", "one_left")
            self.note(f"{self.verb(seat, 'have', 'has')} one card left!")

    def on_named(self, seat, suit):
        self.app.play("arcade", "suit", suit)
        self.after = 0.45
        self.note(f"{self.verb(seat, 'name', 'names')} "
                  f"{SUIT_NAMES[suit]}.")

    def on_drew(self, seat, one, fits):
        self.app.play("arcade", "draw_card",
                      side=0 if seat in self.game.humans else 0.5)
        if seat not in self.game.humans:
            self.note(f"{self.who(seat)} draws.")
            return
        self.at = self.hand().index(one) if seat == self.seat else 0
        alone = len(self.game.humans) == 1
        self.note(f"You draw the {one.name}." + (
            " It fits." if fits else " It does not fit."), log=alone)

    def on_kept(self, seat):
        self.note(f"{self.verb(seat, 'keep', 'keeps')} the card.")

    def on_passed(self, seat):
        self.app.play("arcade", "beep")
        self.note(f"No card is left to draw. "
                  f"{self.verb(seat, 'pass', 'passes')}.")

    def on_reshuffled(self):
        self.app.play("arcade", "shuffle")
        self.note("The stock is shuffled again.")

    def on_turned(self):
        self.app.play("arcade", "turned")
        self.note("The direction changes.")

    def on_skipped(self, seat):
        self.app.play("arcade", "skipped")
        self.note(f"{self.verb(seat, 'are', 'is')} skipped.")

    def on_must_draw(self, seat, got):
        self.app.play("arcade", "must_draw")
        mine = seat in self.game.humans and len(self.game.humans) == 1
        self.note(f"{self.verb(seat, 'draw', 'draws')} "
                  f"{plural(len(got), 'card')} and "
                  f"{'miss' if mine else 'misses'} a turn."
                  + (f" You got {names(got)}." if mine else ""))

    def on_round_over(self, seat, won, held, blocked):
        g = self.game
        self.after = 0.8
        self.app.play("arcade", "tie" if seat is None else
                      "win" if seat in g.humans else "lose")
        if blocked:
            self.note("Nobody can play or draw. The hand is blocked.")
        for s, cards in enumerate(g.hands):
            if s != seat or blocked:
                self.note(f"{self.verb(s, 'hold', 'holds')} {held[s]} "
                          "points.")
        self.note("Nobody wins the hand." if seat is None else
                  f"{self.verb(seat, 'win', 'wins')} {won}. "
                  f"{self.score_text()}")
        if seat is None or g.scores[seat] < g.rules.target:
            self.note("Press Enter for the next hand.", log=False)

    def on_game_over(self, seat):
        g = self.game
        best = self.keep(g.scores[0]) if seat == 0 else ""
        self.note(f"{self.verb(seat, 'win', 'wins')} the game with "
                  f"{g.scores[seat]} points.{best}")

    def tell_notes(self):
        g = self.game
        if self.notes and g.human_turn and not self.covered:
            self.note(self.what_to_do(), log=False)
        super().tell_notes()

    # ---- words -----------------------------------------------------------
    def hand_text(self):
        if self.covered:
            return self.cover_text()
        return f"{plural(len(self.hand()), 'card')}. " \
               f"{suits_text(self.hand())}"

    def top_text(self):
        g = self.game
        if g.top.rank == 8:
            return f"The suit is {SUIT_NAMES[g.suit]}, after an eight."
        return f"The top card is the {g.top.name}."

    def table_text(self):
        g = self.game
        others = ", ".join(f"{g.names[s]} {plural(len(h), 'card')}"
                           for s, h in enumerate(g.hands) if s != self.seat)
        way = ""
        if g.rules.actions and len(g.names) > 2:
            way = " The turn goes " + ("up." if g.way > 0 else "down.")
        return (f"{self.top_text()} {others}. {plural(len(g.deck), 'card')} "
                f"in the stock.{way}")

    def score_text(self):
        return " ".join(f"{self.verb(s, 'have', 'has')} {score}."
                        for s, score in enumerate(self.game.scores))

    def legal_text(self):
        g = self.game
        if self.covered:
            return self.cover_text()
        if not g.human_turn:
            return "It is not your turn."
        if g.state == NAME:
            return "Name a suit: S, H, D or C, then Enter."
        fits = self.legal()
        return (f"What fits: {names(fits)}." if fits else
                "No card fits. Press D to draw.")

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == BETWEEN:
            return "Press Enter for the next hand."
        if not g.human_turn:
            return "The others play."
        if g.state == NAME:
            return "Name a suit: S, H, D or C, then Enter."
        if g.state == DRAWN:
            return "Press Enter to play it, or P to keep it."
        return ("Your turn." if self.legal() else
                "Your turn. No card fits: press D to draw.")

    def ready_text(self): return f"{self.app.line}."

    def prompt(self):
        if self.covered:
            return "The cards are hidden. Press Enter"
        if self.naming:
            return f"Suit: {SUIT_NAMES[SUITS[self.picked]]}. Enter names it"
        if self.game.state == PLAY and self.game.human_turn:
            return self.top_text()
        return self.what_to_do()

    def score_line(self):
        return "   ".join(f"{n} {s}" for n, s in zip(
            self.game.names, self.game.scores))

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (*super().board_view(), tuple(map(tuple, g.hands)), g.suit,
                len(g.deck), len(g.pile), self.picked, tuple(g.scores))

    def draw(self, panel, surface):
        g = self.game
        end = g.state in (BETWEEN, OVER)
        panel.others(surface, [
            (g.names[s], h if end else len(h), g.actor == s)
            for s, h in enumerate(g.hands) if s != self.seat])
        panel.middle(surface, g.top, g.suit, len(g.deck), g.way
                     if g.rules.actions else 0,
                     SUITS[self.picked] if self.naming else "")
        mine = [None] * len(self.hand()) if self.covered else self.hand()
        panel.row(surface, (70, 530, 1060, 140), mine, self.at,
                  wide=94, high=140)

    @classmethod
    def learn_items(cls):
        found = [
            *super().learn_items(),
            ("An eight is played", "arcade", "eight", (), 0),
            ("Spades are named", "arcade", "suit", ("S",), 0),
            ("Hearts are named", "arcade", "suit", ("H",), 0),
            ("Diamonds are named", "arcade", "suit", ("D",), 0),
            ("Clubs are named", "arcade", "suit", ("C",), 0),
            ("Somebody has one card left", "arcade", "one_left", (), 0)]
        if cls.ACTIONS:
            found += [
                ("A jack: somebody is skipped", "arcade", "skipped", (), 0),
                ("A queen: the direction changes", "arcade", "turned", (),
                 0),
                ("A two: somebody draws two", "arcade", "must_draw", (), 0)]
        return found

    def try_out(self):
        g = self.game
        if g.human_turn:
            g.play(g.playable(0)[0]) if g.playable(0) else g.draw()
        if g.human_turn and g.state == NAME:
            g.name("H")


class PlayActions(PlayEights):
    TOPIC, RECORD, ACTIONS = "Busy Eights", "", True
    HELP = ["This is Crazy Eights with three more kinds of busy cards. All "
            "other rules stay the same.",
            "After a two the next player draws two cards and misses a turn. "
            "After a jack the next player is skipped. After a queen the "
            "turns go the other way around. With two players, a queen skips "
            "the other one."]

    def setup(self):
        super().setup(actions=True)


class FitQuiz(Turns):
    """Practice: does this card fit on that one?"""
    ROUNDS = 12

    def __init__(self, seed):
        super().__init__()
        self.dice, self.round, self.right = random.Random(seed), 0, 0
        self.new()

    def new(self):
        self.round += 1
        fits = self.dice.random() < 0.5
        while True:
            self.top, self.one = new_deck(self.dice)[:2]
            self.suit = (self.dice.choice(SUITS) if self.top.rank == 8
                         else self.top.suit)
            if self.fits() == fits:
                return

    def fits(self):
        return (self.one.rank == 8 or self.one.suit == self.suit
                or self.one.rank == self.top.rank)

    def answer(self, yes):
        good, old = yes == self.fits(), (self.top, self.one, self.suit)
        self.right += good
        if self.round == self.ROUNDS:
            self.state = OVER
        else:
            self.new()
        self.tell("answer", good, *old)


class PlayFits(Play):
    TOPIC = "Which cards fit"
    HINT = "Y: it fits   N: it does not   C: the cards again   Esc: menu"
    HELP = ["You hear the top card and one of your cards. Press Y if yours "
            "fits and N if it does not. Remember that an eight fits always, "
            "and that after an eight only the named suit counts."]
    KEYS = [("Y", "It fits"), ("N", "It does not fit"),
            ("C", "The cards again")]

    def setup(self):
        self.game = FitQuiz(self.seed)

    def questions(self):
        return {pygame.K_c: self.what_to_do}

    def press(self, key):
        if key in (pygame.K_y, pygame.K_n):
            self.game.answer(key == pygame.K_y)

    def on_answer(self, good, top, one, suit):
        g = self.game
        self.app.play("arcade", "point" if good else "bad")
        why = ("an eight fits always" if one.rank == 8 else
               "the suit is the same" if one.suit == suit else
               "the rank is the same" if one.rank == top.rank else
               "neither the suit nor the rank is the same")
        self.note(f"{'Right' if good else 'No'}, {why}.")
        self.note(f"{g.right} of {g.ROUNDS} were right." if g.state == OVER
                  else self.what_to_do(), log=False)

    def what_to_do(self):
        g = self.game
        top = (f"An eight, and the suit is {SUIT_NAMES[g.suit]}."
               if g.top.rank == 8 else f"The {g.top.name}.")
        return f"{top} You have the {g.one.name}. Does it fit?"

    def ready_text(self): return f"Which cards fit. {self.what_to_do()}"

    def score_line(self):
        g = self.game
        return f"Card {g.round} of {g.ROUNDS}. Right: {g.right}"

    def board_view(self):
        return self.game.round, self.game.state

    def draw(self, panel, surface):
        g = self.game
        panel.middle(surface, g.top, g.suit, 0, 0, "")
        panel.card(surface, (545, 510, 110, 158), g.one, True)

    @classmethod
    def learn_items(cls):
        return [("Right", "arcade", "point", (), 0),
                ("Wrong", "arcade", "bad", (), 0),
                *PlayEights.learn_items()[:3]]
