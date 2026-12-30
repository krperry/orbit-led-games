"""Keys, words and sounds of the extended tables. See game.py."""
import pygame

from game import (BET, BETWEEN, DEALER, PLAY, STAKES, Counting, Rules, Table)
from handheld import NUMBERS, card_lessons, hand_text
from classic import total, worth
from players import ACT, OVER, Play
from shell import ON_OFF, plural

DECKS, SOFT, DOUBLE = "Decks", "Dealer hits soft 17", "Double down"
SPLIT, ACES, SURRENDER = "Split pairs", "One card for split aces", "Surrender"
OPTIONS = {
    DECKS: (("1", "2", "4", "6", "8"), "2"), SOFT: (ON_OFF, "off"),
    DOUBLE: (("off", "9 to 11", "any two cards"), "any two cards"),
    SPLIT: (ON_OFF, "on"), ACES: (ON_OFF, "on"), SURRENDER: (ON_OFF, "off")}
CASINO = Rules(6, True, "any two cards", True, True, True)
NAMES = {pygame.K_h: "hit", pygame.K_s: "stand", pygame.K_d: "double",
         pygame.K_p: "split", pygame.K_u: "surrender"}


def tokens(half: int) -> str:
    """Half tokens in words."""
    whole, rest = divmod(abs(half), 2)
    if not rest:
        return plural(whole, "token")
    return f"{whole} and a half tokens" if whole else "half a token"


