"""Keys, words and sounds of cribbage at a table, and its drills."""
import random

import pygame

from cardplay import BETWEEN, SHOW, CardPlay
from cards import Card, in_order, names, new_deck
from counting import count_hand, count_play, count_words, pips, total
from game import DISCARD, PLAY, Cribbage
from players import ACT, OVER, Play, Turns
from shell import plural

LENGTH, COUNTING = "Points to win", "Counting aloud"
OPTIONS = {LENGTH: (("121", "61"), "121"),
           COUNTING: (("each point", "totals only"), "each point")}
RULES = [
    "The first player with 121 points wins at once, even in the middle of "
    "the play. The lower card deals first, and then you take turns.",
    "Both get six cards and lay two away, face down. These four are the "
    "crib. It belongs to the dealer. Then a starter card is turned up. If "
    "it is a jack, the dealer gets 2 for his heels.",
    "In the play you lay down cards in turn and count aloud. Pictures are "
    "10, an ace is 1. The count may not go over 31. If you have no card that "
    "fits, say go. The last card before the count starts again brings 1, or "
    "2 if it makes exactly 31.",
    "Also in the play, a count of 15 brings 2. A second card of the same "
    "rank brings 2, a third 6, a fourth 12. The last cards on the table "
    "that make a run of three or more, in any order, bring one for each.",
    "Then the hands are counted, each with the starter: first the other "
    "player's, then the dealer's, then the crib. Each way to make 15 brings "
    "2, a pair 2, three alike 6, four alike 12, and a run one for each card. "
    "Four cards of one suit in the hand bring 4, or 5 with the starter. In "
    "the crib only all five count. The jack of the starter's suit is his "
    "nobs, for 1.",
    "If the loser is more than 30 points behind, it is a skunk."]


