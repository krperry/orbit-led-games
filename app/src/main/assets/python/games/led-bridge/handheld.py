"""Keys, words and picture of the Bridge Challenger."""
import pygame

from bidding import DOUBLE, PASS, REDOUBLE, STANDARD, call_name
from cardplay import BETWEEN
from cards import ACE, JACK, KING, QUEEN, Card, rank_name, rank_short
from game import BID, SEATS, Bridge
from players import OVER
from tables import SEAT, SUIT_KEYS, PlayBridge, chosen_seat
from tricks import PLAY

RANKS = {pygame.K_j: JACK, pygame.K_q: QUEEN, pygame.K_k: KING,
         pygame.K_a: ACE, pygame.K_0: 10,
         **{getattr(pygame, f"K_{n}"): n for n in range(1, 10)}}


class PlayChallenger(PlayBridge):
    TOPIC, RECORD = "The original bridge", "original"
    HINT = ("Type a bid or card, then Enter   P: pass   X: double   Arrows: "
            "your cards   W: hand   M: dummy   T: score   F1: help")
    HELP = [
        "This plays like the Bridge Challenger, a machine of 1979. It sat at "
        "the table and played the missing hands. Real cards lay beside it. "
        "Here it plays the three other hands and deals the cards too.",
        "First comes the auction. Type your bid as on the machine: a number, "
        "then C for clubs, D for diamonds, H for hearts, S for spades or N "
        "for no-trump, then Enter. P passes and X doubles.",
        "Then the cards are played. Type a card: its number or J, Q, K or A, "
        "0 for the ten, then its suit, then Enter. Or go through your cards "
        "with the arrow keys and press Enter. Delete clears what you typed.",
        "If your side plays the contract and you are the declarer, you play "
        "the dummy's cards too.",
        "W reads your cards, M the dummy, I the trick on the table, B the "
        "bids, G the contract, V who is vulnerable, T the score, L what you "
        "can do, and R what happened last.",
        "Each deal has a score of its own. A game of the machine is one "
        "match with the number of deals you chose. The rules of bridge are "
        "on the help page for bridge at a table."]
    KEYS = [
        ("1 to 7, C D H S N, Enter", "Bid"), ("P", "Pass"),
        ("X", "Double or redouble"),
        ("2 to 9, 0, J Q K A, then C D H S, Enter", "Play a card"),
        ("Arrow keys, Enter", "Go through your cards, and play one"),
        ("Delete", "Clear what you typed"), ("W", "Your cards"),
        ("M", "The dummy's cards"), ("I", "The trick on the table"),
        ("B", "The bids"), ("G", "The contract"),
        ("V", "Who is vulnerable"), ("T", "Score"),
        ("Y", "Play the last trick back"), ("L", "What you can do now")]

    def setup(self):
        me = self.seat = chosen_seat(self.app.chosen[SEAT])
        self.game = Bridge((me,), self.seed, self.level, self.pace,
                           boards=int(self.app.chosen["Boards in a match"]),
                           system=STANDARD)
        self.number, self.suit = 0, ""
        self.level_typed, self.pick = 0, PASS
        self.shown = ""                  # what the window keeps showing

    def questions(self):
        return {
            pygame.K_w: self.hand_text, pygame.K_m: self.dummy_text,
            pygame.K_i: self.table_text, pygame.K_b: self.auction_text,
            pygame.K_g: self.contract_text, pygame.K_t: self.ask_score,
            pygame.K_v: self.vulnerable_text, pygame.K_y: self.last_text,
            pygame.K_l: self.legal_text}

    def ask_score(self):
        ns, ew = self.game.totals
        self.shown = f"{ns:<4}{ew:>4}"
        return self.score_text()

    # ---- keys ------------------------------------------------------------
    def press(self, key):
        g = self.game
        if g.state == BETWEEN:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.app.be_quiet()
                g.go_on()
        elif not g.human_turn:
            self.app.play("keys", "edge")
        elif key == pygame.K_DELETE:
            self.number, self.suit = 0, ""
            self.app.play("arcade", "key_tone")
            self.say("Clear.")
        elif g.state == BID and key == pygame.K_p:
            g.call(PASS)
        elif g.state == BID and key == pygame.K_x:
            g.call(REDOUBLE if g.auction.times == 2 else DOUBLE)
        elif key in SUIT_KEYS or key in RANKS:
            self.typed(key)
        elif key == pygame.K_RETURN and (self.number or self.suit):
            self.enter()
        elif self.walk(key):
            self.number, self.suit = 0, ""
        elif g.state == PLAY:
            self.command(key)
        else:
            self.app.play("keys", "refused")
            self.say("Type a bid first, or press P to pass.")

    def typed(self, key):
        """One half of a bid or a card."""
        bid = self.game.state == BID
        if key in SUIT_KEYS and not (SUIT_KEYS[key] == "N" and not bid):
            self.suit = SUIT_KEYS[key]
        elif key in RANKS and (RANKS[key] < 8 if bid else RANKS[key] > 1):
            self.number = RANKS[key]
        else:
            self.app.play("keys", "refused")
            return
        self.app.play("arcade", "key_tone")
        self.shown = ""
        if self.number and self.suit:
            self.say((call_name(f"{self.number}{self.suit}") if bid else
                      Card(self.number, self.suit).name) + "? Enter.")
        elif self.number:
            self.say(str(self.number) if bid else rank_name(self.number))
        else:
            self.say(call_name(f"2{self.suit}")[2:])

    def enter(self):
        number, suit, self.number, self.suit = self.number, self.suit, 0, ""
        g = self.game
        if not number or not suit:
            self.app.play("keys", "refused")
            self.say("A number and a suit are needed.")
        elif g.state == BID:
            g.call(f"{number}{suit}")
        else:
            one = Card(number, suit)
            if one in self.hand():
                g.play(one)
            else:
                self.app.play("keys", "refused")
                self.say(f"The {one.name} is not in this hand.")

    # ---- the window ------------------------------------------------------
    def on_called(self, seat, call):
        super().on_called(seat, call)
        self.shown = f"{SEATS[seat][0]}    " + {
            PASS: "PAS", DOUBLE: " DB", REDOUBLE: " RD"}.get(
                call, call.replace("N", "NT"))

    def on_played(self, seat, one, leads):
        super().on_played(seat, one, leads)
        self.shown = f"{SEATS[seat][0]}   {rank_short(one.rank):>3}{one.suit}"

    def on_contract(self, contract):
        super().on_contract(contract)
        denom = contract.denom.replace("N", "NT")
        self.shown = f"{SEATS[contract.declarer][0]}    "
        self.shown += f"{contract.level}{denom}"

    def on_board_over(self, contract, tricks, got, step, other):
        super().on_board_over(contract, tricks, got, step, other)
        self.shown = f"{'EW' if got < 0 else 'NS'}{abs(got):>6}"

    def on_dealt(self, number, dealer):
        super().on_dealt(number, dealer)
        self.shown = f"DEAL{number:>4}"

    def window(self):
        if self.number or self.suit:
            return (f"{'BID' if self.game.state == BID else 'PLAY':<5}"
                    + (rank_short(self.number) if self.number else "-")
                    + (self.suit or "-"))
        return self.shown

    def prompt(self):
        g = self.game
        if g.state == BID and g.human_turn:
            return "Your bid: a number, a suit and Enter. Or P"
        return self.what_to_do()

    def board_view(self):
        return (*super().board_view(), self.number, self.suit, self.shown)

    def draw(self, panel, surface):
        g = self.game
        turn = g.auction.turn if g.state == BID else g.due
        live = g.state not in (OVER, BETWEEN)
        now = g.vulnerable
        lamps = [(SEATS[s][0], live and turn == s) for s in (2, 3, 0, 1)]
        lamps += [("NS V", now[0]), ("EW V", now[1]),
                  ("DB", g.auction.times == 2),
                  ("RD", g.auction.times == 4)]

        def key(label, name=""):
            return label, getattr(pygame, f"K_{name or label.lower()}")
        panel.machine(surface, (52, 142, 566, 546), self.window(), lamps, (
            (("RE", None), None, key("CL", "DELETE"), key("EN", "RETURN"),
             key("J"), key("Q"), key("K"), key("A")),
            (key("BR", "b"), key("PB", "y"), key("DB", "x"), key("SC", "t"),
             key("7"), key("8"), key("9"), key("10", "0")),
            (key("DL", "RETURN"), ("CV", None), key("VL", "v"),
             key("PL", "RETURN"), key("3"), key("4"), key("5"), key("6")),
            (key("C*", "c"), key("D*", "d"), key("H*", "h"), key("S*", "s"),
             key("NT", "n"), key("P"), key("1"), key("2"))))
        if g.open:
            hand = g.hands[g.dummy]
            panel.paper(surface, (646, 176, 492, 84), hand, self.at
                        if self.playing == g.dummy != self.seat else -1,
                        label=f"DUMMY: {SEATS[g.dummy]}")
        trick = [c for _, c in g.trick]
        panel.paper(surface, (646, 372, 492, 84), trick, label="   ".join(
            SEATS[s] for s, _ in g.trick) or "THE TRICK")
        panel.paper(surface, (646, 580, 492, 84), g.hands[self.seat],
                    self.at if self.playing == self.seat else -1,
                    label=f"YOUR CARDS: {SEATS[self.seat]}")

    @classmethod
    def learn_items(cls):
        return [("A key of the machine", "arcade", "key_tone", (), 0),
                *[item for item in super().learn_items()
                  if "advice" not in item[0]]]
