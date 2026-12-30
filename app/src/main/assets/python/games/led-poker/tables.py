"""Keys, words and sounds of poker with betting, and the drills."""
import random

import pygame

from cardplay import BETWEEN, CardPlay
from cards import in_order, names
from game import (BETTING, DRAW, DRAWING, HOLDEM, STREETS, STUD, Drill,
                  Poker)
from hands import KINDS, name, value
from players import OVER, Play, Turns
from shell import plural

OPPONENTS = "Opponents"
PEOPLE = ("You", "Ada", "Bruno", "Clara")
TOPICS = {DRAW: "Five-card draw", STUD: "Seven-card stud",
          HOLDEM: "Texas hold'em"}
BETTING_HELP = (
    "Bets have fixed sizes: 2 tokens, and 4 in the later rounds. After a bet "
    "there can be three raises. Everyone starts with 100 tokens. If you "
    "cannot pay a call in full, you call with what you have and play for "
    "that part of the pot.")
ACTIONS = {pygame.K_f: ("fold",), pygame.K_c: ("call", "check"),
           pygame.K_b: ("bet", "raise")}
DONE_WORDS = {"fold": "folds", "check": "checks", "call": "calls",
              "bet": "bets", "raise": "raises to"}


class PlayPoker(CardPlay):
    RECORD, KIND = "", DRAW
    HINT = ("C: check or call   B: bet or raise   F: fold   H: hand   "
            "V: worth   T: table   S: tokens   L: choices   F1: help")
    KEYS = [("C", "Check or call"), ("B", "Bet or raise"), ("F", "Fold"),
            ("Left and Right Arrow", "Go through your cards"),
            ("H", "Your cards"), ("V", "What your hand is worth now"),
            ("T", "The table: open cards, and who is still in"),
            ("S", "Tokens and the pot"), ("L", "What you can do now"),
            ("Enter", "The next hand")]

    def setup(self, kind=None):
        count = int(self.app.chosen[OPPONENTS])
        self.game = Poker(self.KIND, PEOPLE[:count + 1], self.seed,
                          self.level, self.pace)

    def hand(self):
        return in_order(self.game.hands[0])

    def questions(self):
        return {**super().questions(), pygame.K_v: self.worth_text}

    def command(self, key):
        g = self.game
        if key in ACTIONS:
            options = g.options(0) if g.state == BETTING else []
            action = next((a for a in ACTIONS[key] if a in options), None)
            if action:
                g.act(action)
            else:
                self.on_refused(ACTIONS[key][0])

    # ---- what happened ---------------------------------------------------
    def tell_action(self, seat, words):
        self.note(f"{self.who(seat)} {words}")

    def on_new_hand(self, number, small, big):
        self.marked, self.at = set(), 0
        self.app.play("arcade", "shuffle")
        self.after = 0.45
        self.note(f"Hand {number}.")
        if small is not None:
            for seat, words in ((small, "small blind, 1"),
                                (big, "big blind, 2")):
                self.note(f"{self.who(seat)}: {words}.")
        elif self.KIND == DRAW:
            self.note("Everyone puts in 1.", short="")
        self.said_hand = False

    def on_refused(self, action):
        self.app.play("keys", "refused")
        self.say(f"You cannot {action} now. {self.legal_text()}")

    def on_acted(self, seat, action, amount):
        self.app.play("arcade", {"fold": "folded", "check": "checked",
                                 "call": "matched", "bet": "bet",
                                 "raise": "raised"}[action])
        words = action if self.who(seat) == "You" else DONE_WORDS[action]
        if self.who(seat) == "You" and action == "raise":
            words = "raise to"
        self.tell_action(seat, words + (
            f" {amount}" if action in ("bet", "raise") else "") + ".")

    def on_all_in(self, seat):
        self.tell_action(seat, self.verb(seat, "are", "is").split()[-1]
                         + " all in.")

    def on_showdown(self, seats):
        self.app.play("arcade", "showdown")
        self.after = 0.7
        g = self.game
        for seat in seats:
            self.note(f"{self.verb(seat, 'have', 'has')} "
                      f"{names(g.hands[seat])}: "
                      f"{name(value(g.cards(seat)))}.")

    def on_pot(self, amount, winners, best, back):
        who = " and ".join(self.who(s) for s in winners)
        many = len(winners) > 1 or who == "You"
        if back:
            self.note(f"{who} {'get' if many else 'gets'} {amount} back.")
        elif len(winners) > 1:
            self.note(f"{who} share {amount}.")
        else:
            self.note(f"{who} {'win' if many else 'wins'} {amount}" + (
                f" with {name(best)}" if best else "") + ".")
        if 0 in winners and not back:
            self.app.play("arcade", "win" if len(winners) == 1 else "tie")
            self.after = 0.9

    def on_hand_over(self):
        g = self.game
        self.note(f"You have {plural(g.stacks[0], 'token')}.")
        best = self.keep(g.stacks[0])
        if g.state == OVER:
            won = bool(g.stacks[0])
            self.app.play("arcade", "win" if won else "lose")
            self.note(("You have won all the tokens!" + best) if won else
                      "You have no tokens left. The game is over.")
        else:
            self.note("Press Enter for the next hand.", log=False)

    def tell_notes(self):
        """When it is our turn, say what we need to know for it."""
        g = self.game
        if self.notes and g.human_turn:
            if not self.said_hand:
                self.said_hand = True
                self.note(self.hand_text(), log=False)
            self.note(self.what_to_do(), log=False)
        super().tell_notes()

    said_hand = False

    # ---- words -----------------------------------------------------------
    def hand_text(self):
        return f"You have {names(self.hand())}."

    def worth_text(self):
        cards = self.game.cards(0)
        return f"You have {name(value(cards))}." if cards else "No cards."

    def legal_text(self):
        g = self.game
        if g.state == BETWEEN:
            return "Press Enter for the next hand."
        if not g.human_turn:
            return ("You have folded." if 0 in g.folded else
                    "It is not your turn.")
        if g.state == DRAWING:
            return self.what_to_do()
        owed, found = g.owed(0), []
        for action in g.options(0):
            found.append({"fold": "F folds", "check": "C checks",
                          "call": f"C calls {owed}",
                          "bet": f"B bets {g.size}",
                          "raise": f"B raises to {g.raise_to()}"}[action])
        return ", ".join(found) + "."

    what_to_do = legal_text

    def score_text(self):
        g = self.game
        return (f"The pot has {g.pot}. " + " ".join(
            f"{self.verb(s, 'have', 'has')} {g.stacks[s]}."
            for s in range(len(g.names)) if s not in g.out or g.stacks[s]))

    def seat_text(self, seat):
        g = self.game
        if seat in g.out:
            return ""
        found = ["folded"] * (seat in g.folded)
        if g.up[seat]:
            found.append(f"shows {names(g.up[seat])}")
        if seat in g.drew:
            found.append(f"changed {plural(g.drew[seat], 'card')}")
        if g.street_paid[seat]:
            found.append(f"has bet {g.street_paid[seat]}")
        return f"{g.names[seat]}: {', '.join(found) or 'still in'}."

    def table_text(self):
        g = self.game
        board = f"On the table: {names(g.board)}. " if g.board else ""
        return (f"{STREETS[g.kind][g.street].capitalize()}. {board}"
                + " ".join(self.seat_text(s) for s in range(len(g.names)))
                + f" {self.verb(g.button, 'have', 'has')} the button.")

    def ready_text(self): return f"{self.TOPIC}."

    def score_line(self):
        return f"Pot {self.game.pot}   You have {self.game.stacks[0]}"

    def prompt(self):
        g = self.game
        return ("Enter: menu" if g.state == OVER else
                self.legal_text() if g.human_turn or g.state == BETWEEN
                else "")

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (*super().board_view(), g.pot, tuple(g.stacks),
                tuple(map(tuple, g.hands)), tuple(map(tuple, g.up)))

    def draw(self, panel, surface):
        g = self.game
        others = [(g.names[s], g.hands[s] if s in g.shown else
                   [None] * len(g.hands[s]), g.up[s], g.stacks[s],
                   s in g.folded, g.actor == s, g.street_paid[s])
                  for s in range(1, len(g.names)) if s not in g.out]
        panel.poker(surface, others, g.board, self.hand(), g.up[0], self.at,
                    self.marked, g.pot,
                    [o for o in (g.options(0) if g.human_turn and g.state ==
                                 BETTING else [])],
                    [n for n in KINDS if g.cards(0) and
                     KINDS[value(g.cards(0))[0]] == n], 0 in g.folded)

    @classmethod
    def learn_items(cls):
        return [
            ("The cards are dealt", "arcade", "shuffle", (), 0),
            ("A new card", "arcade", "draw_card", (), 0),
            ("Check", "arcade", "checked", (), 0),
            ("Call", "arcade", "matched", (), 0),
            ("Bet", "arcade", "bet", (), 0),
            ("Raise", "arcade", "raised", (), 0),
            ("Fold", "arcade", "folded", (), 0),
            ("The cards are shown", "arcade", "showdown", (), 0),
            ("You win a pot", "arcade", "win", (), 0),
            ("You share a pot", "arcade", "tie", (), 0),
            ("You are out of the game", "arcade", "lose", (), 0),
            ("A step through your cards", "keys", "step", (), 0),
            ("The end of your cards", "keys", "edge", (), 0),
            ("A card is marked", "keys", "mark", (), 0),
            ("It is free again", "keys", "unmark", (), 0),
            ("This cannot be done", "keys", "refused", (), 0)]

    def try_out(self):
        g = self.game
        for _ in range(60):
            if g.moving:
                return
            if g.state == BETWEEN:
                g.go_on()
            elif g.state == DRAWING:
                g.draw(set())
            elif g.human_turn:
                g.act("check" if "check" in g.options(0) else "call")