class PlayCribbage(CardPlay):
    TOPIC, RECORD, MARKS = "Cribbage at a table", "table", True
    HINT = ("Arrows: your cards   Space: mark   Enter: play, lay away   G: "
            "go   C: count   T: table   S: score   F1: help")
    HELP = [*RULES[:2],
            "To lay cards away, go to each of the two with the arrow keys, "
            "mark it with Space, and press Enter.", *RULES[2:]]
    KEYS = [("Left and Right Arrow", "Go through your cards"),
            ("Space", "Mark a card for the crib, or play it"),
            ("Enter", "Lay the marked cards away, play this card, go on"),
            ("G", "Say go"), ("C", "The count, and the cards that made it"),
            ("H", "Your cards"), ("T", "The starter and whose crib it is"),
            ("S", "Score"), ("L", "What you can do now")]

    def setup(self, two=False, target=0):
        self.game = Cribbage(
            ("Player 1", "Player 2") if two else ("You", "Ada"),
            (0, 1) if two else (0,), self.seed, self.level, self.pace,
            target or int(self.app.chosen[LENGTH]))
        if two or self.game.target != 121:
            self.RECORD = ""

    def hand(self):
        g = self.game
        hand = g.kept[self.seat] if g.state == SHOW else g.hands[self.seat]
        return in_order(hand, ace_low=True)

    def hand_text(self):
        if self.covered:
            return self.cover_text()
        return f"{plural(len(self.hand()), 'card')}: {names(self.hand())}."

    def questions(self):
        return {**super().questions(), pygame.K_c: self.count_text}

    # ---- keys ------------------------------------------------------------
    def command(self, key):
        g = self.game
        if g.state == DISCARD:
            if key == pygame.K_SPACE:
                self.mark(2)
            elif key == pygame.K_RETURN:
                if len(self.marked) == 2:
                    two, self.marked = self.marked, set()
                    g.lay_away(two)
                else:
                    self.on_two_cards()
        elif key in ACT and g.playable(g.actor):
            g.play(self.card)
        elif key in (*ACT, pygame.K_g):
            g.go()

    # ---- what happened ---------------------------------------------------
    def refuse(self, text):
        self.app.play("keys", "refused")
        self.say(text)

    def on_two_cards(self):
        self.refuse("Mark two cards for the crib with Space, then press "
                    "Enter.")

    def on_too_high(self, one):
        self.refuse(f"That would go over 31. The count is "
                    f"{self.game.count}.")

    def on_must_play(self):
        self.refuse("You have a card that fits, so you must play.")

    def on_cut(self, a, b, dealer):
        self.app.play("arcade", "draw_card")
        self.note(f"{self.verb(0, 'cut', 'cuts')} the {a.name}, "
                  f"{self.who(1)} the {b.name}.")

    def on_dealt(self, number, dealer):
        self.app.play("arcade", "shuffle")
        self.after, self.at, self.marked = 0.45, 0, set()
        self.note(f"{self.verb(dealer, 'deal', 'deals')}. The crib is "
                  f"{self.whose(dealer)}.")
        if len(self.game.humans) == 1:
            self.note(self.hand_text(), log=False)

    def whose(self, seat):
        who = self.who(seat)
        return "yours" if who == "You" else f"{who}'s"

    def on_laid_away(self, seat):
        self.app.play("arcade", "away")
        self.at = 0
        self.note(f"{self.verb(seat, 'lay', 'lays')} two cards away.",
                  needed=False)

    def on_starter(self, one):
        self.app.play("arcade", "starter")
        self.after = 0.5
        self.note(f"The starter is the {one.name}.")

    def on_played(self, seat, one, count):
        self.app.play("arcade", "place", side=0 if seat == self.seat
                      else 0.6)
        self.note(f"{self.who(seat)}, {one.name}, {count}.")
        self.at = max(0, min(self.at, len(self.hand()) - 1))

    def on_points(self, seat, found):
        if self.game.state in (SHOW, OVER) and self.showing:
            return                       # told with the hand
        worth = total(found)
        self.app.play("arcade", "peg", worth, side=0 if seat == self.seat
                      else 0.6)
        self.after = 0.2 + 0.08 * min(12, worth)
        self.note(f"{self.who(seat)}, {worth} for "
                  f"{' and '.join(each.words for each in found)}.")

    showing = False

    def on_go(self, seat):
        self.app.play("arcade", "go")
        self.note(f"{self.verb(seat, 'say', 'says')} go.")

    def on_new_count(self):
        self.note("The count starts again.", needed=False)

    def on_show(self):
        self.showing = True
        self.note("Now the hands are counted.", needed=False)

    def on_shown(self, what, seat, cards, found):
        worth = total(found)
        self.app.play("arcade", "peg", worth, side=0 if seat == self.seat
                      else 0.6) if worth else self.app.play("arcade", "go")
        whose = self.whose(seat).replace("yours", "your").capitalize()
        words = f"{whose} {what}: {names(in_order(cards, True))}. "
        if self.app.chosen.get(COUNTING) != "totals only" and found:
            words += count_words(found).capitalize() + "."
        else:
            words += f"{worth}."
        self.log.append(words)
        self.app.message = words
        self.notes.append(words)
        if self.game.shows:              # time to hear one after the other
            text, self.notes = " ".join(self.notes), []
            self.app.announce(0.2 + 0.08 * min(12, worth), text, needed=True)
            self.game.wait = 2.5 + 0.07 * len(text) if (
                self.game.pace > 0.1) else self.game.wait
        else:
            self.after = 0.2 + 0.08 * min(12, worth)

    def press(self, key):
        if self.game.state == SHOW and key in ACT and self.game.wait > 0:
            self.game.wait = 0.02
            return
        super().press(key)

    def on_round_over(self):
        self.showing = False
        self.note(f"{self.score_text()} Press Enter for the next deal.",
                  log=False)

    def on_game_over(self, seat, skunk):
        g = self.game
        self.showing = False
        self.app.play("arcade", "win" if seat in g.humans else "lose")
        self.after = 0.9
        ahead = g.scores[seat] - g.scores[1 - seat]
        best = self.keep(ahead) if seat == 0 else ""
        self.note(f"{self.verb(seat, 'win', 'wins')} {g.scores[seat]} to "
                  f"{g.scores[1 - seat]}{', a skunk' * skunk}.{best}")

    def tell_notes(self):
        g = self.game
        if self.notes and g.human_turn and not self.covered:
            self.note(self.what_to_do(), log=False)
        super().tell_notes()

    # ---- words -----------------------------------------------------------
    def count_text(self):
        g = self.game
        if not g.played:
            return "The count is 0."
        return (f"The count is {g.count}. "
                + ", ".join(c.name for _, c in g.played) + ".")

    def score_text(self):
        g = self.game
        return " ".join(f"{self.verb(s, 'have', 'has')} {g.scores[s]}."
                        for s in (0, 1))

    def table_text(self):
        g = self.game
        return ((f"The starter is the {g.starter.name}. " if g.starter else
                 "") + f"The crib is {self.whose(g.dealer)}. "
                f"{self.count_text()}")

    def legal(self):
        g = self.game
        return in_order(g.playable(self.seat), True) if g.state == PLAY \
            else self.hand()

    def legal_text(self):
        g = self.game
        if self.covered:
            return self.cover_text()
        if not g.human_turn:
            return self.what_to_do()
        if g.state == DISCARD:
            return "Mark two cards with Space, then press Enter."
        if not self.legal():
            return "No card fits. Press G for go."
        return f"You can play: {names(self.legal())}."

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == BETWEEN:
            return "Press Enter for the next deal."
        if not g.human_turn:
            return ("The hands are counted. Enter goes on."
                    if g.state == SHOW else "The other player plays.")
        if g.state == DISCARD:
            return f"Lay two cards away. The crib is {self.whose(g.dealer)}."
        if not g.playable(g.actor):
            return f"The count is {g.count}. No card fits: press G for go."
        return ("You lead." if not g.played else
                f"The count is {g.count}. Your turn.")

    def ready_text(self): return f"{self.app.line}."
    def prompt(self): return self.what_to_do()

    def score_line(self):
        g = self.game
        return (f"{g.names[0]} {g.scores[0]}   {g.names[1]} {g.scores[1]}"
                f"   Count {g.count}")

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (*super().board_view(), tuple(g.scores), len(g.crib),
                tuple(g.played), tuple(map(tuple, g.hands)), g.starter,
                len(g.shows))

    def draw(self, panel, surface):
        g = self.game
        other = 1 - self.seat
        open_ = g.state in (SHOW, BETWEEN) and len(g.shows) < (
            3 if other != g.dealer else 2)
        theirs = in_order(g.kept[other], True) if open_ else [
            None] * len(g.hands[other])
        crib = g.crib if g.state == BETWEEN else [None] * len(g.crib)
        panel.board(surface, g.names, g.scores, g.before, g.target)
        panel.table(surface, theirs, crib, g.names[g.dealer], g.starter,
                    g.played, g.count, self.seat,
                    [None] * len(self.hand()) if self.covered
                    else self.hand(), self.at, self.marked)

    @classmethod
    def learn_items(cls):
        return [item for item in super().learn_items()
                if item[2] not in ("draw_card", "tie")] + [
            ("The cards for the crib are laid away", "arcade", "away", (),
             0),
            ("The starter is turned up", "arcade", "starter", (), 0),
            ("2 points: the peg goes up two holes", "arcade", "peg", (2,),
             0),
            ("8 points", "arcade", "peg", (8,), 0),
            ("Somebody says go", "arcade", "go", (), 0)]

    def try_out(self):
        g = self.game
        if g.human_turn and g.state == DISCARD:
            g.lay_away(g.hands[g.actor][:2])


