"""Keys, words and sounds of bridge at a table, and of its practice."""
import pygame

from bidding import (BIDS, DOUBLE, PASS, REDOUBLE, SIMPLE,
                     STANDARD, call_name, hear_all)
from cardplay import BETWEEN
from cards import suits_text
from game import (BID, CALLS, DUPLICATE, RUBBER, SEATS, Bridge, tricks_text)
from players import ACT, OVER
from shell import plural
from tricks import PLAY, TrickPlay, seats_of

BOARDS, SEAT, SYSTEM = "Boards in a match", "Your seat", "Bidding"
PARTNER, DEALS = "When partner plays the contract", "Deals"
OPTIONS = {
    BOARDS: (("1", "4", "8", "16"), "4"),
    SEAT: (("south", "west", "north", "east"), "south"),
    SYSTEM: ((SIMPLE, STANDARD), STANDARD),
    PARTNER: (("the computer plays", "you play"), "the computer plays"),
    DEALS: (("new ones", "set 1", "set 2", "set 3"), "new ones")}
LEVELS = {getattr(pygame, f"K_{pad}{n}"): n for n in range(1, 8)
          for pad in ("", "KP")}
SUIT_KEYS = {pygame.K_c: "C", pygame.K_d: "D", pygame.K_h: "H",
             pygame.K_s: "S", pygame.K_n: "N"}
SIDE_NAMES = ("North and South", "East and West")


def past(call: str) -> str:
    return {PASS: "passes", DOUBLE: "doubles", REDOUBLE: "redoubles"}.get(
        call, f"bids {call_name(call)}")