class PlayDraw(PlayPoker):
    KIND, TOPIC, RECORD = DRAW, TOPICS[DRAW], "draw"
    HELP = [
        "Everyone puts in 1 token and gets five cards. There is a round of "
        "betting, starting left of the button. Then each player may change "
        "any number of cards once. After a second round of betting the best "
        "hand wins.",
        "Space marks a card that you want to change, and D changes them. To "
        "keep all five, mark none and press D.", BETTING_HELP,
        "From high to low: straight flush, four of a kind, full house, "
        "flush, straight, three of a kind, two pairs, pair, high card. If "
        "two are the same, the higher cards win. Suits never count, so a pot "
        "can be shared."]
    KEYS = [*PlayPoker.KEYS, ("Space", "Mark a card to change it"),
            ("D", "Change the marked cards")]

    def command(self, key):
        g = self.game
        if g.state != DRAWING:
            super().command(key)
        elif key == pygame.K_SPACE:
            self.mark()
        elif key in (pygame.K_d, pygame.K_RETURN):
            throw, self.marked = self.marked, set()
            g.draw(throw)

    def on_draw_now(self):
        self.note("Now everyone may change cards.")

    def on_drew(self, seat, new):
        self.app.play("arcade", "draw_card")
        count = plural(len(new), "card") if new else "no card"
        if self.who(seat) == "You":
            self.at = 0
            self.note(f"You get {names(new)}. {self.worth_text()}" if new
                      else "You keep all.")
        else:
            self.note(f"{self.who(seat)} changes {count}.")

    def what_to_do(self):
        return ("Mark cards with Space, then D changes them. "
                f"{len(self.marked)} marked." if self.game.state == DRAWING
                and self.game.human_turn else super().what_to_do())

    legal_text = what_to_do