class PlayTable(Play):
    TOPIC, RECORD = "Blackjack tables", "tokens"
    HINT = ("Up, Down: stake   Enter: deal   H: hit   S: stand   D: double   "
            "P: split   C: cards   V: dealer   T: tokens   F1: help")
    HELP = [
        "Get closer to 21 than the dealer, but not over it. You start with "
        "200 tokens, which are worth nothing outside the game. Up and Down "
        "Arrow choose the stake, and Enter deals.",
        "You see your two cards and the dealer's first one. H hits and S "
        "stands. The dealer draws up to 16 and stands on 17. An equal hand "
        "gives your stake back.",
        "An ace with a ten or a picture as your first two cards is a "
        "blackjack. It pays three tokens for two, and beats any other 21. "
        "The dealer looks for a blackjack before you play.",
        "At the casino table and the custom table there is more. D doubles "
        "the stake for exactly one more card. P splits two cards of the same "
        "rank into two hands, up to four. U surrenders: you give up at once "
        "and lose only half.",
        "A soft hand has an ace that counts 11. A soft 17 can go on without "
        "going over 21. At the casino table the dealer draws on it.",
        "The shoe is shuffled before a round when a quarter of it is left, "
        "or 15 cards. There is no insurance. The game ends when you cannot "
        "pay the lowest stake."]
    KEYS = [("Up and Down Arrow", "Choose the stake"),
            ("Enter", "Deal, or go on after a round"), ("H", "Hit"),
            ("S", "Stand"), ("D", "Double"), ("P", "Split"),
            ("U", "Surrender"), ("C", "Your cards"),
            ("V", "The dealer's cards"), ("T", "Tokens and stake"),
            ("A", "What you can do now"), ("K", "How this session goes"),
            ("L", "The last three rounds, card by card")]

    def setup(self, kind="standard"):
        on = self.app.is_on
        self.kind, c = kind, self.app.chosen
        rules = {"standard": Rules(), "casino": CASINO,
                 "practice": Rules(1, False, "any two cards", True, True,
                                   True, open_dealer=True),
                 "custom": Rules(int(c[DECKS]), on(SOFT), c[DOUBLE],
                                 on(SPLIT), on(ACES), on(SURRENDER))}[kind]
        self.game = Table(rules, self.seed, self.pace)
        self.game.take_events()
        self.drawn = 0
        if kind != "standard":
            self.RECORD = "" if kind == "practice" else kind

    def questions(self):
        return {pygame.K_c: self.cards_text, pygame.K_v: self.dealer_text,
                pygame.K_t: self.tokens_text, pygame.K_a: self.what_to_do,
                pygame.K_k: self.tally_text, pygame.K_l: self.replay_text}

    def press(self, key):
        g = self.game
        if g.moving:
            return
        if g.state == BET:
            if key in (pygame.K_UP, pygame.K_DOWN):
                g.change_stake(1 if key == pygame.K_UP else -1)
            elif key in ACT:
                g.deal()
        elif g.state == BETWEEN:
            if key in ACT:
                g.go_on()
        elif key in NAMES:
            g.act(NAMES[key])

    # ---- what happened ---------------------------------------------------
    def on_shuffled(self):
        self.note("The cards are shuffled.")

    def on_stake(self):
        self.app.play("keys", "step")
        self.say(plural(self.game.stake, "token"))

    def on_edge(self):
        self.app.play("keys", "edge")
        self.say(plural(self.game.stake, "token"))

    def on_bet(self):
        self.say(self.what_to_do())

    def on_refused(self, action):
        self.app.play("keys", "refused")
        self.say(f"You cannot {action} now. {self.what_to_do()}")

    def on_dealt(self):
        self.app.play("arcade", "shuffle")
        self.after = 0.45
        self.note(f"{self.cards_text()} {self.dealer_text()}")

    def on_card(self, card):
        g = self.game
        hand = next(h for h in g.hands if h.cards[-1] is card)
        points, soft = worth(hand.cards)
        self.app.play("arcade", "bust" if points > 21 else "draw_card")
        self.note(f"{card.name}. {'Soft ' * soft}{points}"
                  f"{', bust' * (points > 21)}.")

    def on_doubled(self):
        self.note("Doubled.")

    def on_surrendered(self):
        self.note("You surrender.")

    def on_split(self):
        self.app.play("arcade", "place")
        self.note(self.cards_text())

    def on_next_hand(self):
        g = self.game
        self.note(f"Hand {g.at + 1}: {hand_text(g.hand.cards)}")

    def on_dealer_opens(self, card):
        self.app.play("arcade", "dealer_card")
        self.note(f"The dealer opens the {card.name}, "
                  f"{total(self.game.dealer)}.")

    def on_dealer_draws(self, card):
        points = total(self.game.dealer)
        self.app.play("arcade", "dealer_card")
        self.note(f"Dealer: {card.name}, {points}"
                  f"{', bust' * (points > 21)}.")

    def on_ended(self, change):
        g = self.game
        self.app.play("arcade", "blackjack" if any(
            h.words == "blackjack" for h in g.hands) else
            "win" if change > 0 else "lose" if change else "tie")
        self.after = 0.9
        many = len(g.hands) > 1
        for i, hand in enumerate(g.hands, 1):
            self.note(f"Hand {i}: {hand.words}." if many else
                      f"{hand.words[0].upper()}{hand.words[1:]}.")
        self.note(f"You win {tokens(change)}." if change > 0 else
                  f"You lose {tokens(change)}." if change else "A push.")
        g.tally.history.append(
            f"Round {g.tally.rounds}. {self.dealer_text()} "
            f"{self.cards_text()} " + ("Won " if change >= 0 else "Lost ")
            + tokens(change) + ".")
        best = self.keep(g.tokens // 2) if g.tokens == g.most and (
            change > 0) else ""
        self.note(f"You have {tokens(g.tokens)}.{best}")
        if g.state == OVER:
            self.note(f"That is not enough for a stake of {STAKES[0]}. The "
                      f"game is over after {plural(g.tally.rounds, 'round')}.")
        else:
            self.note("Press Enter to go on.", log=False)

    # ---- words -----------------------------------------------------------
    def cards_text(self):
        g = self.game
        if not g.hands:
            return "No cards are dealt yet."
        return " ".join(
            (f"Hand {i + 1}{' now' * (i == g.at and g.state == PLAY)}: "
             if len(g.hands) > 1 else "You have ") + hand_text(hand.cards)
            for i, hand in enumerate(g.hands))

    def dealer_text(self):
        g = self.game
        if not g.dealer:
            return "The dealer has no cards yet."
        return (f"The dealer has {hand_text(g.dealer)}" if g.shown else
                f"The dealer shows the {g.dealer[0].name}.")

    def tokens_text(self):
        g = self.game
        bets = sum(h.bet for h in g.hands) if g.state in (PLAY, DEALER) else 0
        return (f"You have {tokens(g.tokens)}. " + (
            f"{tokens(bets)} are on the table." if bets else
            f"The stake is {g.stake}."))

    def tally_text(self):
        t = self.game.tally
        return (f"{plural(t.rounds, 'round')}. Won {t.won}, lost {t.lost}, "
                f"pushed {t.pushed}. {plural(t.naturals, 'blackjack')}. The "
                f"most you had: {tokens(self.game.most)}.")

    def replay_text(self):
        return (" ".join(self.game.tally.history[-3:])
                or "No round is over yet.")

    def what_to_do(self):
        g = self.game
        if g.state == BET:
            return (f"The stake is {g.stake} of {tokens(g.tokens)}. Up and "
                    "Down change it, Enter deals.")
        if g.state == BETWEEN:
            return "Press Enter to go on."
        keys = {name: chr(key).upper() for key, name in NAMES.items()}
        return ", ".join(f"{keys[a]}: {a}" for a in g.actions()) + "." \
            if g.state == PLAY else "The dealer plays."

    def ready_text(self):
        r = self.game.rules
        rules = [f"{plural(r.decks, 'deck')}", "the dealer "
                 + ("hits" if r.hit_soft_17 else "stands on") + " soft 17"]
        if r.double != "off":
            rules.append(f"double down on {r.double}")
        rules += ["split"] * r.split + ["surrender"] * r.surrender
        rules += ["the dealer's cards are open"] * r.open_dealer
        return (f"{self.app.line}: {', '.join(rules)}. "
                f"{self.what_to_do()}")

    def prompt(self):
        return "Enter: menu" if self.game.state == OVER else self.what_to_do()

    def score_line(self):
        g = self.game
        return f"{tokens(g.tokens)}   Stake {g.stake}"

    def board_view(self):
        g = self.game
        return (g.state, g.at, tuple(tuple(h.cards) for h in g.hands),
                tuple(g.dealer), g.stake, g.tokens)

    def draw(self, panel, surface):
        g = self.game
        dealer = [card if i == 0 or g.shown else None
                  for i, card in enumerate(g.dealer)]
        panel.table(surface, dealer, total(g.dealer) if g.shown and g.dealer
                    else None, [(h.cards, total(h.cards), h.bet // 2,
                                 i == g.at and g.state == PLAY)
                                for i, h in enumerate(g.hands)], g.actions())

    @classmethod
    def learn_items(cls):
        return card_lessons()

    def try_out(self):
        for _ in range(30):
            self.game.deal()
            self.game.act("stand")
            if self.game.moving:
                return
            self.game.go_on()


