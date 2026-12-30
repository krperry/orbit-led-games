"""Keys, words and sounds of full gin, basic rummy and the drill."""
import random

import pygame

from cardplay import BETWEEN, CardPlay
from cards import in_order, names, new_deck, suits_text
from game import (DISCARD, DRAW, OFFER, Gin, Rules, Rummy, result_text)
from handheld import NUMBERS, lessons
from melds import (best, deadwood, least, melds_text, points)
from players import ACT, OVER, Play, Turns
from shell import plural

TARGET, SORT = "Points to win", "Order of your cards"
OPTIONS = {TARGET: (("50", "100", "150", "250"), "100"),
           SORT: (("by suit", "by rank"), "by suit")}
OPPONENTS = "Rummy opponents"
PEOPLE = ("You", "Ada", "Bruno", "Clara")


class PlayGin(CardPlay):
    TOPIC, RECORD = "Gin rummy", "gin"
    HINT = ("D: draw   U: take the open card   Enter: discard   K: knock   "
            "P: pass   H: hand   V: deadwood   S: score   F1: help")
    HELP = [
        "Collect sets of three or four cards of one rank, and runs of three "
        "or more in one suit. The ace is low. The rest of your cards is "
        "deadwood: pictures count 10, an ace 1, and the others their "
        "number.",
        "Both get ten cards. The first open card is offered to the player "
        "who did not deal, then to the dealer. U takes it and P passes. "
        "After that, each turn starts with D, a card from the stock, or U, "
        "the open card.",
        "Then discard: go to a card with Left and Right Arrow and press "
        "Enter. You cannot throw away the open card that you just took.",
        "With 10 points of deadwood or less you can knock. Go to the card "
        "you want to discard and press K. The game finds the best melds for "
        "both by itself. The other player may lay cards off on your melds, "
        "but not if you have no deadwood, which is gin.",
        "The knocker wins the difference. Gin brings 25 more. If the other "
        "has the same or less, that is an undercut, and brings the other 25 "
        "more. When two cards are left in the stock, nobody wins.",
        "A game goes to 100 points. The winner then gets 100 more, or 200 if "
        "the other has nothing, and both get 25 for each hand they won.",
        "In Oklahoma gin the first open card tells how much deadwood you may "
        "knock with. If it is an ace, only gin counts. In straight gin only "
        "gin counts always."]
    KEYS = [("Left and Right Arrow", "Go through your cards"),
            ("Up and Down Arrow", "Go to another suit"),
            ("D", "Draw from the stock"), ("U", "Take the open card"),
            ("P", "Pass on the first open card"),
            ("Enter or Space", "Discard this card, or go on"),
            ("K", "Knock with this card as the discard"),
            ("H", "Your cards"), ("V", "Your deadwood"),
            ("T", "The open card, the stock, and what was taken"),
            ("S", "Score"), ("L", "What you can do now")]

    def setup(self, limit=10, oklahoma=False, two=False, open_=False):
        self.game = Gin(Rules(limit, oklahoma, int(self.app.chosen[TARGET])),
                        ("Player 1", "Player 2") if two else ("You", "Ada"),
                        (0, 1) if two else (0,), self.seed, self.level,
                        self.pace)
        self.training = open_
        if two or open_:
            self.RECORD = ""

    def hand(self):
        cards = self.game.hands[self.seat]
        return (least(cards) if self.app.chosen[SORT] == "by rank"
                else in_order(cards, ace_low=True))

    def questions(self):
        return {**super().questions(), pygame.K_v: self.wood_text}

    def command(self, key):
        g = self.game
        if key == pygame.K_d:
            g.draw()
        elif key == pygame.K_u:
            g.take()
        elif key == pygame.K_p:
            g.skip()
        elif key in ACT or key == pygame.K_k:
            if g.state == DISCARD:
                g.discard(self.card, knock=key == pygame.K_k)
            else:
                g.tell("refused", "discard")

    # ---- what happened ---------------------------------------------------
    def private(self, text):
        """Only the player at the keyboard may ever hear this."""
        self.note(text, log=len(self.game.humans) == 1)

    def on_refused(self, action):
        self.app.play("keys", "refused")
        self.say(f"You cannot {action} now. {self.legal_text()}")

    def on_same_card(self):
        self.app.play("keys", "refused")
        self.say("You just took that card, so you cannot throw it away.")

    def on_too_much(self, left):
        self.app.play("keys", "refused")
        self.say(f"You would have {left} left, and may have "
                 f"{self.game.limit}.")

    def on_dealt(self, number, dealer):
        g = self.game
        self.app.play("arcade", "shuffle")
        self.after, self.at = 0.45, 0
        self.note(f"Hand {number}. {self.verb(dealer, 'deal', 'deals')}. The "
                  f"open card is the {g.up.name}.")
        if g.rules.oklahoma:
            self.note(f"You may knock with {g.limit}." if g.limit else
                      "Only gin counts.")
        self.fresh = True

    fresh = False

    def tell_notes(self):
        g = self.game
        if self.notes and g.human_turn and not self.covered:
            if self.fresh and len(g.humans) == 1:
                self.fresh = False
                self.note(self.hand_text(), log=False)
            if g.state != DISCARD:
                self.note(self.what_to_do(), log=False)
        super().tell_notes()

    def on_passed(self, seat):
        self.app.play("arcade", "beep")
        self.note(f"{self.verb(seat, 'pass', 'passes')}.")

    def on_took(self, seat, card):
        self.app.play("arcade", "draw_card" if seat in self.game.humans
                      else "dealer_card")
        self.note(f"{self.verb(seat, 'take', 'takes')} the {card.name}.")
        self.find(card)

    def on_drew(self, seat, card):
        if seat in self.game.humans:
            self.app.play("arcade", "draw_card")
            self.private(f"You draw the {card.name}.")
            self.find(card)
        else:
            self.app.play("arcade", "dealer_card")
            self.note(f"{self.who(seat)} draws.", short="")

    def find(self, card):
        """Go to the new card, so that it can be thrown away at once."""
        if self.game.actor == self.seat:
            self.at = self.hand().index(card)
            if self.training:
                self.private(self.wood_text())

    def on_discarded(self, seat, card):
        self.app.play("arcade", "place")
        self.note(f"{self.verb(seat, 'discard', 'discards')} the "
                  f"{card.name}.")
        self.at = max(0, self.at - 1)

    def on_knocked(self, seat, card, left):
        self.app.play("arcade", "knock" if left else "gin")
        self.note(f"{self.verb(seat, 'knock', 'knocks')} with {left}." if left
                  else f"{self.verb(seat, 'have', 'has')} gin!")

    def on_hand_over(self, winner, won, why):
        g = self.game
        for seat, hand in g.open.items():
            self.note(f"{self.verb(seat, 'have', 'has')} "
                      f"{result_text(hand)}.")
        self.after = 0.9
        if winner is None:
            self.app.play("arcade", "tie")
            self.note("Two cards are left in the stock. Nobody wins.")
        else:
            if why != "gin":
                self.app.play("arcade", "win" if winner in g.humans
                              else "lose")
            self.note("An undercut!" * (why == "undercut"), log=False)
            self.note(f"{self.verb(winner, 'win', 'wins')} {won}. "
                      f"{self.score_text()}")
        if winner is None or g.scores[winner] < g.rules.target:
            self.note("Press Enter for the next hand.", log=False)

    def on_game_over(self, winner, shutout):
        g = self.game
        self.app.play("arcade", "win" if winner in g.humans else "lose")
        best = self.keep(g.final[0] - g.final[1]) if winner == 0 else ""
        self.note(f"{self.verb(winner, 'win', 'wins')} the game with "
                  f"{g.final[winner]} points against {g.final[1 - winner]}."
                  + best)

    # ---- words -----------------------------------------------------------
    def hand_text(self):
        if self.covered:
            return self.cover_text()
        hand = self.hand()
        if self.app.chosen[SORT] == "by rank":
            return f"{len(hand)} cards: {names(hand)}."
        return f"{len(hand)} cards. {suits_text(hand, True)}"

    def wood_text(self):
        if self.covered:
            return self.cover_text()
        g, hand = self.game, set(self.hand())
        if len(hand) == 11:              # after the best discard
            can = [c for c in hand if c != g.took]
            throw = min(can, key=lambda c: (deadwood(hand - {c}),
                                            -points([c]), c))
            left, melds, _ = best(hand - {throw})
            more = f" without the {throw.name}" * self.training
            words = f"Deadwood {left}{more}, after the best discard."
        else:
            left, melds, _ = best(hand)
            words = f"Deadwood {left}."
        return words + (f" Melds: {melds_text(melds)}."
                        if self.training else "")

    def score_text(self):
        g = self.game
        return " ".join(f"{self.verb(s, 'have', 'has')} {g.scores[s]}."
                        for s in (0, 1))

    def table_text(self):
        g = self.game
        took = [f"{self.verb(s, 'have', 'has')} taken {names(g.taken[s])}."
                for s in (0, 1) if g.taken[s]]
        return (f"The open card is the {g.up.name}. " if g.up else
                "There is no open card. ") + " ".join((
                    f"{plural(len(g.deck), 'card')} in the stock.", *took))

    def legal_text(self):
        g = self.game
        if self.covered:
            return self.cover_text()
        if g.state == BETWEEN:
            return "Press Enter for the next hand."
        if not g.human_turn:
            return "It is not your turn."
        return {OFFER: f"U takes the {g.up.name}, P passes." if g.up else "",
                DRAW: "D draws from the stock." if g.must_stock else
                f"D draws from the stock, U takes the "
                f"{g.up.name if g.up else ''}.",
                DISCARD: "Enter discards the chosen card. K knocks with it."
                }.get(g.state, "")

    what_to_do = legal_text

    def ready_text(self): return f"{self.app.line}."
    def score_line(self): return self.score_text()

    def prompt(self):
        return "Enter: menu" if self.game.state == OVER else self.legal_text()

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (*super().board_view(), tuple(map(tuple, g.hands)),
                len(g.deck), g.up, tuple(g.scores))

    def draw(self, panel, surface):
        g = self.game
        other = 1 - self.seat
        theirs = [None] * len(g.hands[other])
        if g.open:
            theirs = in_order(g.hands[other], True)
        mine = [None] * len(self.hand()) if self.covered else self.hand()
        panel.rummy(surface, [(g.names[other], theirs, g.actor == other)],
                    g.up, len(g.deck), [], mine, self.at, self.marked)

    @classmethod
    def learn_items(cls):
        return [*lessons(), *[item for item in super().learn_items()
                              if item[1] == "keys"],
                ("Pass", "arcade", "beep", (), 0)]

    def try_out(self):
        for _ in range(4):
            if self.game.moving:
                return
            self.game.skip()


