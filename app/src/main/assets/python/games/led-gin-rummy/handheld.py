"""Keys, words and sounds of the original Jackpot. See classic.py."""
import pygame

from cards import names
from classic import (ANSWER, CLOSED, DEALER, DONE, IDLE, KNOCK, MOST_TURNS,
                     TURN, JackpotGin)
from melds import melds_text, points
from players import ACT, Play
from vfd import BLINK, BROWN, IVORY, ORANGE, number_slots

NUMBERS = {getattr(pygame, f"K_{pad}{n}"): n for n in range(10)
           for pad in ("", "KP")}
del NUMBERS[pygame.K_KP0]                # screen readers use it


class PlayJackpot(Play):
    TOPIC, RECORD = "The original gin rummy", "original"
    HINT = ("D: deal, draw   S: show cards   0 to 9, C: change, discard   "
            "K: knock   M: meld   H: hand   T: total   F1: help")
    HELP = [
        "This plays the gin rummy of Entex's Jackpot of 1980. Collect sets "
        "of three or four cards of one rank, and runs of three or more in "
        "one suit. The other cards are your unmatched cards. Pictures count "
        "10 and an ace 1.",
        "Press D to deal, then S to show your cards. They are in the places "
        "10 to 1, from left to right. The number key 0 is place 10. The "
        "upcard is at the right end, in place 0.",
        "If you want the upcard, press the number of a card you do not want, "
        "then C. The two change places, and your card is thrown away. If you "
        "do not want it, D draws a card from the stock into place 0 "
        "instead.",
        "C without a number throws away the card in place 0. Two numbers and "
        "C change two of your cards with each other, as often as you like. "
        "Delete clears what you have pressed.",
        "If your unmatched cards make 10 or less, you can knock. Press K. "
        "For each set or run, press its numbers and then M. The first 0 is "
        "place 10, the second is place 0. At last press the number of the "
        "card you throw away, and C. If all cards are matched, that is gin.",
        "If the dealer knocks, his cards are shown. Press S for yours, then "
        "meld with numbers and M, and press C. The machine lays your other "
        "cards on his sets by itself.",
        "The lower hand wins the difference. Gin brings 25 more, and so does "
        "beating the one who knocked. After 15 turns nobody wins. A game "
        "goes to 100 points. The winner gets 100 more, 200 if the other has "
        "nothing, and each hand won is worth 25."]
    KEYS = [("D", "Deal, or draw from the stock"),
            ("S", "Show your cards"), ("0 to 9", "Choose a place"),
            ("C or Enter", "Change, or discard"), ("K", "Knock"),
            ("M", "Meld the chosen cards"), ("Delete", "Clear entry"),
            ("T", "Total: hands and points"), ("H", "Your cards"),
            ("U", "The card in place 0"), ("V", "What you have chosen")]

    def setup(self):
        self.game = JackpotGin(self.seed, self.pace)
        self.total_shown = False

    def questions(self):
        return {pygame.K_h: self.cards_text, pygame.K_u: self.up_text,
                pygame.K_v: self.picked_text, pygame.K_t: self.total_text}

    def press(self, key):
        g = self.game
        self.total_shown = False
        if g.moving:
            return
        if key == pygame.K_d:
            (g.draw if g.state == TURN else g.deal)()
        elif key == pygame.K_s:
            self.show()
        elif key in NUMBERS:
            g.digit(NUMBERS[key])
        elif key == pygame.K_c or key in ACT:
            if key in ACT and g.state in (IDLE, DONE):
                g.deal()
            elif key in ACT and g.state == CLOSED:
                self.show()
            else:
                g.change()
        elif key == pygame.K_k:
            g.knock()
        elif key == pygame.K_m:
            g.meld()
        elif key == pygame.K_DELETE:
            g.clear()

    def show(self):
        if self.game.state == ANSWER:
            self.say(self.cards_text())
        else:
            self.game.display()

    # ---- what happened ---------------------------------------------------
    def refuse(self, text):
        self.app.play("keys", "refused")
        self.say(text)

    def on_not_now(self):
        self.refuse(f"Not now. {self.what_to_do()}")

    def on_too_many(self):
        self.refuse("Choose one card to discard, or two to change places.")

    def on_no_meld(self):
        self.refuse("Those cards are no set and no run.")

    def on_empty(self, place):
        self.refuse(f"Place {place} has no card, or is chosen already.")

    def on_dealt(self):
        self.app.play("arcade", "shuffle")
        self.after = 0.45
        self.note(f"{self.up_text()} Press S to show your cards.")

    def on_opened(self):
        g = self.game
        self.app.play("arcade", "beep")
        self.note((f"{self.cards_text()} " if g.turn == 1 else "")
                  + f"Turn {g.turn}. {self.up_text()}")

    def on_picked(self, place):
        self.app.play("arcade", "picked", place)
        self.say(f"{place}, {self.game.places[place].name}")

    def on_cleared(self):
        self.app.play("arcade", "picked", 0)
        self.say("Clear.")

    def on_drew(self, card):
        self.app.play("arcade", "draw_card")
        self.note(f"You draw the {card.name}.", log=False)

    def on_changed(self, a, b):
        self.app.play("arcade", "changed")
        g = self.game
        self.say(f"{a} is the {g.places[a].name}, {b} the "
                 f"{g.places[b].name}.")

    def on_discarded(self, card):
        self.app.play("arcade", "place")
        self.note(f"You discard the {card.name}.")

    def on_knocking(self):
        self.app.play("arcade", "knock")
        self.say("You knock. Choose a set or a run, then press M.")

    def on_too_much(self, left):
        self.note(f"Your unmatched cards make {left}, which is too much to "
                  "knock.")

    def on_melded(self, cards):
        self.app.play("arcade", "melded")
        left = points(self.game.places.values())
        self.note(f"{melds_text([cards])}. "[0].upper()
                  + f"{melds_text([cards])}. "[1:]
                  + f"The other cards make {left}.")

    def on_dealer_played(self, takes, throw):
        self.app.play("arcade", "dealer_card")
        self.note(("The dealer takes your card" if takes else
                   "The dealer draws") + f" and discards the {throw.name}.")
        if self.game.state == CLOSED:
            self.note("Press S to show your cards.", log=False)

    def on_dealer_knocks(self, takes, throw):
        g = self.game
        self.app.play("arcade", "gin" if not g.his_left else "knock")
        self.after = 0.6
        left = g.his.difference(*g.his_melds)
        self.note(f"The dealer {'knocks' if left else 'has gin'}. He has "
                  f"{melds_text(g.his_melds)}"
                  + (f", and {names(left)}, {g.his_left}" if left else "")
                  + ". Meld your sets, then press C.")

    def on_ended(self, who, won, why):
        g = self.game
        self.app.play("arcade", {"": "tie", "dealer": "lose"}.get(
            who, "gin" if why == "gin" else "win"))
        self.after = 0.9
        if why == "turns":
            self.note(f"{MOST_TURNS} turns are over. Nobody wins.")
        else:
            left = g.his.difference(*g.his_melds) - (
                g.laid if g.gone and who != "" else set())
            self.note(f"The dealer has {melds_text(g.his_melds)}, and "
                      f"{names(left) if left else 'nothing'} left.")
            self.note({"gin": "Gin!", "undercut": "An undercut!"}.get(
                why, ""), log=False)
            self.note(("You win" if who == "player" else "The dealer wins")
                      + f" {won}.")
        self.note("Press D to deal.", log=False)

    def on_game_over(self, who, difference, shutout):
        self.app.play("arcade", "win" if who == "player" else "lose")
        self.notes.pop()                 # deal comes last
        self.note("A shutout!" * shutout, log=False)
        best = self.keep(difference) if who == "player" else ""
        self.note(("You win the game" if who == "player" else
                   "The dealer wins the game")
                  + f" by {difference} points.{best}")
        self.note("Press D for a new game.", log=False)

    # ---- words -----------------------------------------------------------
    def cards_text(self):
        g = self.game
        if g.state in (IDLE, CLOSED):
            return ("The cards are face down. Press S." if g.places
                    else "No cards yet.")
        return " ".join(f"{n}, {g.places[n].name}."
                        for n in range(10, 0, -1) if n in g.places)

    def up_text(self):
        g = self.game
        if 0 not in g.places:
            return "Place 0 is empty."
        mine = g.drawn and g.state in (TURN, KNOCK)
        return (("You drew" if mine else "The upcard is")
                + f" the {g.places[0].name}.")

    def picked_text(self):
        g = self.game
        return (f"Chosen: {', '.join(map(str, g.picked)) or 'nothing'}. "
                f"Melds: {melds_text(g.melds)}.")

    def total_text(self):
        g = self.game
        self.total_shown = g.state in (IDLE, DONE)
        return (f"You: {g.you.hands} hands, {g.you.points} points. Dealer: "
                f"{g.dealer.hands} hands, {g.dealer.points} points.")

    def what_to_do(self):
        return {
            IDLE: "Press D to deal.", DONE: "Press D to deal, or T for the "
            "total.", CLOSED: "Press S to show your cards.",
            TURN: "Choose a card with its number and press C to throw it "
            "away. D draws from the stock. K knocks.",
            KNOCK: "Choose the cards of a set or run and press M. At last "
            "choose one card to throw away and press C.",
            ANSWER: "Choose the cards of a set or run and press M. Then "
            "press C.", DEALER: "The dealer plays."}[self.game.state]

    def ready_text(self):
        return f"Jackpot, the gin rummy side. {self.what_to_do()}"

    def prompt(self):
        return {KNOCK: "Meld with M, then discard with C",
                ANSWER: "Meld with M, then press C",
                TURN: "Number, C: discard   D: draw   K: knock"}.get(
                    self.game.state, self.what_to_do())

    def score_line(self):
        g = self.game
        return f"Turn {g.turn} of {MOST_TURNS}" if g.turn else ""

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (g.state, tuple(sorted(g.places.items())), tuple(g.picked),
                self.total_shown, g.ticks // 25 % 2 if g.picked
                or g.state in (IDLE, DEALER, DONE) else 0)

    def slots(self):
        """Eleven places: 10 to 1, and place 0 at the right end."""
        g = self.game
        if self.total_shown:
            return [*number_slots(str(g.dealer.hands), 2),
                    *number_slots(str(g.dealer.points), 3), None,
                    *number_slots(str(g.you.hands), 2),
                    *number_slots(str(g.you.points), 3)]
        if g.state == IDLE:
            return [None] * 10 + [("0", BLINK)]
        if g.state == DEALER:            # the turn, while the cards flash
            return [("back", BLINK)] * 8 + number_slots(str(g.turn), 3)
        if g.state == DONE and g.his_melds:
            his = [c for m in g.his_melds for c in sorted(m)]
            his += sorted(g.his - set(his))
            return (his + [None] * 11)[:11]
        found = []
        for n in range(10, -1, -1):
            card = g.places.get(n)
            if card is None:
                found.append(None)
            elif g.state == CLOSED and n:
                found.append("back")
            else:
                found.append((card, BLINK) if n in g.picked else card)
        return found

    def draw(self, panel, surface):
        def number(n):
            return str(n), getattr(pygame, f"K_{n}"), IVORY
        panel.pocket(surface, "JACKPOT", self.slots(), [
            (10 - n, 10 - n, str(n)) for n in range(11)], (
            (number(7), number(8), number(9), ("DL", pygame.K_d, ORANGE)),
            (number(4), number(5), number(6), ("KN", pygame.K_k, BROWN),
             ("DB", None, BROWN)),
            (number(1), number(2), number(3), ("DS", pygame.K_s, BROWN),
             ("DR", pygame.K_d, BROWN)),
            (("10/0", pygame.K_0, IVORY), ("T", pygame.K_t, IVORY),
             ("MD", pygame.K_m, ORANGE), ("CH", pygame.K_c, BROWN),
             ("CE", pygame.K_DELETE, IVORY))),
            self.game.ticks // 25 % 2)

    @classmethod
    def learn_items(cls):
        return [(f"Place {n} is chosen", "arcade", "picked", (n,), 0)
                for n in (0, 5, 10)] + [
            ("Your cards are shown", "arcade", "beep", (), 0),
            ("Two cards change places", "arcade", "changed", (), 0),
            ("This cannot be done now", "keys", "refused", (), 0),
            *lessons()]

    def try_out(self):
        self.game.deal()
        self.game.display()
        self.game.change()


def lessons() -> list[tuple]:
    return [
        ("The cards are dealt", "arcade", "shuffle", (), 0),
        ("You draw a card", "arcade", "draw_card", (), 0),
        ("The other player plays", "arcade", "dealer_card", (), 0),
        ("A card is discarded", "arcade", "place", (), 0),
        ("A knock", "arcade", "knock", (), 0),
        ("Cards are melded", "arcade", "melded", (), 0),
        ("Gin", "arcade", "gin", (), 0),
        ("You win", "arcade", "win", (), 0),
        ("You lose", "arcade", "lose", (), 0),
        ("Nobody wins", "arcade", "tie", (), 0)]