class PlayCounting(Play):
    TOPIC = "Count the hand"
    HINT = "0 to 9: the total   Enter: answer   C: cards again   Esc: menu"
    HELP = [
        "Practice adding up. You hear a hand, type what it is worth and "
        "press Enter. An ace counts 11 if that does not go over 21, or else "
        "1. There are ten hands, and some are over 21."]
    KEYS = [("0 to 9", "Type the total"), ("Enter", "Answer"),
            ("C", "The cards again")]

    def setup(self):
        self.game = Counting(self.seed)

    def questions(self):
        return {pygame.K_c: self.what_to_do}

    def press(self, key):
        if key in NUMBERS:
            self.game.digit(NUMBERS[key])
        elif key in ACT:
            self.game.enter()

    def on_typed(self):
        self.app.play("arcade", "typed", 0)
        self.say(self.game.typed)

    def on_answer(self, good, points, soft):
        g = self.game
        self.app.play("arcade", "point" if good else "bad")
        self.note(("Right" if good else "No") + f", {'soft ' * soft}"
                  f"{points}.")
        self.note(f"{g.right} of {g.ROUNDS} were right." if g.state == OVER
                  else self.what_to_do(), log=False)

    def what_to_do(self):
        return names_text(self.game.hand)

    def ready_text(self):
        return (f"Count the hand. Type what it is worth and press Enter. "
                f"{self.what_to_do()}")

    def score_line(self):
        g = self.game
        return f"Hand {g.round} of {g.ROUNDS}. Right: {g.right}. {g.typed}"

    def board_view(self):
        return tuple(self.game.hand), self.game.typed, self.game.state

    def draw(self, panel, surface):
        panel.row(surface, (100, 330, 1000, 160), self.game.hand, wide=110,
                  high=160)

    @classmethod
    def learn_items(cls):
        return [("Right", "arcade", "point", (), 0),
                ("Wrong", "arcade", "bad", (), 0),
                ("A digit", "arcade", "typed", (0,), 0),
                ("A step", "keys", "step", (), 0)]


def names_text(hand):
    return hand_text(hand).split(". ")[0] + "?"