class PlayRummy(CardPlay):
    TOPIC, RECORD, MARKS = "Basic rummy", "rummy", True
    HINT = ("D: draw   U: take   Space: mark   M: meld   O: lay off   "
            "Enter: discard   H: hand   T: table   S: score   F1: help")
    HELP = [
        "Be the first to get rid of all your cards. Two players get ten "
        "cards, three or four players get seven.",
        "Each turn starts with D, a card from the stock, or U, the open "
        "card. Then you may put melds on the table: mark three or more cards "
        "with Space, and press M. They must be a set of one rank, or a run "
        "in one suit. The ace is low.",
        "O lays the card you are on off on any meld on the table, also one "
        "of another player, if it fits.",
        "Enter discards the card you are on and ends your turn. If you have "
        "no cards left, you win the hand, and get the points of all cards "
        "the others still hold. Pictures count 10, an ace 1.",
        "When the stock is empty, the discards are turned over. After the "
        "second time nobody wins the hand."]
    KEYS = [("Left and Right Arrow", "Go through your cards"),
            ("Up and Down Arrow", "Go to another suit"),
            ("D", "Draw from the stock"), ("U", "Take the open card"),
            ("Space", "Mark a card"), ("M", "Meld the marked cards"),
            ("O", "Lay this card off on a meld"),
            ("Enter", "Discard this card, or go on"),
            ("H", "Your cards"), ("T", "The table"), ("S", "Score"),
            ("L", "What you can do now")]

    def setup(self):
        count = int(self.app.chosen[OPPONENTS]) + 1
        self.game = Rummy(PEOPLE[:count], (0,), self.seed, self.level,
                          self.pace, int(self.app.chosen[TARGET]))

    hand = PlayGin.hand
    hand_text = PlayGin.hand_text
    on_refused, on_same_card = PlayGin.on_refused, PlayGin.on_same_card
    on_took, on_drew = PlayGin.on_took, PlayGin.on_drew
    on_discarded, private = PlayGin.on_discarded, PlayGin.private
    training = False

    def find(self, card):
        if self.game.actor == self.seat:
            self.at = self.hand().index(card)

    def command(self, key):
        g = self.game
        if key == pygame.K_d:
            g.draw()
        elif key == pygame.K_u:
            g.take()
        elif key == pygame.K_SPACE:
            self.mark()
        elif key == pygame.K_m:
            marked, self.marked = self.marked, set()
            g.lay(marked)
        elif key == pygame.K_o:
            g.add(self.card)
        elif key == pygame.K_RETURN:
            self.marked = set()
            g.discard(self.card)

    def on_no_meld(self):
        self.app.play("keys", "refused")
        self.say("Those cards are no set and no run. Mark three or more.")

    def on_does_not_fit(self):
        self.app.play("keys", "refused")
        self.say(f"The {self.card.name} does not fit on a meld.")

    def on_dealt(self, number, dealer):
        self.app.play("arcade", "shuffle")
        self.after, self.at, self.fresh = 0.45, 0, True
        self.note(f"Hand {number}. The open card is the "
                  f"{self.game.up.name}.")

    fresh = False

    def tell_notes(self):
        g = self.game
        if self.notes and g.human_turn:
            if self.fresh:
                self.fresh = False
                self.note(self.hand_text(), log=False)
            if g.state == DRAW:
                self.note(self.what_to_do(), log=False)
        super().tell_notes()

    def on_turned_over(self):
        self.app.play("arcade", "shuffle")
        self.note("The discards are the new stock.")

    def on_melded(self, seat, cards):
        self.app.play("arcade", "melded")
        self.at = 0
        self.note(f"{self.verb(seat, 'put', 'puts')} down "
                  f"{melds_text([cards])}.")

    def on_laid_off(self, seat, card, meld):
        self.app.play("arcade", "changed")
        self.at = 0
        self.note(f"{self.verb(seat, 'lay', 'lays')} off the {card.name}: "
                  f"{melds_text([meld])}.")

    def on_hand_over(self, winner, won):
        self.app.play("arcade", "tie" if winner is None else
                      "win" if winner == 0 else "lose")
        self.after = 0.9
        self.note("Nobody wins the hand." if winner is None else
                  f"{self.verb(winner, 'are', 'is')} out and "
                  f"{self.verb(winner, 'win', 'wins').split()[-1]} {won}. "
                  f"{self.score_text()}")
        if winner is None or self.game.scores[winner] < self.game.target:
            self.note("Press Enter for the next hand.", log=False)

    def on_game_over(self, winner, _):
        best = self.keep(self.game.scores[0]) if winner == 0 else ""
        self.note(f"{self.verb(winner, 'win', 'wins')} the game.{best}")

    def score_text(self):
        g = self.game
        return " ".join(f"{self.verb(s, 'have', 'has')} {score}."
                        for s, score in enumerate(g.scores))

    def table_text(self):
        g = self.game
        counts = ", ".join(f"{self.who(s)} {len(h)}"
                           for s, h in enumerate(g.hands))
        return (f"The open card is the {g.up.name}. " if g.up else "") + (
            f"Melds: {melds_text(g.melds)}. Cards: {counts}. "
            f"{plural(len(g.deck), 'card')} in the stock.")

    def legal_text(self):
        g = self.game
        if g.state == BETWEEN:
            return "Press Enter for the next hand."
        if not g.human_turn:
            return "It is not your turn."
        if g.state == DRAW:
            return "D draws from the stock" + (
                f", U takes the {g.up.name}." if g.up else ".")
        fits = [c for c in self.hand() if g.fits(c) is not None]
        return ("Space marks, M melds, O lays off, Enter discards. "
                + (f"On the table fit: {names(fits)}." if fits else ""))

    what_to_do = legal_text

    def ready_text(self): return "Basic rummy."
    def score_line(self): return self.score_text()

    def prompt(self):
        return "Enter: menu" if self.game.state == OVER else self.legal_text()

    def board_view(self):
        g = self.game
        return (*super().board_view(), tuple(map(tuple, g.hands)),
                len(g.deck), g.up, tuple(g.scores), tuple(g.melds))

    def draw(self, panel, surface):
        g = self.game
        panel.rummy(surface, [(g.names[s], [None] * len(g.hands[s]),
                               g.actor == s) for s in range(1, len(g.hands))],
                    g.up, len(g.deck), g.melds, self.hand(), self.at,
                    self.marked)

    learn_items = classmethod(lambda cls: PlayGin.learn_items() + [
        ("A card is laid off", "arcade", "changed", (), 0)])

    def try_out(self):
        if not self.game.moving:
            self.game.draw()
            card = next(c for c in self.game.hands[0])
            self.game.discard(card)


