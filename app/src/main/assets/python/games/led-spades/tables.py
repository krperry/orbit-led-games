"""Keys, words and sounds of Spades."""
import pygame

from cardplay import BETWEEN
from cards import suits_text
from game import (BID, BLIND, NIL, SEATS, TEAMS, Rules, Spades, good_bid)
from players import ACT, OVER
from shell import ON_OFF, plural
from tricks import PLAY, TrickPlay, seats_of

TARGET, BLIND_NIL, BAGS = ("Points to win", "Blind nil",
                           "Ten bags cost 100")
OPTIONS = {TARGET: (("200", "300", "500"), "500"),
           BLIND_NIL: (ON_OFF, "off"), BAGS: (ON_OFF, "on")}
NUMBERS = {getattr(pygame, f"K_{pad}{n}"): n for n in range(10)
           for pad in ("", "KP")}
del NUMBERS[pygame.K_KP0]                # screen readers use it


def bid_name(number: int) -> str:
    return {NIL: "nil", BLIND: "blind nil"}.get(number, str(number))


class PlaySpades(TrickPlay):
    TOPIC, RECORD = "Spades", "spades"
    HINT = ("0 to 9, Up, Down, Enter: bid   Arrows, Enter: play   H: hand   "
            "T: trick   B: bids   S: score   F1: help")
    HELP = [
        "Two teams of two: you are south, and north is your partner. "
        "Everybody has 13 cards. Spades are always trump.",
        "First each player bids how many tricks they will take. Type the "
        "number, or change it with Up and Down Arrow, and press Enter. The "
        "bids of a team are added.",
        "0 is nil: you say that you take no trick at all. You are asked once "
        "more before it counts.",
        "Then play tricks. Follow the suit that was led if you can. The "
        "highest spade takes the trick, or else the highest card of the "
        "suit led. Spades cannot be led before one was played, unless you "
        "have only spades.",
        "A team that makes its bid gets 10 points for each trick bid. Each "
        "trick more is a bag and brings 1 point, but ten bags cost 100. A "
        "team that fails loses 10 for each trick bid.",
        "Nil brings your team 100 points if you take no trick, and costs 100 "
        "if you take one. Partner's bid is scored by itself. The tricks of a "
        "failed nil do not help partner, but count as bags. The first team "
        "with 500 points wins.",
        "H reads your cards, T the trick, Y the last trick, B the bids and "
        "tricks, S the score with bags, and L the cards you can play.",
        "With the option blind nil you can say nil before you see your "
        "cards, for 200 points. Your team must be 100 points behind."]
    KEYS = [("0 to 9, Up and Down Arrow, Enter", "Bid"),
            *TrickPlay.TRICK_KEYS[:5], ("B", "The bids and the tricks"),
            *TrickPlay.TRICK_KEYS[5:],
            ("N", "Blind nil, if the option is on"),
            ("A", "Advice, in practice only")]

    def setup(self, two=False, nil=False, advice=False):
        chosen = self.app.chosen
        rules = Rules() if self.app.game_type == "classic" else Rules(
            int(chosen[TARGET]), chosen[BLIND_NIL] == "on",
            chosen[BAGS] == "on")
        self.game = Spades(rules, (0, 2) if two else (0,), self.seed,
                           self.level, self.pace, nil)
        self.advice = advice or nil
        self.number, self.sure = 3, False
        self.unseen = False              # may still bid blind nil
        if two or nil or advice or rules != Rules():
            self.RECORD = ""

    def questions(self):
        found = {**super().questions(), pygame.K_b: self.bids_text}
        if self.advice:
            found[pygame.K_a] = self.advice_text
        return found

    # ---- keys ------------------------------------------------------------
    def press(self, key):
        g = self.game
        if self.unseen and not self.covered and g.human_turn:
            if key == pygame.K_n:
                self.unseen = False
                g.bid(BLIND)
            elif key in ACT:
                self.unseen = False
                self.app.play("keys", "step")
                self.say(f"{self.hand_text()} {self.what_to_do()}")
            return
        if g.state == BID and g.human_turn and not self.covered:
            self.bid_key(key)
        else:
            super().press(key)

    def bid_key(self, key):
        g, app = self.game, self.app
        if key in NUMBERS or key in (pygame.K_UP, pygame.K_DOWN):
            if key in NUMBERS:
                typed = NUMBERS[key]
                ten = self.number * 10 + typed   # 1 and 2 are 12
                new = ten if self.typing and 10 <= ten <= 13 else typed
                self.typing = True
            else:
                new = max(0, min(13, self.number + (
                    1 if key == pygame.K_UP else -1)))
                self.typing = False
            app.play("keys", "edge" if new == self.number
                     and key not in NUMBERS else "step")
            self.number, self.sure = new, False
            self.say(f"{bid_name(new)}. Enter.")
        elif key in ACT:
            if self.number == NIL and not self.sure:
                self.sure = True
                app.play("keys", "mark")
                self.say("Nil means that you take no trick at all. Press "
                         "Enter again to bid it.")
            else:
                g.bid(self.number)
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.walk(key)
        else:
            app.play("keys", "edge")

    typing = False

    # ---- what happened ---------------------------------------------------
    def on_dealt(self, number, dealer):
        g = self.game
        self.app.play("arcade", "shuffle")
        self.after, self.at, self.replayed = 0.45, 0, -1
        self.typing = self.sure = False
        self.unseen = any(g.may_be_blind(s) for s in g.humans)
        self.note(f"Hand {number}. {self.verb(dealer, 'deal', 'deals')}.")
        if len(g.humans) == 1:
            self.number = 3
            self.note("Your cards are not told yet." if self.unseen
                      else self.hand_text(), log=False)

    def on_bid(self, seat, number):
        self.app.play("arcade", "bid", number, side=self.side_of(seat))
        self.typing = self.sure = False
        self.number = 3
        if seat in self.game.humans:
            self.unseen = False
        self.note(f"{self.verb(seat, 'bid', 'bids')} {bid_name(number)}.",
                  short=f"{self.who(seat)}, {bid_name(number)}.")

    def on_bad_bid(self, number):
        self.app.play("keys", "refused")
        self.say("You cannot bid that.")

    def on_bids(self, bids):
        self.note(self.bids_text() + " You must take no trick.")

    def on_broken(self):
        self.app.play("arcade", "broken")
        self.note("Spades are broken.")

    def mine(self, seat):
        return (seat - self.seat) % 2 == 0

    def on_trick(self, seat, count):
        g, team = self.game, seat % 2
        failed = g.bids[seat] <= 0 and count == 1
        bag = g.team_tricks(team) > g.team_bid(team)
        super().on_trick(seat, count)
        if failed:
            self.app.play("arcade", "nil_failed")
            self.after = 0.5
            self.note(f"The {bid_name(g.bids[seat])} of "
                      f"{self.name_of(seat)} has failed.")
        elif bag:
            self.app.play("arcade", "bag")
            self.note("That is a bag." if self.mine(seat) else
                      "A bag for them.", short="Bag.")

    def name_of(self, seat):
        return self.who(seat).lower() if self.who(seat) == "You" \
            else SEATS[seat]

    def on_round_over(self, results):
        g = self.game
        mine = results[self.seat % 2].total
        self.app.play("arcade", "win" if mine > 0 else "lose")
        self.after = 0.9
        if g.nil_practice:
            made = g.won[self.seat] == 0
            self.note("You made nil!" if made else "Nil failed this time.")
        for team, result in enumerate(results):
            self.note(f"{TEAMS[team]}: " + ", ".join(
                f"{name} {points}" for name, points in result.parts) + ".")
        self.note(self.score_text())
        if max(g.scores) < g.rules.target or g.nil_practice:
            self.note("Press Enter for the next hand.", log=False)

    def on_tie(self):
        self.note("Both have the same, so one more hand is played. Press "
                  "Enter.")

    def on_game_over(self, team):
        g = self.game
        self.app.play("arcade", "win" if team == 0 else "lose")
        ahead = abs(g.scores[0] - g.scores[1])
        best = self.keep(ahead) if team == 0 else ""
        self.note(f"{TEAMS[team]} win the game by {ahead} points.{best}")

    def tell_notes(self):
        g = self.game
        if self.notes and g.human_turn and not self.covered:
            self.note(self.what_to_do(), log=False)
        super().tell_notes()

    # ---- words -----------------------------------------------------------
    def hand_text(self):
        if self.covered:
            return self.cover_text()
        if self.unseen:
            return "You have not looked at your cards. Press Enter to look."
        return f"{plural(len(self.hand()), 'card')}. " \
               f"{suits_text(self.hand())}"

    def bids_text(self):
        g = self.game
        words = []
        for seat in range(4):
            bid = g.bids[seat]
            words.append(f"{self.who(seat)}: " + (
                "no bid yet" if bid is None else
                f"bid {bid_name(bid)}, took {g.won[seat]}") + ".")
        if None not in g.bids:
            words += [f"{TEAMS[t]}: {g.team_tricks(t)} of {g.team_bid(t)}."
                      for t in (0, 1)]
        return " ".join(words)

    def score_text(self):
        g = self.game
        return " ".join(f"{TEAMS[t]}: {g.scores[t]}, "
                        f"{plural(g.bags[t], 'bag')}." for t in (0, 1))

    def why_not(self, one):
        return "Spades are not broken yet, so you cannot lead them."

    def advice_text(self):
        g = self.game
        if not g.human_turn:
            return "It is not your turn."
        if g.state == BID:
            return f"I would bid {bid_name(good_bid(self.hand()))}."
        one = g.view(self.seat).policy(g.legal_cards())
        return f"I would play the {one.name}."

    def legal_text(self):
        if self.covered:
            return self.cover_text()
        if self.game.state == BID and self.game.human_turn:
            return "You can bid 0, which is nil, to 13."
        return super().legal_text()

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == BETWEEN:
            return ("Press Enter for the next hand. Left and Right Arrow go "
                    "through the tricks.")
        if not g.human_turn:
            return "The others play."
        if self.unseen:
            return ("Press N for blind nil, or Enter to look at your cards.")
        if g.state == BID:
            return "Your bid."
        return self.turn_text()

    def ready_text(self): return f"{self.app.line}."

    def prompt(self):
        if self.covered:
            return "The cards are hidden. Press Enter"
        if self.game.state == BID and self.game.human_turn \
                and not self.unseen:
            return f"Your bid: {bid_name(self.number)}. Enter bids it"
        return self.what_to_do().split(". Left")[0]

    def score_line(self):
        g = self.game
        return (f"You and North {g.scores[0]}, bags {g.bags[0]}   West and "
                f"East {g.scores[1]}, bags {g.bags[1]}")

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (*super().board_view(), tuple(g.bids), g.broken, self.number,
                self.unseen, tuple(g.scores))

    def draw(self, panel, surface):
        g = self.game
        hidden = self.covered or self.unseen
        mine = [None] * len(self.hand()) if hidden else self.hand()
        notes = ["TOOK / BID"] + [
            f"{SEATS[s]}: {g.won[s]} / "
            f"{'?' if g.bids[s] is None else bid_name(g.bids[s])}"
            for s in range(4)]
        panel.table(surface, seats_of(self),
                    [(self.place_of(s), c) for s, c in g.trick], mine,
                    min(self.at, len(mine) - 1) if g.state == PLAY else -1,
                    (), notes)
        panel.pip(surface, "S", (1090, 160), 20, panel.suit_color("S")
                  if g.broken else (40, 60, 70))
        panel.text(surface, "BROKEN" if g.broken else "NOT BROKEN",
                   (1090, 200), 16)
        if g.state == BID and g.human_turn and not hidden:
            panel.text(surface, f"BID {bid_name(self.number).upper()}",
                       (600, 400), 60, panel.suit_color("S"))

    @classmethod
    def learn_items(cls):
        return [
            *super().learn_items(),
            ("Somebody bids three", "arcade", "bid", (3,), 0),
            ("Somebody bids nil", "arcade", "bid", (0,), 0),
            ("Spades are broken", "arcade", "broken", (), 0),
            ("A bag: one trick too many", "arcade", "bag", (), 0),
            ("A nil has failed", "arcade", "nil_failed", (), 0)]

    def try_out(self):
        g = self.game
        for _ in range(8):
            if g.moving or g.state in (OVER, BETWEEN):
                return
            if g.state == BID:
                g.bid(3)
            else:
                g.play(g.legal_cards()[0])