class PlayStud(PlayPoker):
    KIND, TOPIC, RECORD = STUD, TOPICS[STUD], "stud"
    HELP = [
        "Everyone puts in 1 token and gets two cards face down and one face "
        "up. Then three more cards come face up, and a last one face down. "
        "There is betting after each. The best five of your seven cards "
        "count.",
        "The lowest open card must bring in 1 token. If two are equal, the "
        "suit decides, from the lowest: clubs, diamonds, hearts, spades. The "
        "others call it, or raise to 2. From then on the best open cards "
        "speak first. From fifth street on, bets are 4.",
        BETTING_HELP,
        "T tells the open cards of all players. They tell you what others "
        "may have, and which cards you can no longer get."]

    def on_up_card(self, seat, card):
        self.app.play("arcade", "draw_card")
        self.note(f"{self.verb(seat, 'get', 'gets')} the {card.name}.")
        if self.game.street:
            self.said_hand = True

    def on_bring_in(self, seat):
        self.note(f"{self.verb(seat, 'bring', 'brings')} in 1.")

    def on_street(self, street):
        self.note(f"{STREETS[STUD][street].capitalize()}.")

    def on_last_card(self):
        self.app.play("arcade", "draw_card")
        self.note("The last card is face down." + (
            "" if 0 in self.game.folded else
            f" You get the {self.game.hands[0][-1].name}."))

    def hand_text(self):
        g = self.game
        return (f"Face down: {names(g.hands[0])}. Face up: "
                f"{names(g.up[0])}.")