# ---- drills --------------------------------------------------------------
class Quiz(Turns):
    ROUNDS = 8

    def __init__(self, seed) -> None:
        super().__init__()
        self.dice, self.round, self.right = random.Random(seed), 0, 0
        self.typed = ""
        self.new()

    def new(self) -> None:
        self.round += 1
        self.typed = ""
        deck = new_deck(self.dice)
        self.hand, self.starter = deck[:4], deck[4]
        self.crib = self.dice.random() < 0.25
        self.found = count_hand(self.hand, self.starter, self.crib)
        if not self.found and self.dice.random() < 0.7:
            self.round -= 1
            self.new()

    def enter(self) -> None:
        if self.typed and self.state != OVER:
            self.answer(int(self.typed) == total(self.found), self.found)

    def answer(self, good, details) -> None:
        self.right += good
        if self.round == self.ROUNDS:
            self.state = OVER
        else:
            self.new()
        self.tell("answer", good, details)


class PlayQuiz(Play):
    TOPIC = "Count the hand"
    HINT = "0 to 9: points   Enter: answer   C: cards again   Esc: menu"
    HELP = ["You hear a hand of four cards and the starter. Type how many "
            "points it is worth and press Enter. Then you hear each part of "
            "the count. If it is a crib, a flush needs all five cards."]
    KEYS = [("0 to 9", "Type the points"), ("Enter", "Answer"),
            ("Delete", "Clear"), ("C", "The cards again")]
    DIGITS = {getattr(pygame, f"K_{pad}{n}"): str(n) for n in range(10)
              for pad in ("", "KP")}
    DIGITS.pop(pygame.K_KP0)             # screen readers use it

    def setup(self):
        self.game = Quiz(self.seed)

    def questions(self):
        return {pygame.K_c: self.what_to_do}

    def press(self, key):
        g = self.game
        if key in self.DIGITS:
            g.typed = (g.typed + self.DIGITS[key])[-2:]
            self.app.play("arcade", "key_tone")
            self.say(g.typed)
        elif key == pygame.K_DELETE:
            g.typed = ""
            self.say("Clear.")
        elif key in ACT:
            g.enter()

    def on_answer(self, good, found):
        self.app.play("arcade", "point" if good else "bad")
        self.note(f"{'Right' if good else 'No'}, {total(found)}: "
                  f"{count_words(found)}.")
        self.finish()

    def finish(self):
        g = self.game
        self.note(f"{g.right} of {g.ROUNDS} were right." if g.state == OVER
                  else self.what_to_do(), log=False)

    def what_to_do(self):
        g = self.game
        return (f"{'A crib' if g.crib else 'A hand'}: "
                f"{names(in_order(g.hand, True))}. The starter is the "
                f"{g.starter.name}. How many points?")

    def ready_text(self): return f"{self.app.line}. {self.what_to_do()}"

    def score_line(self):
        g = self.game
        return f"Hand {g.round} of {g.ROUNDS}. Right: {g.right}. {g.typed}"

    def board_view(self):
        g = self.game
        return g.round, g.typed, g.state

    def draw(self, panel, surface):
        g = self.game
        panel.text(surface, "STARTER", (900, 300), 22)
        panel.card(surface, (850, 330, 100, 146), g.starter)
        panel.row(surface, (160, 330, 600, 146), in_order(g.hand, True),
                  wide=100, high=146)

    @classmethod
    def learn_items(cls):
        return [("Right", "arcade", "point", (), 0),
                ("Wrong", "arcade", "bad", (), 0),
                ("A key", "arcade", "key_tone", (), 0),
                ("The end of the cards", "keys", "edge", (), 0)]


