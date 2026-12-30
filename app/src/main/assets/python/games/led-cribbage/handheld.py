"""Keys, words and picture of the cribbage of the Challenger."""
import pygame

from cardplay import BETWEEN, SHOW
from cards import ACE, JACK, KING, QUEEN, Card, in_order, rank_short
from game import DISCARD
from players import OVER
from tables import RULES, PlayCribbage

RANKS = {pygame.K_j: JACK, pygame.K_q: QUEEN, pygame.K_k: KING,
         pygame.K_a: ACE, pygame.K_1: ACE, pygame.K_0: 10,
         **{getattr(pygame, f"K_{n}"): n for n in range(2, 10)}}
SUITS = {pygame.K_c: "C", pygame.K_d: "D", pygame.K_h: "H",
         pygame.K_s: "S"}


class PlayChallenger(PlayCribbage):
    TOPIC, RECORD = "The original cribbage", "original"
    HINT = ("Type a card, then Enter   G: go   Arrows: your cards   W: hand  "
            " O: count   T: score   I: starter   F1: help")
    HELP = [
        "This is made like the Gin and Cribbage Challenger, a machine of "
        "about 1982. It plays the other hand and keeps the score. Real cards "
        "lay beside it.",
        "Type a card as on the machine: its number or J, Q, K or A, 0 for "
        "the ten, then its suit, C, D, H or S, then Enter. Or go through "
        "your cards with the arrow keys and press Enter.",
        "First choose two cards for the crib, one after the other. Then play "
        "your cards in turn. If no card fits, press G for go. Delete clears "
        "what you typed.",
        "W reads your cards, O the count, I the starter and whose crib it "
        "is, T the score, and L what you can do.", *RULES]
    KEYS = [("2 to 9, 0, J Q K A, then C D H S, Enter", "Choose a card"),
            ("Arrow keys, Enter", "Go through your cards, and choose one"),
            ("G", "Go"), ("Delete", "Clear what you typed"),
            ("W", "Your cards"), ("O", "The count"),
            ("I", "The starter, and whose crib it is"), ("T", "Score"),
            ("L", "What you can do now")]

    def setup(self):
        super().setup(target=121)
        self.RECORD = "original"
        self.number, self.suit, self.shown = 0, "", ""

    def questions(self):
        return {pygame.K_w: self.hand_text, pygame.K_o: self.count_text,
                pygame.K_i: self.table_text, pygame.K_t: self.ask_score,
                pygame.K_l: self.legal_text}

    def ask_score(self):
        self.shown = "Y{:<3}C{:>3}".format(*self.game.scores)
        return self.score_text()

    # ---- keys ------------------------------------------------------------
    def command(self, key):
        g = self.game
        if key == pygame.K_DELETE:
            self.number, self.suit, self.marked = 0, "", set()
            self.app.play("arcade", "key_tone")
            self.say("Clear.")
        elif key in RANKS or key in SUITS:
            self.typed(key)
        elif key == pygame.K_RETURN and (self.number or self.suit):
            one = Card(self.number, self.suit or "?")
            self.number, self.suit = 0, ""
            if one in self.hand():
                self.at = self.hand().index(one)
                self.take()
            else:
                self.refuse("That card is not in your hand." if one.rank
                            and one.suit != "?" else
                            "A number and a suit are needed.")
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            self.take()
        elif key == pygame.K_g:
            g.go()

    def walk(self, key):
        found = super().walk(key)
        if found:
            self.number, self.suit = 0, ""
        return found

    def take(self):
        """This card is played, or goes to the crib with a second one."""
        g = self.game
        if g.state != DISCARD:
            super().command(pygame.K_RETURN)
            return
        self.marked ^= {self.card}
        if len(self.marked) == 2:
            two, self.marked = self.marked, set()
            g.lay_away(two)
        elif self.marked:
            self.app.play("arcade", "key_tone")
            self.say(f"{self.card.name} for the crib. And the second card?")
        else:
            self.say(f"You keep the {self.card.name}.")

    def typed(self, key):
        if key in SUITS:
            self.suit = SUITS[key]
        else:
            self.number = RANKS[key]
        self.app.play("arcade", "key_tone")
        self.say(f"{Card(self.number, self.suit).name}? Enter."
                 if self.number and self.suit else
                 Card(self.number or 2, self.suit or "S").name.split(" of ")[
                     bool(self.suit)])

    def legal_text(self):
        if self.game.human_turn and self.game.state == DISCARD:
            return "Choose two cards for the crib, each with Enter."
        return super().legal_text()

    # ---- the window ------------------------------------------------------
    def on_dealt(self, number, dealer):
        super().on_dealt(number, dealer)
        self.shown = "DEALER " + "YC"[dealer]

    def on_starter(self, one):
        super().on_starter(one)
        self.shown = f"CUT  {rank_short(one.rank):>2}{one.suit}"

    def on_played(self, seat, one, count):
        super().on_played(seat, one, count)
        self.shown = f"{rank_short(one.rank):>2}{one.suit}   {count:>2}"

    def on_points(self, seat, found):
        super().on_points(seat, found)
        if not self.showing:
            self.shown = f"{'YC'[seat]} +{sum(p.worth for p in found)}"

    def on_go(self, seat):
        super().on_go(seat)
        self.shown = f"{'YC'[seat]} GO"

    def on_shown(self, what, seat, cards, found):
        super().on_shown(what, seat, cards, found)
        self.shown = (f"{'CRIB' if what == 'crib' else 'YC'[seat] + ' HD'}"
                      f"{sum(p.worth for p in found):>4}")

    def on_game_over(self, seat, skunk):
        super().on_game_over(seat, skunk)
        self.shown = ("YOU WIN", "I WIN")[seat]

    def window(self):
        if self.number or self.suit:
            return (f"CARD {rank_short(self.number) if self.number else '-'}"
                    f"{self.suit or '-'}")
        return self.shown

    def board_view(self):
        return (*super().board_view(), self.number, self.suit, self.shown)

    def draw(self, panel, surface):
        g = self.game

        def key(label, name):
            return label, getattr(pygame, f"K_{name}")
        panel.machine(surface, (52, 142, 566, 546), self.window(), (), (
            (("RESET", None), None, key("CLEAR", "DELETE"),
             key("YES/GO", "g"), key("JACK", "j"), key("QUEEN", "q"),
             key("KING", "k"), key("ACE", "a")),
            (("KNOCK", None), ("QUIT", None), key("SCORE", "t"),
             ("NO", None), key("7", "7"), key("8", "8"), key("9", "9"),
             key("10", "0")),
            (key("DEALER", "i"), ("LANG", None), ("CONV", None),
             key("HAND", "w"), key("3", "3"), key("4", "4"), key("5", "5"),
             key("6", "6")),
            (key("C*", "c"), key("D*", "d"), key("H*", "h"), key("S*", "s"),
             ("COMP", None), key("HUMAN", "RETURN"), key("1", "1"),
             key("2", "2"))))
        shown = g.state in (SHOW, BETWEEN) and len(g.shows) < (
            3 if g.dealer == 0 else 2)
        theirs = in_order(g.kept[1], True) if shown else [None] * len(
            g.hands[1])
        crib = g.crib if g.state == BETWEEN else [None] * len(g.crib)
        panel.paper(surface, (646, 170, 492, 84), theirs, label="COMPUTER")
        mine = "YOUR CRIB" if g.dealer == 0 else "COMPUTER'S CRIB"
        panel.paper(surface, (646, 296, 240, 84), crib, label=mine)
        panel.paper(surface, (900, 296, 200, 84),
                    [g.starter] if g.starter else [], label="STARTER")
        panel.paper(surface, (646, 434, 492, 84), [c for _, c in g.played],
                    label=f"COUNT {g.count}")
        panel.paper(surface, (646, 584, 492, 84), self.hand(), self.at
                    if g.state != OVER else -1, self.marked,
                    label="YOUR CARDS")

    @classmethod
    def learn_items(cls):
        return [("A key of the machine", "arcade", "key_tone", (), 0),
                *super().learn_items()]