class MeldQuiz(Turns):
    """Practice: how much deadwood does this hand have at least?"""
    ROUNDS = 8

    def __init__(self, seed):
        super().__init__()
        self.dice, self.round, self.right = random.Random(seed), 0, 0
        self.new()

    def new(self):
        self.round += 1
        self.typed = ""
        while True:                      # a hand with something to find
            self.hand = new_deck(self.dice)[:10]
            left, melds, _ = best(self.hand)
            if len(melds) >= 1 and (len(melds) > 1
                                    or self.dice.random() < 0.01):
                return

    def enter(self):
        if not self.typed or self.state == OVER:
            return
        old, good = self.hand, int(self.typed) == deadwood(self.hand)
        self.right += good
        if self.round == self.ROUNDS:
            self.state = OVER
        else:
            self.new()
        self.tell("answer", good, old)


class PlayMelds(Play):
    TOPIC = "Find the melds"
    HINT = "0 to 9: deadwood   Enter: answer   C: cards   Esc: menu"
    HELP = ["You hear ten cards. Find the best sets and runs, add up the "
            "cards that are left, type the number and press Enter. Then you "
            "hear the best way. Some cards could be used in two ways, so "
            "look twice."]
    KEYS = [("0 to 9", "Type the deadwood"), ("Enter", "Answer"),
            ("Delete", "Clear"), ("C", "The cards again")]

    def setup(self):
        self.game = MeldQuiz(self.seed)

    def questions(self):
        return {pygame.K_c: self.what_to_do}

    def press(self, key):
        g = self.game
        if key in NUMBERS:
            g.typed = (g.typed + str(NUMBERS[key]))[-2:]
            self.app.play("arcade", "picked", 5)
            self.say(g.typed)
        elif key == pygame.K_DELETE:
            g.typed = ""
            self.say("Clear.")
        elif key in ACT:
            g.enter()

    def on_answer(self, good, hand):
        g = self.game
        self.app.play("arcade", "point" if good else "bad")
        left, melds, rest = best(hand)
        self.note(("Right" if good else "No") + f", {left}. Melds: "
                  f"{melds_text(melds)}. Left: {names(least(rest))}.")
        self.note(f"{g.right} of {g.ROUNDS} were right." if g.state == OVER
                  else self.what_to_do(), log=False)

    def what_to_do(self):
        return f"{suits_text(self.game.hand, True)} How much deadwood?"

    def ready_text(self): return f"Find the melds. {self.what_to_do()}"

    def score_line(self):
        g = self.game
        return f"Hand {g.round} of {g.ROUNDS}. Right: {g.right}. {g.typed}"

    def board_view(self):
        return tuple(self.game.hand), self.game.typed, self.game.state

    def draw(self, panel, surface):
        panel.row(surface, (80, 330, 1040, 140),
                  in_order(self.game.hand, True), wide=92, high=140)

    @classmethod
    def learn_items(cls):
        return [("Right", "arcade", "point", (), 0),
                ("Wrong", "arcade", "bad", (), 0),
                *lessons()[:3]]
