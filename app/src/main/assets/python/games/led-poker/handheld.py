"""Keys, words and sounds of the original Poker. See classic.py."""
import pygame

from cards import names
from classic import (BET, DONE, DRAW, DRAWING, IDLE, THINK, WAIT, Dealer)
from hands import name, suit_words, value
from players import ACT, Play
from shell import plural
from vfd import BLINK, BROWN, IVORY, ORANGE, number_slots

NUMBERS = {getattr(pygame, f"K_{pad}{n}"): n for n in range(10)
           for pad in ("", "KP")}
del NUMBERS[pygame.K_KP0]                # screen readers use it


class PlayDealer(Play):
    TOPIC, RECORD = "The original poker", "original"
    HINT = ("D: deal   1 to 5: change cards   Enter: go   B, number, Enter: "
            "bet   A: call   T: total   C: cards   F1: help")
    HELP = [
        "This plays Entex's Electronic Poker of 1979: five-card draw against "
        "the machine, which is the dealer. Press D to deal. You see your "
        "five cards. The dealer's stay face down.",
        "Your cards have the numbers 5, 4, 3, 2, 1 from left to right, as on "
        "the machine. Press the numbers of the cards that you do not want, "
        "then Enter, which is the key GO. Press only Enter to keep all.",
        "Then come up to three bets. Press B, type a bet from 1 to 9999 and "
        "press Enter. The first bet also puts in an ante of 1. After your "
        "first bet two cards of the dealer open, and after the second bet "
        "one more. After the third, the better hand wins.",
        "The dealer may fold, match your bet, or double it. If he doubles, "
        "you must match him: press B, then Enter. If you bet less, you lose, "
        "even with the better hand. He may be bluffing!",
        "A is the key CALL. It ends the hand: the cards are compared for "
        "what is in the pot. If you owe the dealer a match, it is a fold. "
        "Before the first bet it costs nothing.",
        f"If two hands are equal, the suits decide: {suit_words()}, from the "
        "highest to the lowest. T tells what you have won or lost. Over "
        "100,000 the machine goes back to zero."]
    KEYS = [("D", "Deal"), ("1 to 5", "Choose a card to change, or keep it "
                            "after all"),
            ("Enter", "Go. It ends a draw or a bet."),
            ("B", "Bet, then type a number"), ("0 to 9", "The bet"),
            ("Delete", "Clear entry"), ("A", "Call: end the hand"),
            ("X", "All clear: back to zero"),
            ("T", "Total: what you have won or lost"),
            ("C", "Your cards"), ("V", "What your hand is worth"),
            ("U", "The dealer's open cards"), ("S", "The bets")]

    def setup(self):
        self.game = Dealer(self.seed, self.pace)
        self.total_shown = False

    def questions(self):
        return {pygame.K_c: self.cards_text, pygame.K_u: self.dealer_text,
                pygame.K_s: self.bets_text, pygame.K_v: self.worth_text}

    def press(self, key):
        g = self.game
        self.total_shown = False
        if g.moving:
            return
        if key == pygame.K_d:
            g.deal()
        elif key == pygame.K_b:
            g.bet_key()
        elif key == pygame.K_a:
            g.call()
        elif key == pygame.K_DELETE:
            g.clear()
        elif key in NUMBERS:
            g.digit(NUMBERS[key])
        elif key in ACT:
            {IDLE: g.deal, DONE: g.deal, WAIT: g.bet_key}.get(
                g.state, g.go)()
        elif key == pygame.K_t:
            self.total_shown = g.state in (IDLE, DONE)
            self.say(self.total_text())
        elif key == pygame.K_x and g.state in (IDLE, DONE):
            g.won, g.state = 0, IDLE
            self.app.play("arcade", "beep")
            self.say("All clear.")

    # ---- what happened ---------------------------------------------------
    def on_not_now(self):
        self.app.play("keys", "refused")
        self.say(f"Not now. {self.what_to_do()}")

    def on_dealt(self):
        self.app.play("arcade", "shuffle")
        self.after = 0.45
        self.note(f"{self.cards_text()} Which do you change?")

    def on_chosen(self, place, on):
        self.app.play("arcade", "typed", place if on else 0)
        card = self.game.you[5 - place]
        self.say(f"{place}, {card.name}: {'change' if on else 'keep'}.")

    def on_typed(self, bet):
        self.app.play("arcade", "typed", bet % 10)
        self.say(str(bet))

    def on_cleared(self):
        self.app.play("arcade", "typed", 0)
        self.say("Clear.")

    def on_drew(self, new):
        self.app.play("arcade", "draw_card")
        self.note(f"You get {names(new)}. {self.worth_text()}" if new else
                  "You keep all.")

    def on_dealer_drew(self, count):
        self.app.play("arcade", "dealer_card")
        self.note(f"The dealer changes {count or 'no'} "
                  f"card{'' if count == 1 else 's'}. {self.what_to_do()}")

    def on_bet(self, owed):
        self.app.play("arcade", "beep")
        self.say(f"Your bet? You must match {owed}." if owed
                 else "Your bet?")

    def on_you_bet(self, amount):
        self.app.play("arcade", "bet")
        self.note(f"You bet {amount}.")

    def opened(self):
        cards = self.game.his[:self.game.open_cards]
        return f"He opens {names(cards if len(cards) == 2 else cards[2:])}."

    def on_dealer_matches(self, amount):
        self.app.play("arcade", "matched")
        self.note(f"The dealer matches. {self.opened()}")

    def on_dealer_doubles(self, amount):
        self.app.play("arcade", "raised")
        self.note(f"The dealer doubles! You must match {amount}. "
                  f"{self.opened()}")

    def on_ended(self, winner, gain):
        g = self.game
        if winner:
            self.app.play("arcade", "win" if winner == "player" else "lose")
        self.after = 0.9 if winner else 0.3
        if g.folded:
            self.note("The dealer folds.")
        else:
            self.note(f"The dealer has {names(g.his)}: "
                      f"{name(value(g.his))}. You have "
                      f"{name(value(g.you))}.")
        if g.bluffed:
            self.note("You did not match the dealer's bet, so you lose.")
        self.note(f"You win {gain}." if gain > 0 else
                  f"You lose {-gain}." if gain else "Nothing was bet.")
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
        return " ".join(
            f"{5 - i}, {card.name}{' to change' * (5 - i in g.chosen)}."
            for i, card in enumerate(g.you)) or "No cards yet."

    def worth_text(self):
        return (f"You have {name(value(self.game.you))}." if self.game.you
                else "No cards yet.")

    def dealer_text(self):
        g = self.game
        shown = g.his[:g.open_cards]
        return (f"The dealer shows {names(shown)}." if shown else
                "The dealer's cards are face down.")

    def bets_text(self):
        g = self.game
        return (f"You have put in {g.mine}, the dealer {g.theirs}."
                + (f" You must match {g.owed}." if g.owed else "")
                + f" {plural(3 - g.round, 'bet')} to come."
                * (g.state in (WAIT, BET)))

    def what_to_do(self):
        g = self.game
        return {
            IDLE: "Press D to deal.", DONE: "Press D to deal, or T for the "
            "total.", DRAW: "Choose cards to change with 1 to 5, then press "
            "Enter.", WAIT: "Press B to bet, or A to call." if not g.owed
            else f"Press B and Enter to match {g.owed}, or A to fold.",
            BET: "Type your bet and press Enter.",
            DRAWING: "The dealer draws.", THINK: "The dealer thinks."
            }[g.state]

    def ready_text(self):
        return f"Electronic Poker. {self.what_to_do()}"

    def prompt(self): return self.what_to_do()

    def score_line(self):
        g = self.game
        return f"In the pot: {g.mine + g.theirs}" if g.mine else ""

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        moving = g.chosen or g.state in (IDLE, DRAWING, DONE)
        return (g.state, g.typed, tuple(sorted(g.chosen)), tuple(g.you),
                g.open_cards, self.total_shown,
                g.ticks // 25 % 2 if moving else 0)

    def slots(self):
        g = self.game
        if self.total_shown:
            return number_slots(str(g.won), 11)
        if g.state == IDLE:
            return [None] * 10 + [("0", BLINK)]
        if g.state == BET:
            owed = number_slots(str(g.owed), 5) if g.owed else [None] * 5
            return [*owed, "=" if g.owed else None,
                    *number_slots(g.typed or "0", 5)]
        his = [card if i < g.open_cards else "back"
               for i, card in enumerate(g.his)]
        if g.state == DRAWING:
            his = [("back", BLINK)] * 5
        mine = [(card, BLINK) if 5 - i in g.chosen else card
                for i, card in enumerate(g.you)]
        if g.winner == "player":
            mine = [(card, BLINK) for card in mine]
        elif g.winner == "dealer":
            his = [(card, BLINK) for card in his]
        return [*his, None, *mine]

    def draw(self, panel, surface):
        def number(n):
            return str(n), getattr(pygame, f"K_{n}"), IVORY
        panel.pocket(surface, "ELECTRONIC POKER", self.slots(), (
            (0, 4, "DEALER"), *((10 - n, 10 - n, str(n + 1))
                                for n in range(5))), (
            (number(7), number(8), number(9), ("DL", pygame.K_d, ORANGE)),
            (number(4), number(5), number(6), ("BT", pygame.K_b, BROWN)),
            (number(1), number(2), number(3), ("CA", pygame.K_a, BROWN),
             ("CE", pygame.K_DELETE, IVORY)),
            (number(0), ("GO", pygame.K_RETURN, ORANGE),
             ("T", pygame.K_t, IVORY), ("AC", pygame.K_x, IVORY))),
            self.game.ticks // 25 % 2)

    @classmethod
    def learn_items(cls):
        return [
            ("The cards are shuffled and dealt", "arcade", "shuffle", (), 0),
            ("Your new cards", "arcade", "draw_card", (), 0),
            ("The dealer's new cards", "arcade", "dealer_card", (), 0),
            ("The bet is asked for", "arcade", "beep", (), 0),
            ("You bet", "arcade", "bet", (), 0),
            ("The dealer matches", "arcade", "matched", (), 0),
            ("The dealer doubles", "arcade", "raised", (), 0),
            ("You win", "arcade", "win", (), 0),
            ("You lose", "arcade", "lose", (), 0),
            ("This cannot be done now", "keys", "refused", (), 0)]

    def try_out(self):
        self.game.deal()
        self.game.go()