class PlayBridge(TrickPlay):
    TOPIC, RECORD = "Bridge at a table", "match"
    HINT = ("1 to 7 and C D H S N: bid   P: pass   X: double   Arrows, "
            "Enter: play   H: hand   D: dummy   A: auction   F1: help")
    HELP = [
        "Four players, two against two: north and south, east and west. All "
        "cards are dealt, 13 each. First comes the auction, then 13 tricks.",
        "A bid says how many tricks above six your side will take, and which "
        "suit is trump. The order is clubs, diamonds, hearts, spades, "
        "no-trump. To bid 1 heart, press 1 and then H. Or go through all "
        "allowed calls with Up and Down Arrow and press Enter. P passes, X "
        "doubles or redoubles. Three passes end the auction.",
        "The side with the last bid plays the contract. The player who named "
        "that suit first is the declarer. The player to the left leads a "
        "card. Then the declarer's partner, the dummy, lays all cards on the "
        "table, and the declarer plays both hands.",
        "You must follow the suit that was led if you can. The highest trump "
        "takes the trick, or else the highest card of the suit led. The "
        "winner leads next. Left and Right Arrow go through your cards, Up "
        "and Down Arrow go to another suit, Enter plays the card.",
        "H reads your cards, D the dummy, T the trick, Y the last trick, "
        "A the auction, C the contract, S the score, L what you can "
        "play. E explains what the calls of the last round mean.",
        "In a match each board has its own score, as in duplicate bridge. A "
        "contract that is made brings its tricks, 50 more, or 300 for a "
        "game, or 500 if your side is vulnerable. A game is a contract worth "
        "100 points. Slams bring more. Each trick missing costs 50, or 100 "
        "if vulnerable, and more if doubled.",
        "A computer table can play the same boards after you. It is one "
        "table of computer players and no real field. The difference is "
        "told in match points called IMPs."]
    KEYS = [
        ("1 to 7, then C, D, H, S or N", "Bid, for example 1 and H for one "
         "heart"),
        ("P", "Pass"), ("X", "Double or redouble"),
        ("Up and Down Arrow, Enter", "In the auction: go through the calls, "
         "and make one"), *TrickPlay.TRICK_KEYS[:4],
        ("D", "The dummy's cards"), ("A", "The auction"),
        ("E", "What the last calls mean"), ("C", "The contract"),
        *TrickPlay.TRICK_KEYS[4:],
        ("B", "Between boards: play this board again")]

    def setup(self, scoring=DUPLICATE, want="", compare=False):
        chosen = self.app.chosen
        self.seat = me = chosen_seat(chosen[SEAT])
        deals = chosen[DEALS]
        self.game = Bridge(
            (me,), self.seed, self.level, self.pace, scoring,
            int(chosen[BOARDS]), chosen[SYSTEM], want,
            chosen[PARTNER] == "the computer plays", compare,
            None if deals == "new ones" else int(deals[-1]))
        self.level_typed, self.pick = 0, PASS
        if want or scoring == RUBBER:
            self.RECORD = "rubber" if scoring == RUBBER else ""

    # ---- the hands -------------------------------------------------------
    @property
    def playing(self) -> int:
        """The hand the player walks through: the own one, or dummy."""
        g = self.game
        if g.state == PLAY and g.actor == self.seat:
            return g.due
        return self.seat

    def hand(self):
        return self.game.hands[self.playing]

    def legal(self):
        g = self.game
        return super().legal() if g.state == PLAY else self.hand()

    def hand_text(self):
        hand = self.game.hands[self.seat]
        return f"{plural(len(hand), 'card')}. {suits_text(hand)}"

    def dummy_text(self):
        g = self.game
        if not g.open:
            return "There is no dummy yet."
        return (f"{SEATS[g.dummy]} is dummy. "
                f"{suits_text(g.hands[g.dummy])}")

    # ---- keys ------------------------------------------------------------
    def questions(self):
        found = {**super().questions(), pygame.K_a: self.auction_text,
                 pygame.K_e: self.meaning_text,
                 pygame.K_c: self.contract_text,
                 pygame.K_d: self.dummy_text}
        if self.level_typed:             # now they are suits
            for key in SUIT_KEYS:
                found.pop(key, None)
        return found

    def press(self, key):
        g = self.game
        if g.state == BETWEEN and key == pygame.K_b:
            g.play_again()
        elif g.state == BID and g.human_turn:
            self.bid_key(key)
        else:
            super().press(key)

    def bid_key(self, key):
        g, app = self.game, self.app
        calls = g.auction.allowed()
        if key in LEVELS:
            self.level_typed = LEVELS[key]
            app.play("arcade", "key_tone")
            self.say(str(self.level_typed))
        elif key in SUIT_KEYS and self.level_typed:
            call, self.level_typed = (f"{self.level_typed}"
                                      f"{SUIT_KEYS[key]}"), 0
            g.call(call)
        elif key == pygame.K_p:
            g.call(PASS)
        elif key == pygame.K_x:
            g.call(REDOUBLE if g.auction.times == 2 else DOUBLE)
        elif key in (pygame.K_UP, pygame.K_DOWN):
            at = calls.index(self.pick) if self.pick in calls else 0
            new = max(0, min(len(calls) - 1,
                             at + (1 if key == pygame.K_UP else -1)))
            app.play("keys", "edge" if new == at else "step")
            self.pick, self.level_typed = calls[new], 0
            self.say(call_name(self.pick))
        elif key in ACT:
            g.call(self.pick if self.pick in calls else PASS)
        elif self.walk(key):
            pass
        else:
            app.play("keys", "edge")

    # ---- what happened ---------------------------------------------------
    def on_dealt(self, number, dealer):
        g = self.game
        self.app.play("arcade", "shuffle")
        self.after, self.at, self.pick, self.level_typed = 0.45, 0, PASS, 0
        what = "Hand" if g.scoring == RUBBER else "Board"
        self.note(f"{what} {number}{', again' if g.replay else ''}. You are "
                  f"{SEATS[self.seat]}. "
                  f"{self.verb(dealer, 'deal', 'deals')}. "
                  f"{self.vulnerable_text()}")
        self.note(self.hand_text(), log=False)

    def vulnerable_text(self):
        now = self.game.vulnerable
        if now[0] == now[1]:
            return ("Both sides are" if now[0] else "Nobody is"
                    ) + " vulnerable."
        return f"{SIDE_NAMES[now[1]]} are vulnerable."

    def on_bad_call(self, call):
        self.app.play("keys", "refused")
        last = self.game.auction.last_bid
        self.say(f"You cannot {'bid' if call in BIDS else ''} "
                 f"{call_name(call)} now."
                 + (f" The last bid was {call_name(last[1])}." if last
                    else ""))

    def on_called(self, seat, call):
        kind = {PASS: "pass", DOUBLE: "double", REDOUBLE: "double"}.get(
            call, "bid")
        self.app.play("arcade", "call", kind, side=self.side_of(seat))
        self.pick = PASS
        self.note("You " + {"passes": "pass", "doubles": "double",
                            "redoubles": "redouble"}.get(
                                past(call), f"bid {call_name(call)}") + "."
                  if seat == self.seat else f"{SEATS[seat]} {past(call)}.",
                  short=f"{self.who(seat)}, {call_name(call)}.")

    def on_advice(self, call, rule):
        good = call == rule.call
        self.app.play("arcade", "point" if good else "bad")
        self.note(f"{'Right' if good else 'The computer would say'}: "
                  f"{call_name(rule.call)}. That shows {rule.words}.",
                  log=False)

    def on_passed_out(self):
        self.note("Everybody passed.")

    def on_contract(self, contract):
        self.app.play("arcade", "contract")
        self.after = 0.5
        self.at = 0
        self.note(f"The contract is {contract.name} by "
                  f"{self.name_of(contract.declarer)}.")

    def name_of(self, seat):
        return "you" if seat == self.seat else SEATS[seat]

    def on_dummy(self, seat):
        self.app.play("arcade", "dummy")
        self.after = 0.5
        self.note("Your cards are the dummy." if seat == self.seat else
                  self.dummy_text())

    def mine(self, seat):
        return (seat - self.seat) % 2 == 0

    def why_not(self, one):
        return "It is not that hand's turn."

    def on_board_over(self, contract, tricks, got, step, other):
        g = self.game
        self.after = 0.6
        ours = got if self.seat % 2 == 0 else -got
        self.app.play("arcade", "win" if ours > 0 else
                      "lose" if ours < 0 else "tie")
        if contract:
            need = contract.level + 6
            self.note(f"{contract.name} by {self.name_of(contract.declarer)} "
                      f"is {tricks_text(tricks - need)}.")
        if g.replay:
            self.note("This board was a replay and does not count.")
        elif g.scoring == RUBBER:
            if step:
                self.note("That is a game." if step == "game" else
                          "That is the rubber.")
            self.note(self.score_text(), log=False)
        elif contract:
            self.note(f"{SIDE_NAMES[got < 0]} get {abs(got)}.")
        if other is not None:
            self.note(f"The computer table: {signed_side(other)}.")
        self.note("Press Enter to go on, or B to play this board again."
                  * (g.state != OVER), log=False)

    def on_honors(self, seat, worth):
        self.note(f"{worth} for honors in one hand, "
                  f"{SEATS[seat]}.")

    def on_replay_over(self):
        self.note("Press Enter for the end of the match.", log=False)

    def tell_notes(self):
        g = self.game
        if self.notes and g.human_turn and self.app.now is self:
            self.note(self.what_to_do(), log=False)
        elif g.state in (BETWEEN, OVER) and self.notes and not g.moving \
                and g.want == CALLS:
            self.note("Press Enter for the next hand."
                      if g.state == BETWEEN else "", log=False)
        super().tell_notes()

    def on_game_over(self):
        g = self.game
        if g.want == CALLS:
            self.note("That was the last hand.", log=False)
            return
        mine, theirs = g.totals[self.seat % 2], g.totals[1 - self.seat % 2]
        best = self.keep(mine - theirs) if mine > theirs else ""
        self.note(f"The end. {self.score_text()}{best}")

    # ---- words -----------------------------------------------------------
    def auction_text(self):
        g = self.game
        calls = " ".join(f"{self.who(g.auction.seat(i))}, {call_name(c)}."
                         for i, c in enumerate(g.auction.calls))
        return calls or f"No calls yet. {SEATS[g.dealer]} begins."

    def meaning_text(self):
        g = self.game
        if not g.auction.calls:
            return "No calls yet."
        _, used = hear_all(g.auction, g.system)
        first = max(0, len(used) - 4)
        return " ".join(
            f"{self.who(g.auction.seat(i))}, {call_name(g.auction.calls[i])}: "
            f"{used[i].words if used[i] else 'not in the bidding system'}."
            for i in range(first, len(used)))

    def contract_text(self):
        g = self.game
        if g.contract is None:
            last = g.auction.last_bid
            return "No contract yet." + (
                f" The last bid is {call_name(last[1])} by "
                f"{self.name_of(last[0])}." if last else "")
        need = g.contract.level + 6
        side = g.contract.declarer % 2
        return (f"{g.contract.name} by {self.name_of(g.contract.declarer)}: "
                f"{need} tricks. {SIDE_NAMES[side]} have "
                f"{g.tricks_of(side)}, the others {g.tricks_of(1 - side)}. "
                f"{self.vulnerable_text()}")

    def score_text(self):
        g = self.game
        ns, ew = g.totals
        words = f"North and South have {ns}, East and West {ew}."
        if g.scoring == RUBBER:
            below, games = g.rubber.below, g.rubber.games
            words += (f" Games: {games[0]} to {games[1]}. Towards the next "
                      f"game: {below[0]} to {below[1]}.")
        elif g.compare:
            words += (f" Against the computer table: {abs(g.imps)} IMPs "
                      f"for {SIDE_NAMES[g.imps < 0]}." if g.imps else
                      " Even with the computer table.")
        return words

    def legal_text(self):
        g = self.game
        if not g.human_turn:
            return super().legal_text()
        if g.state == BID:
            low = next((c for c in BIDS if g.auction.allows(c)), "")
            more = " or ".join(call_name(c) for c in (DOUBLE, REDOUBLE)
                               if g.auction.allows(c))
            return ("You can pass" + (f", {more}" if more else "")
                    + (f", or bid {call_name(low)} or more" if low else "")
                    + ".")
        return super().legal_text()

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == BETWEEN:
            return "Press Enter for the next board."
        if not g.human_turn:
            return ("The others play. Enter goes on at once." if
                    self.watching else "The others play.")
        if g.state == BID:
            return "Your call."
        hand = (f"From {SEATS[g.due]}'s cards: " if g.due != self.seat
                else "")
        return hand + self.turn_text()

    def ready_text(self):
        return f"{self.app.line}."

    def score_line(self):
        g = self.game
        if g.contract and g.state != BETWEEN:
            return (f"{g.contract.name} by {SEATS[g.contract.declarer]}. "
                    f"Tricks: NS {g.tricks_of(0)}, EW {g.tricks_of(1)}")
        return f"NS {g.totals[0]}, EW {g.totals[1]}"

    def prompt(self):
        g = self.game
        if g.state == BID and g.human_turn:
            return (f"Bid: {self.level_typed} and C, D, H, S or N"
                    if self.level_typed else
                    f"Your call. Enter: {call_name(self.pick)}")
        return self.what_to_do()

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (*super().board_view(), len(g.auction.calls), self.pick,
                self.level_typed, self.playing, tuple(g.totals))

    def draw(self, panel, surface):
        g = self.game
        notes = []
        if g.state == BID or g.contract is None:
            notes = ["THE AUCTION"] + [
                f"{SEATS[g.auction.seat(i)]}: {call_name(c)}"
                for i, c in enumerate(g.auction.calls)][-4:]
        trick = [(self.place_of(s), c) for s, c in g.trick]
        mine = g.hands[self.seat]
        own = self.playing == self.seat
        panel.table(surface, seats_of(self), trick, mine,
                    min(self.at, len(mine) - 1) if own else -1, (), notes)
        if not own and self.card:        # the chosen card of dummy
            panel.card(surface, (860, 420, 80, 112), self.card, True,
                       key=pygame.K_RETURN)

    @classmethod
    def learn_items(cls):
        return [
            *super().learn_items(),
            ("A bid", "arcade", "call", ("bid",), 0),
            ("A pass", "arcade", "call", ("pass",), 0),
            ("A double", "arcade", "call", ("double",), 0),
            ("The contract is found", "arcade", "contract", (), 0),
            ("The dummy's cards are laid down", "arcade", "dummy", (), 0),
            ("The board brings nothing", "arcade", "tie", (), 0),
            ("The advice agrees", "arcade", "point", (), 0),
            ("The advice differs", "arcade", "bad", (), 0)]

    def try_out(self):
        g = self.game
        for _ in range(40):
            if g.moving or g.state in (OVER, BETWEEN):
                return
            if g.state == BID:
                g.call(PASS)
            else:
                g.play(g.legal_cards()[0])


def chosen_seat(name: str) -> int:
    return [s.lower() for s in SEATS].index(name)


def signed_side(got: int) -> str:
    return (f"{abs(got)} for {SIDE_NAMES[got < 0]}" if got else
            "nothing for either side")