class PlayHoldem(PlayPoker):
    KIND, TOPIC, RECORD = HOLDEM, TOPICS[HOLDEM], "holdem"
    HELP = [
        "Everyone gets two cards. Five cards come open on the table for all: "
        "three at once, the flop, then the turn, then the river. The best "
        "five of your two and those five count.",
        "Left of the button the first player puts in a small blind of 1, and "
        "the next a big blind of 2. With two players, the button has the "
        "small blind. There is betting before the flop and after each step. "
        "From the turn on, bets are 4.", BETTING_HELP]

    def on_board(self, street, new):
        self.app.play("arcade", "draw_card")
        words = STREETS[HOLDEM][street].capitalize()
        self.note(f"{words}: {names(new)}.")


# ---- drills ---------------------------------------------------------------
class Quiz(Turns):
    ROUNDS = Drill.ROUNDS

    def __init__(self, seed, two):
        super().__init__()
        self.dice, self.two = random.Random(seed), two
        self.round = self.right = 0
        self.new()

    def new(self):
        self.round += 1
        self.one, self.other = Drill.hands(self.dice, self.two)

    @property
    def answer(self) -> int:
        if not self.two:
            return value(self.one)[0] + 1
        a, b = value(self.one), value(self.other)
        return 1 if a > b else 2 if a < b else 3

    def say(self, answer: int) -> None:
        good, old = answer == self.answer, (self.one, self.other)
        self.right += good
        if self.round == self.ROUNDS:
            self.state = OVER
        else:
            self.new()
        self.tell("answer", good, *old)


class PlayQuiz(Play):
    TOPIC = "Hand ranking drills"
    HINT = "Number keys: answer   C: the cards again   Esc: menu"
    HELP = [
        "Which hand wins: you hear two hands of the same kind and press 1 or "
        "2, or 3 if they are equal. Then you hear what they are worth.",
        "Name the hand: you hear five cards and press a number. 1 high card, "
        "2 a pair, 3 two pairs, 4 three of a kind, 5 a straight, 6 a flush, "
        "7 a full house, 8 four of a kind, 9 a straight flush."]
    KEYS = [("Number keys", "Your answer"), ("C", "The cards again")]

    def setup(self, two=True):
        self.game = Quiz(self.seed, two)

    def questions(self):
        return {pygame.K_c: self.what_to_do}

    def press(self, key):
        answer = key - pygame.K_0
        if 1 <= answer <= (3 if self.game.two else 9):
            self.game.say(answer)

    def on_answer(self, good, one, other):
        g = self.game
        self.app.play("arcade", "point" if good else "bad")
        self.note("Right." if good else "No.")
        self.note(f"The first is {name(value(one))}. The second is "
                  f"{name(value(other))}." if g.two
                  else f"It is {name(value(one))}.")
        self.note(f"{g.right} of {g.ROUNDS} were right." if g.state == OVER
                  else self.what_to_do(), log=False)

    def what_to_do(self):
        g = self.game
        return (f"First: {names(g.one)}. Second: {names(g.other)}. 1, 2, or "
                "3 for equal?" if g.two else f"{names(g.one)}. What is it, 1 "
                "to 9?")

    def ready_text(self): return f"{self.app.line}. {self.what_to_do()}"

    def score_line(self):
        return (f"Question {self.game.round} of {self.game.ROUNDS}. Right: "
                f"{self.game.right}")

    def board_view(self):
        return tuple(self.game.one), tuple(self.game.other), self.game.state

    def draw(self, panel, surface):
        g = self.game
        panel.row(surface, (200, 200, 800, 150), g.one, wide=104, high=150)
        if g.two:
            panel.row(surface, (200, 450, 800, 150), g.other, wide=104,
                      high=150)
        else:
            for i, kind in enumerate(KINDS):
                panel.key(surface, (150 + i % 3 * 304, 420 + i // 3 * 80,
                                    290, 64), f"{i + 1} {kind}",
                          pygame.K_1 + i, size=22)

    @classmethod
    def learn_items(cls):
        return [("Right", "arcade", "point", (), 0),
                ("Wrong", "arcade", "bad", (), 0),
                ("Check", "arcade", "checked", (), 0),
                ("Bet", "arcade", "bet", (), 0)]