class PegQuiz(Quiz):
    """A count is on the table. Which card brings the most points?"""

    def new(self) -> None:
        self.round += 1
        while True:
            deck = new_deck(self.dice)
            many = self.dice.randint(1, 5)
            self.table, self.hand = deck[:many], in_order(
                deck[many:many + 4], True)
            count = sum(map(pips, self.table))
            fits = [c for c in self.hand if pips(c) + count <= 31]
            self.worth = {c: total(count_play([*self.table, c]))
                          for c in fits}
            if len(fits) > 1 and max(self.worth.values()) and len(set(
                    self.worth.values())) > 1:
                return

    def choose(self, one: Card) -> None:
        best = max(self.worth.values())
        self.answer(self.worth.get(one) == best, (one, dict(self.worth),
                                                  list(self.table)))


class PlayPegs(PlayQuiz):
    TOPIC = "Find the best card"
    HINT = "Arrows: your cards   Enter: play it   C: table   H: hand"
    HELP = ["Some cards are on the table, and you hear the count. Go through "
            "your four cards with the arrow keys and press Enter on the one "
            "that brings the most points now. If two bring the same, both "
            "are right."]
    KEYS = [("Left and Right Arrow", "Go through your cards"),
            ("Enter", "Play this card"), ("C", "The table"),
            ("H", "Your cards")]

    def setup(self):
        self.game, self.at = PegQuiz(self.seed), 0

    def questions(self):
        return {pygame.K_c: self.table_text, pygame.K_h: self.hand_text}

    def press(self, key):
        g = self.game
        if key in (pygame.K_LEFT, pygame.K_RIGHT):
            new = max(0, min(3, self.at + (1 if key == pygame.K_RIGHT
                                           else -1)))
            self.app.play("keys", "edge" if new == self.at else "step")
            self.at = new
            self.say(g.hand[new].name)
        elif key in ACT:
            g.choose(g.hand[self.at])

    def on_answer(self, good, details):
        one, worth, table = details
        self.at = 0
        self.app.play("arcade", "point" if good else "bad")
        best = max(worth.values())
        right = [c for c in worth if worth[c] == best]
        why = " and ".join(p.words for p in count_play([*table, right[0]]))
        self.note(f"{'Right' if good else 'No'}. The {right[0].name} brings "
                  f"{best} for {why}.")
        self.finish()

    def table_text(self):
        g = self.game
        return (f"On the table: {names(g.table)}. The count is "
                f"{sum(map(pips, g.table))}.")

    def hand_text(self):
        return f"Your cards: {names(self.game.hand)}."

    def what_to_do(self):
        return f"{self.table_text()} {self.hand_text()}"

    def board_view(self):
        return (*super().board_view(), self.at)

    def draw(self, panel, surface):
        g = self.game
        panel.row(surface, (200, 200, 800, 146), g.table, wide=100, high=146)
        panel.text(surface, f"COUNT {sum(map(pips, g.table))}", (600, 390),
                   30)
        panel.row(surface, (200, 460, 800, 146), g.hand, self.at, wide=100,
                  high=146)

    @classmethod
    def learn_items(cls):
        return [*super().learn_items(),
                ("A step through your cards", "keys", "step", (), 0)]
