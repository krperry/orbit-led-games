"""Keys, words and sounds of the original Jackpot. See classic.py."""
import pygame

from cards import names
from classic import (BET, DEALER, DEALT, DONE, IDLE, PLAY, Jackpot, bonus,
                     total, worth)
from players import ACT, Play
from vfd import BLINK, BROWN, IVORY, ORANGE, number_slots

NUMBERS = {getattr(pygame, f"K_{pad}{n}"): n for n in range(10)
           for pad in ("", "KP")}
del NUMBERS[pygame.K_KP0]                # screen readers use it


def hand_text(hand) -> str:
    """The cards and what they are worth."""
    points, soft = worth(hand)
    return f"{names(hand)}. {'Soft ' * soft}{points}."


class PlayJackpot(Play):
    HINT = ("D: deal   B, number, Enter: bet   H: hit   S: stand   "
            "X: double   P: split   T: total   C: cards   F1: help")
    RECORD = "jackpot"
    HELP = [
        "This plays the blackjack of Entex's Jackpot of 1980. The machine is "
        "the dealer. Get closer to 21 than the dealer, but not over it. An "
        "ace is 1 or 11, and the picture cards are 10.",
        "Press D to deal. All cards lie face down. Press B, type a bet from "
        "1 to 999, and press Enter, which is the key GO. Then you see your "
        "cards and the dealer's second card.",
        "H hits, which means one more card, up to three. S stands. The "
        "dealer draws up to 16 and stands on 17. An equal hand wins "
        "nothing.",
        "X doubles the bet for one more card. You can only do that when your "
        "first two cards make 11. P splits two cards of the same rank, such "
        "as two sixes, into two hands. Each has the same bet.",
        "Some hands win more. An ace with a ten or a picture wins twice the "
        "bet. So do 6, 7 and 8, and any five cards that are not over 21. "
        "Three sevens win three times the bet.",
        "T, before you deal, tells your winnings. They can go below zero. "
        "After 38 cards the deck is shuffled again."]
    KEYS = [("D", "Deal"), ("B", "Bet, then type a number"),
            ("0 to 9", "The bet"), ("Delete", "Clear entry"),
            ("Enter", "Go. It ends a bet, and deals after a hand."),
            ("H", "Hit"), ("S", "Stand"), ("X", "Double"), ("P", "Split"),
            ("T", "Total: what you have won or lost"),
            ("C", "Your cards"), ("U", "The dealer's cards"),
            ("A", "What you can do now")]

    def setup(self):
        self.game = Jackpot(self.seed, self.pace)
        self.total_shown = False

    def questions(self):
        return {pygame.K_c: self.cards_text, pygame.K_u: self.dealer_text,
                pygame.K_a: self.what_to_do}

    def press(self, key):
        g = self.game
        self.total_shown = False
        if g.moving:
            return
        simple = {pygame.K_d: g.deal, pygame.K_b: g.bet_key,
                  pygame.K_h: g.hit, pygame.K_s: g.stand,
                  pygame.K_x: g.double, pygame.K_p: g.split,
                  pygame.K_DELETE: g.clear}
        if key in simple:
            simple[key]()
        elif key in NUMBERS:
            g.digit(NUMBERS[key])
        elif key in ACT:
            {IDLE: g.deal, DONE: g.deal, DEALT: g.bet_key}.get(
                g.state, g.go)()
        elif key == pygame.K_t:
            if g.state in (IDLE, DONE):
                self.total_shown = True
                self.say(self.total_text())
            else:
                g.tell("not now")

    # ---- what happened ---------------------------------------------------
    def refuse(self, text):
        self.app.play("keys", "refused")
        self.say(text)

    def on_not_now(self):
        self.refuse(f"Not now. {self.what_to_do()}")

    def on_cannot_double(self):
        self.refuse("You can only double when your first two cards make 11.")

    def on_cannot_split(self):
        self.refuse("You can only split two cards of the same rank.")

    def on_reshuffled(self):
        self.note("The deck is shuffled.")

    def on_dealt(self):
        self.app.play("arcade", "shuffle")
        self.after = 0.5
        self.note("Two cards each, face down. Press B for your bet.")

    def on_bet(self):
        self.app.play("arcade", "beep")
        self.say("Your bet?")

    def on_typed(self, bet):
        self.app.play("arcade", "typed", bet % 10)
        self.say(str(bet))

    def on_cleared(self):
        self.app.play("arcade", "typed", 0)
        self.say("Clear.")

    def on_opened(self):
        self.app.play("arcade", "bet")
        self.note(f"Bet {self.game.bet}. {self.cards_text()} "
                  f"{self.dealer_text()}")

    def on_card(self, card):
        self.app.play("arcade", "draw_card")
        self.note(f"{card.name}. {self.points_text()}")

    def points_text(self):
        points, soft = worth(self.game.hand)
        return f"{'Soft ' * soft}{points}{', bust' * (points > 21)}."

    def on_split(self):
        self.app.play("arcade", "draw_card")
        self.note(f"Two hands. The first: {hand_text(self.game.hands[0])}")

    def on_second_hand(self):
        self.app.play("arcade", "draw_card")
        self.note(f"The second hand: {hand_text(self.game.hand)}")

    def on_dealer_opens(self, card):
        self.app.play("arcade", "dealer_card")
        self.note(f"The dealer opens the {card.name}. Dealer "
                  f"{total(self.game.dealer)}.")

    def on_dealer_draws(self, card):
        self.app.play("arcade", "dealer_card")
        self.note(f"Dealer: {card.name}, {total(self.game.dealer)}.")

    def on_ended(self, result):
        g = self.game
        if result:
            self.app.play("arcade", "lose" if result < 0 else "win")
        self.after = 0.9 if result else 0.4
        if not any("dealer has" in n or "dealer opens" in n
                   for n in self.notes):
            self.note(f"The dealer has {hand_text(g.dealer)}")
        kinds = {2: "A double payout.", 3: "Three sevens!"}
        for hand, won in zip(g.hands, g.wins):
            if won > 1:
                self.note(kinds[bonus(hand)])
        self.note(f"You win {result}." if result > 0 else
                  f"You lose {-result}." if result else "Nobody wins.")
        if g.won > 0:
            self.note(self.keep(g.won).strip(), log=False)
        self.note("Press D to deal.", log=False)

    # ---- words -----------------------------------------------------------
    def total_text(self):
        won = self.game.won
        return (f"You have won {won}." if won > 0 else
                f"You have lost {-won}." if won else "Total: zero.")

    def cards_text(self):
        g = self.game
        if g.state in (IDLE, DEALT, BET):
            return "Your cards are not open yet."
        many = len(g.hands) > 1
        return " ".join(
            f"Hand {i + 1}{' now' * (i == g.at and g.state == PLAY)}: "
            f"{hand_text(hand)}" if many else f"You have {hand_text(hand)}"
            for i, hand in enumerate(g.hands))

    def dealer_text(self):
        g = self.game
        if g.state in (IDLE, DEALT, BET):
            return "The dealer's cards are face down."
        if not g.shown:
            return f"The dealer shows the {g.dealer[1].name}."
        return f"The dealer has {hand_text(g.dealer)}"

    def what_to_do(self):
        g = self.game
        if g.state == PLAY:
            return ("H hits and S stands." + " X doubles." * g.may_double()
                    + " P splits." * g.may_split())
        return {IDLE: "Press D to deal.", DONE: "Press D to deal, or T for "
                "the total.", DEALT: "Press B for your bet.",
                BET: "Type a bet from 1 to 999 and press Enter.",
                DEALER: "The dealer plays."}[g.state]

    def ready_text(self):
        return f"Jackpot, the blackjack side. {self.what_to_do()}"

    def prompt(self):
        return self.what_to_do()

    def score_line(self):
        g = self.game
        return (f"{total(g.hand)} points" if g.state == PLAY else
                f"Bet {g.typed}" if g.state == BET else "")

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (g.state, g.typed, self.total_shown, g.at,
                tuple(len(h) for h in g.hands), len(g.dealer),
                g.ticks // 25 % 2 if g.flash or g.state == IDLE else 0)

    def slots(self):
        """Eleven places: the dealer on the left, you on the right."""
        g = self.game
        if self.total_shown:
            return number_slots(str(g.won), 11)
        if g.state == IDLE:
            return [None] * 10 + [("0", BLINK)]
        if g.state == BET:
            return number_slots(g.typed or "0", 11)
        if len(g.hands) > 1 and g.state == DONE:     # three totals
            text = [f"{total(hand):>2}" for hand in (g.dealer, *g.hands)]
            line = [None if c == " " else c for c in "   ".join(text)]
            return [(c, BLINK) if g.flash and c else c for c in line][:11]
        opened = g.state != DEALT
        dealer = ["back" if not opened or (i == 0 and not g.shown) else card
                  for i, card in enumerate(g.dealer)]
        mine = [card if opened else "back" for card in g.hand]
        if g.flash == "dealer":
            dealer = [(card, BLINK) for card in dealer]
        elif g.flash == "player":
            mine = [(card, BLINK) for card in mine]
        gap = 11 - len(dealer) - len(mine)
        return [*dealer, *[None] * gap, *mine]

    def draw(self, panel, surface):
        def number(n):
            return str(n), getattr(pygame, f"K_{n}"), IVORY
        panel.pocket(surface, "JACKPOT", self.slots(), (
            (0, 4, "DEALER"), (6, 10, "PLAYER")), (
            (number(7), number(8), number(9), ("DL", pygame.K_d, ORANGE)),
            (number(4), number(5), number(6), ("DB", pygame.K_x, BROWN),
             ("SP", pygame.K_p, BROWN)),
            (number(1), number(2), number(3), ("BT", pygame.K_b, BROWN),
             ("HT", pygame.K_h, BROWN)),
            (number(0), ("T", pygame.K_t, IVORY),
             ("GO", pygame.K_RETURN, ORANGE), ("ST", pygame.K_s, BROWN),
             ("CE", pygame.K_DELETE, IVORY))),
            self.game.ticks // 25 % 2)

    @classmethod
    def learn_items(cls):
        return card_lessons()

    def try_out(self):
        g = self.game
        for _ in range(20):              # until the dealer has to draw
            g.deal()
            g.bet_key()
            g.digit(5)
            g.go()
            g.stand()
            if g.moving:
                return


def card_lessons() -> list[tuple]:
    return [
        ("The cards are shuffled and dealt", "arcade", "shuffle", (), 0),
        ("Your next card", "arcade", "draw_card", (), 0),
        ("The dealer's card", "arcade", "dealer_card", (), 0),
        ("The bet is asked for", "arcade", "beep", (), 0),
        ("The bet is made", "arcade", "bet", (), 0),
        ("You win", "arcade", "win", (), 0),
        ("You lose", "arcade", "lose", (), 0),
        ("Blackjack", "arcade", "blackjack", (), 0),
        ("Bust", "arcade", "bust", (), 0),
        ("Nobody wins, at a table", "arcade", "tie", (), 0),
        ("The stake changes", "keys", "step", (), 0),
        ("No higher or lower stake", "keys", "edge", (), 0),
        ("This cannot be done", "keys", "refused", (), 0)]
