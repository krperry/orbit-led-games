"""Keys, words and sounds of Hearts."""
import pygame

from cardplay import BETWEEN
from cards import names, suits_text
from game import PASS, SEATS, Hearts, Rules, cards_to_pass
from players import OVER
from shell import plural
from tricks import TrickPlay, seats_of

TARGET, MOVES = "Points that end the game", "Passing cards"
OPTIONS = {TARGET: (("50", "100"), "100"),
           MOVES: (("three cards", "none"), "three cards")}


class PlayHearts(TrickPlay):
    TOPIC, RECORD, MARKS, LESS = "Hearts", "hearts", True, True
    HINT = ("Arrows: your cards   Space: mark   Enter: pass, play   H: hand "
            "  T: trick   P: points   S: score   F1: help")
    HELP = [
        "Four players with 13 cards each. Take as few points as you can. "
        "Each heart is 1 point and the queen of spades is 13. The lowest "
        "score wins when somebody has 100.",
        "First you pass three cards: to the left, in the next hand to the "
        "right, then across, and in the fourth hand none. Mark the three "
        "with Space and press Enter.",
        "The player with the 2 of clubs leads it. Follow the suit that was "
        "led if you can. The highest card of that suit takes the trick and "
        "leads next. There are no trumps.",
        "In the first trick you may not play points, unless you have nothing "
        "else. Hearts may not be led until a heart was played, which is "
        "called breaking hearts, unless you have only hearts.",
        "If one player takes all 26 points, that is shooting the moon. Then "
        "this player gets none and the others get 26 each.",
        "Left and Right Arrow go through your cards, Up and Down Arrow go to "
        "another suit, and Enter plays the card. H reads your cards, T the "
        "trick, Y the last trick, P the points in this hand, S the score, "
        "and L the cards you can play.",
        "In omnibus hearts the jack of diamonds takes 10 points off."]
    KEYS = [("Space", "Mark a card to pass"),
            ("Enter", "Pass the marked cards, play this card, or go on"),
            *TrickPlay.TRICK_KEYS[:2], ("P", "Points taken in this hand"),
            *TrickPlay.TRICK_KEYS[3:],
            ("A", "Advice, in practice only")]

    def setup(self, jack=False, two=False, advice=False):
        chosen = self.app.chosen
        rules = Rules() if self.app.game_type == "classic" else Rules(
            int(chosen[TARGET]), jack, chosen[MOVES] != "none")
        self.game = Hearts(
            rules, (0, 2) if two else (0,), self.seed, self.level, self.pace)
        self.advice = advice
        if two or advice or rules != Rules():
            self.RECORD = ""

    def questions(self):
        found = {**super().questions(), pygame.K_p: self.points_text}
        if self.advice:
            found[pygame.K_a] = self.advice_text
        return found

    def command(self, key):
        g = self.game
        if g.state != PASS:
            super().command(key)
        elif key == pygame.K_SPACE:
            self.mark(3)
        elif key == pygame.K_RETURN:
            three = set(self.marked)
            if g.give(three):
                self.marked = set()

    # ---- what happened ---------------------------------------------------
    def on_three_cards(self):
        self.app.play("keys", "refused")
        self.say(f"Mark three cards with Space. {len(self.marked)} are "
                 "marked.")

    def on_dealt(self, number, way):
        self.app.play("arcade", "shuffle")
        self.after, self.at, self.marked = 0.45, 0, set()
        self.replayed = -1
        self.note(f"Hand {number}. " + (
            "Nobody passes cards." if way == "hold" else
            "Pass three cards " + ("across" if way == "across" else
                                   f"to the {way}") + "."))
        if len(self.game.humans) == 1:
            self.note(self.hand_text(), log=False)

    def on_passed(self, got):
        self.app.play("arcade", "passed")
        self.after, self.at = 0.4, 0
        g = self.game
        if len(g.humans) == 1:
            giver = SEATS[next(s for s in range(4)
                               if g.target_of(s) == self.seat)]
            self.note(f"{giver} gives you {names(got[self.seat])}.")

    def on_broken(self):
        self.app.play("arcade", "broken")
        self.note("Hearts are broken.")

    def on_points(self, seat, got, queen):
        self.app.play("arcade", "queen" if queen else "points",
                      *(() if queen else (abs(got),)),
                      side=self.side_of(seat))
        self.after = 0.6
        self.note(f"{self.verb(seat, 'get', 'gets')} {plural(got, 'point')}"
                  f"{', with the queen of spades' * queen}.")

    def mine(self, seat):
        return True                      # a trick is no gift here

    def on_round_over(self, points, moon):
        g = self.game
        self.after = 0.7
        if moon is not None:
            self.app.play("arcade", "moon")
            self.note(f"{self.verb(moon, 'shoot', 'shoots')} the moon! All "
                      "others get 26.")
        self.note("This hand: " + self.list_text(points)
                  + " " + self.score_text())
        if max(g.scores) < g.rules.target:
            self.note("Press Enter for the next hand.", log=False)

    def on_tie(self):
        self.note("The lowest score is shared, so one more hand is played. "
                  "Press Enter.")

    def on_game_over(self, seat):
        g = self.game
        self.app.play("arcade", "win" if seat in g.humans else "lose")
        best = self.keep(g.scores[0]) if seat == 0 else ""
        self.note(f"{self.verb(seat, 'win', 'wins')} the game with "
                  f"{g.scores[seat]}.{best}")

    def tell_notes(self):
        g = self.game
        if self.notes and g.human_turn and not self.covered:
            self.note(self.what_to_do(), log=False)
        super().tell_notes()

    # ---- words -----------------------------------------------------------
    def list_text(self, numbers):
        return ", ".join(f"{self.who(s).lower() if s == 0 else self.who(s)} "
                         f"{n}" for s, n in enumerate(numbers)) + "."

    def score_text(self):
        return f"Score: {self.list_text(self.game.scores)}"

    def points_text(self):
        g = self.game
        return (f"Points in this hand: {self.list_text(g.points)} Hearts "
                f"are {'broken' if g.broken else 'not broken'}.")

    def why_not(self, one):
        g = self.game
        if g.trick or not g.history:
            return ("The 2 of clubs must be led." if not g.trick else
                    "No points in the first trick.")
        return "Hearts are not broken yet."

    def advice_text(self):
        """What the simple rules would do, from the own cards only."""
        g = self.game
        if not g.human_turn:
            return "It is not your turn."
        if g.state == PASS:
            return f"I would pass {names(cards_to_pass(self.hand()))}."
        one = g.view(self.seat).policy(g.legal_cards())
        return f"I would play the {one.name}."

    def legal_text(self):
        if self.game.state == PASS and self.game.human_turn:
            return self.cover_text() if self.covered else self.what_to_do()
        return self.cover_text() if self.covered else super().legal_text()

    def hand_text(self):
        if self.covered:
            return self.cover_text()
        return f"{plural(len(self.hand()), 'card')}. " \
               f"{suits_text(self.hand())}"

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == BETWEEN:
            return ("Press Enter for the next hand. Left and Right Arrow go "
                    "through the tricks.")
        if not g.human_turn:
            return "The others play."
        if g.state == PASS:
            to = SEATS[g.target_of(self.seat)]
            return f"Mark three cards for {to} with Space, then press Enter."
        if not g.trick and not g.history:
            return "You have the 2 of clubs. Lead it."
        return self.turn_text()

    def ready_text(self): return f"{self.app.line}."

    def prompt(self):
        return ("The cards are hidden. Press Enter" if self.covered
                else self.what_to_do().split(". Left")[0])

    def score_line(self):
        return "   ".join(f"{name} {score}" for name, score in zip(
            SEATS, self.game.scores))

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (*super().board_view(), tuple(g.points), g.broken,
                tuple(g.scores))

    def draw(self, panel, surface):
        g = self.game
        mine = [None] * len(self.hand()) if self.covered else self.hand()
        notes = ["THIS HAND"] + [f"{SEATS[s]}: {g.points[s]}"
                                 for s in range(4)]
        panel.table(surface, seats_of(self),
                    [(self.place_of(s), c) for s, c in g.trick], mine,
                    min(self.at, len(mine) - 1), self.marked, notes)
        panel.pip(surface, "H", (1090, 160), 20, panel.suit_color("H")
                  if g.broken else (70, 40, 46))
        panel.text(surface, "BROKEN" if g.broken else "NOT BROKEN",
                   (1090, 200), 16)

    @classmethod
    def learn_items(cls):
        found = [item for item in super().learn_items()
                 if item[2] != "trick"]
        return found + [
            ("Somebody takes a trick", "arcade", "trick", (True,), 0),
            ("Three cards are passed", "arcade", "passed", (), 0),
            ("Somebody gets one point", "arcade", "points", (1,), 0),
            ("Somebody gets three points", "arcade", "points", (3,), 0),
            ("The queen of spades is taken", "arcade", "queen", (), 0),
            ("Hearts are broken", "arcade", "broken", (), 0),
            ("Somebody shoots the moon", "arcade", "moon", (), 0)]

    def try_out(self):
        g = self.game
        if g.state == PASS and g.human_turn:
            g.give(g.hands[g.actor][:3])
        elif g.human_turn:
            g.play(g.legal_cards()[0])

