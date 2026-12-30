"""Keys, words and sounds of War, of War of Wits, and the drill."""
import random

import pygame

from cards import Card, names, rank_name
from game import CHOOSE, READY, WARRING, War, Wits
from players import ACT, OVER, Play, Turns
from shell import plural

PLAYERS, DOWN, DECK, LIMIT = ("Players", "Cards face down in a war",
                              "Cards in the deck", "Battles at most")
OPTIONS = {PLAYERS: (("2", "3", "4"), "2"), DOWN: (("1", "2", "3"), "1"),
           DECK: (("52", "32"), "52"),
           LIMIT: (("no limit", "50", "100"), "100")}
PEOPLE = ("You", "Ada", "Bruno", "Clara")


class PlayWar(Play):
    TOPIC, RECORD, LESS = "War", "war", True
    HINT = ("Enter: next battle   A: by itself, on or off   J: ten battles "
            "  T: table   S: cards   R: again   F1: help")
    HELP = [
        "Each player gets the same number of cards, face down. Nobody "
        "chooses anything: the cards decide.",
        "Press Enter for a battle. All players turn up their top card, and "
        "the highest rank takes all of them. Aces are the highest.",
        "If the highest cards are equal, there is war. Press Enter again: "
        "those players lay one card face down and one face up, and the "
        "higher new card takes everything. It can come to war again.",
        "A player who has too few cards for a war lays all of them, and the "
        "last one counts. A player with none left loses the war.",
        "The cards you win go under your pile. Who has all cards wins. If "
        "the same cards come back in the same order, the game would never "
        "end, so it is a draw.",
        "A plays by itself until you press A or Enter. J plays ten battles "
        "at once and tells what happened. T tells the table, and S how many "
        "cards everybody has.",
        "You hear each card as a beep, yours first. The higher the card, "
        "the higher the beep."]
    KEYS = [("Enter or Space", "The next battle, or go on with a war"),
            ("A", "Play by itself, on or off"), ("J", "Ten battles at once"),
            ("T", "The cards on the table"), ("S", "Who has how many cards")]

    def setup(self):
        chosen = self.app.chosen
        if self.app.game_type == "classic":
            self.game = War(seed=self.seed, pace=self.pace)
        else:
            limit = chosen[LIMIT]
            self.game = War(
                PEOPLE[:int(chosen[PLAYERS])], self.seed, self.pace,
                int(chosen[DOWN]), 7 if chosen[DECK] == "32" else 2,
                0 if limit == "no limit" else int(limit))
            self.RECORD = ""
        self.quick = False               # while J plays ten battles

    @property
    def pace(self):
        """Time to hear the words of a battle."""
        return super().pace * 3

    def questions(self):
        return {pygame.K_t: self.table_text, pygame.K_s: self.score_text}

    def press(self, key):
        g = self.game
        if g.auto and key in (*ACT, pygame.K_a, pygame.K_j):
            g.set_auto(False)
            self.app.play("keys", "unmark")
            self.say("Stopped. Enter goes on.")
        elif key in ACT:
            self.app.be_quiet()
            g.next()
        elif key == pygame.K_a:
            g.set_auto(True)
            self.app.play("keys", "mark")
            self.say("It plays by itself. A stops it.")
        elif key == pygame.K_j:
            self.jump()

    def jump(self):
        g = self.game
        before, wars, self.quick = g.battles, g.wars, True
        while g.state == WARRING or (g.state == READY
                                     and g.battles < before + 10):
            g.next()
        events, g.events = g.events, []
        over = [e for e in events if e[0] in ("out", "game over")]
        self.app.play("arcade", "shuffle")
        self.note(f"{plural(g.battles - before, 'battle')} with "
                  f"{plural(g.wars - wars, 'war')}. {self.score_text()}")
        self.quick = False
        for kind, *details in over:
            getattr(self, "on_" + kind.replace(" ", "_"))(*details)

    # ---- what happened ---------------------------------------------------
    def who(self, seat, you, they):
        name = self.game.names[seat]
        return f"{name} {you if name == 'You' else they}"

    def on_dealt(self, count):
        self.app.play("arcade", "shuffle")
        self.after = 0.45
        self.note(f"{plural(count, 'card')} each. Press Enter for the first "
                  "battle.", log=False)

    def on_laid(self, depth):
        most = max(len(p.down) for p in self.game.table)
        if most:
            self.app.play("keys", "face_down", self.game.down)

    def on_no_cards(self, seat):
        self.note(f"{self.who(seat, 'have', 'has')} no cards for the war.")

    def on_shown(self, cards):
        g = self.game
        self.app.play("arcade", "battle",
                      tuple(c.rank for c in cards.values()))
        self.after = 0.15 + 0.18 * len(cards)
        self.note(", ".join(f"{g.names[s]} {rank_name(c.rank)}"
                            for s, c in cards.items()) + ".",
                  short=", ".join(rank_name(c.rank)
                                  for c in cards.values()) + ".")

    def on_war(self, fighting, depth):
        self.app.play("keys", "war", depth)
        self.after = 0.9
        words = "War!" if depth == 1 else f"War again, number {depth}!"
        if len(self.game.names) > 2:
            words += " " + " and ".join(self.game.names[s]
                                        for s in fighting) + "."
        self.note(words)

    def on_captured(self, winner, count, depth):
        self.app.play("keys", "big_capture" if depth else "captured",
                      winner == 0)
        self.note(f"{self.who(winner, 'take', 'takes')} {count}.")

    def on_taken_back(self):
        self.note("Nobody has a card left for this war. All take their "
                  "cards back.")

    def on_out(self, seat):
        self.note(f"{self.who(seat, 'have', 'has')} no cards left.")

    def on_game_over(self, winner, why):
        g = self.game
        self.app.play("arcade", "tie" if winner is None else
                      "win" if winner == 0 else "lose")
        self.after = 0.9
        best = self.keep(g.battles) if winner == 0 else ""
        reason = {"limit": f"{g.battles} battles are over. ",
                  "": ""}.get(why, f"{why[:1].upper()}{why[1:]}. ")
        self.note(reason + (
            "Nobody wins" if winner is None else self.who(
                winner, "win", "wins")) + f" after {g.battles} battles with "
            f"{plural(g.wars, 'war')}. The longest war had "
            f"{plural(g.longest, 'round')}.{best}")

    def tell_notes(self):
        """In a game by itself, each battle is told at once."""
        if self.notes and self.game.auto:
            text, self.notes = " ".join(self.notes), []
            self.app.announce(self.after, text, needed=True)
            self.app.message, self.after = text, 0.3
        else:
            super().tell_notes()

    # ---- words -----------------------------------------------------------
    def table_text(self):
        """Cards that lie face down are only counted."""
        g, words = self.game, []
        for name, pile in zip(g.names, g.table):
            if pile.up:
                text = f"{name}: {names(pile.up)}"
                if pile.down:
                    text += f", and {len(pile.down)} face down"
                words.append(text + ".")
        return " ".join(words) or "No cards are on the table yet."

    def score_text(self):
        g = self.game
        return " ".join(f"{self.who(s, 'have', 'has')} {len(h)}."
                        for s, h in enumerate(g.hands))

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.auto:
            return "It plays by itself. A stops it."
        return ("War! Press Enter for the next cards." if g.state == WARRING
                else "Press Enter for the next battle.")

    prompt = what_to_do

    def ready_text(self): return f"{self.app.line}."

    def score_line(self):
        g = self.game
        return "   ".join(f"{n} {len(h)}" for n, h in zip(
            g.names, g.hands)) + f"   Battle {g.battles}"

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return g.battles, g.depth, g.state, g.auto, self.app.message

    def draw(self, panel, surface):
        g = self.game
        panel.war(surface, [(n, len(h), p.up, len(p.down)) for n, h, p in
                            zip(g.names, g.hands, g.table)],
                  g.state == WARRING)

    @classmethod
    def learn_items(cls):
        return [
            ("A two is turned up", "arcade", "rank", (2,), 0),
            ("An eight is turned up", "arcade", "rank", (8,), 0),
            ("An ace is turned up", "arcade", "rank", (14,), 0),
            ("War", "keys", "war", (1,), 0),
            ("Another war right after it", "keys", "war", (2,), 0),
            ("A card is laid face down", "keys", "face_down", (1,), 0),
            ("You take the cards", "keys", "captured", (True,), 0),
            ("You lose the cards", "keys", "captured", (False,), 0),
            ("You win a war", "keys", "big_capture", (True,), 0),
            ("You lose a war", "keys", "big_capture", (False,), 0),
            ("The cards are shuffled", "arcade", "shuffle", (), 0),
            ("You win the game", "arcade", "win", (), 0),
            ("You lose the game", "arcade", "lose", (), 0),
            ("Nobody wins", "arcade", "tie", (), 0)]

    def try_out(self):
        self.game.next()
        self.game.set_auto(True)


def prize_name(value: int) -> str:
    return rank_name(value if value > 1 else 14)


class PlayWits(Play):
    TOPIC, RECORD = "War of Wits", "wits"
    HINT = ("Arrows: your cards   Enter: bid   P: prize   H: your cards   "
            "O: other cards   S: score   F1: help")
    HELP = [
        "This is war with thinking. You and the computer each have thirteen "
        "cards, from ace to king. Here an ace is only 1.",
        "A prize is turned up, worth 1 for an ace to 13 for a king. Go to "
        "a card with Left and Right Arrow, and press Enter to bid it. The "
        "computer bids at the same time and does not know your card.",
        "The higher card wins the prize. After equal cards the prize stays, "
        "and the next battle is for both. Each card can be bid only once.",
        "After 13 battles, most points win. H reads your cards, O the "
        "computer's cards, P the prize and what is still to come."]
    KEYS = [("Left and Right Arrow", "Go through your cards"),
            ("Enter or Space", "Bid this card"), ("P", "The prize"),
            ("H", "Your cards"), ("O", "The computer's cards"),
            ("S", "Score")]

    def setup(self):
        self.game = Wits(self.seed, self.level, self.pace)
        self.at = 6

    def questions(self):
        g = self.game
        return {pygame.K_p: self.prize_text, pygame.K_s: self.score_text,
                pygame.K_h: lambda: "You have " + self.cards(g.hands[0]),
                pygame.K_o: lambda: "The computer has " + self.cards(
                    g.hands[1])}

    @staticmethod
    def cards(hand):
        return (", ".join(map(prize_name, hand)) or "no cards") + "."

    def press(self, key):
        g = self.game
        hand = g.hands[0]
        if key in ACT:
            g.bid(hand[self.at])
            self.at = max(0, min(self.at, len(g.hands[0]) - 1))
        elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_HOME,
                     pygame.K_END):
            old = self.at
            self.at = {pygame.K_HOME: 0, pygame.K_END: len(hand) - 1,
                       pygame.K_LEFT: max(0, old - 1)}.get(
                           key, min(len(hand) - 1, old + 1))
            self.app.play("keys", "edge" if self.at == old else "step")
            self.say(prize_name(hand[self.at]))

    def on_prize(self, stake):
        self.note(self.prize_text(False), log=False)

    def on_bids(self, mine, its, winner, worth):
        self.app.play("arcade", "battle", (max(2, mine), max(2, its)))
        self.app.play("keys", *(("war", 1) if winner is None else
                                ("captured", winner == 0)))
        self.after = 0.6
        self.note(f"You {prize_name(mine)}, computer {prize_name(its)}. " + (
            "Equal, so the prize stays." if winner is None else
            f"{('You win', 'The computer wins')[winner]} {worth}."))

    def on_game_over(self, mine, its):
        self.app.play("arcade", "win" if mine > its else "lose"
                      if its > mine else "tie")
        self.after = 0.9
        best = self.keep(mine) if mine > its else ""
        self.note((f"You win, {mine} to {its}." if mine > its else
                   f"The computer wins, {its} to {mine}." if its > mine
                   else f"Nobody wins, with {mine} each.") + best)

    def prize_text(self, more=True):
        g = self.game
        if g.state == OVER:
            return "All prizes are gone."
        one = " and ".join(map(prize_name, g.stake))
        many = "Prizes" if len(g.stake) > 1 else "Prize"
        text = f"Battle {g.round}. {many}: {one}."
        return text + (" Still to come: " + self.cards(sorted(g.prizes))
                       if more else "")

    def score_text(self):
        return "You have {}. The computer has {}.".format(*self.game.points)

    def what_to_do(self):
        return (self.prize_text(False) + " Choose a card and press Enter."
                if self.game.state == CHOOSE else "Press Enter for the menu.")

    def ready_text(self): return "War of Wits."

    def prompt(self):
        if self.game.state == OVER:
            return "Press Enter for the menu"
        return f"Bid the {prize_name(self.game.hands[0][self.at])}? Enter"

    def score_line(self):
        g = self.game
        return f"You {g.points[0]}   Computer {g.points[1]}   " \
               f"Battle {g.round} of 13"

    def board_view(self):
        return self.game.round, self.game.state, self.at, self.app.message

    def draw(self, panel, surface):
        g = self.game

        def row(hand, suit):
            return [Card(n if n > 1 else 14, suit) for n in hand]
        panel.row(surface, (70, 150, 1060, 100), row(g.hands[1], "C"),
                  wide=70, high=100)
        panel.text(surface, "PRIZE", (240, 296), 22)
        panel.row(surface, (90, 316, 300, 140), row(g.stake, "D"), wide=94,
                  high=140)
        if g.last:
            panel.text(surface, "LAST BATTLE: YOU, COMPUTER", (800, 296), 22)
            mine, its, _ = g.last
            panel.row(surface, (650, 316, 300, 140), [
                *row([mine], "S"), *row([its], "C")], wide=94, high=140)
        panel.row(surface, (70, 540, 1060, 130), row(g.hands[0], "S"),
                  self.at if g.state == CHOOSE else -1, wide=76, high=130)

    @classmethod
    def learn_items(cls):
        return [("A step through your cards", "keys", "step", (), 0),
                ("The end of your cards", "keys", "edge", (), 0),
                *(i for i in PlayWar.learn_items()
                  if i[2] in ("rank", "captured", "win", "lose", "tie"))]

    def try_out(self):
        self.game.bid(7)


# ---- practice --------------------------------------------------------------
class EarDrill(Turns):
    ROUNDS = 10

    def __init__(self, seed):
        super().__init__()
        self.dice, self.round, self.right = random.Random(seed), 0, 0
        self.new()

    def new(self):
        """The two cards come nearer to each other from round to round."""
        self.round += 1
        gap = max(1, 9 - self.round)
        low = self.dice.randrange(2, 15 - gap)
        self.pair = [low, low + gap]
        self.dice.shuffle(self.pair)
        self.tell("listen", tuple(self.pair))

    def answer(self, second):
        good, old = second == (self.pair[1] > self.pair[0]), self.pair
        self.right += good
        if self.round == self.ROUNDS:
            self.state = OVER
            self.tell("answer", good, *old)
        else:
            self.tell("answer", good, *old)
            self.new()


class PlayEar(Play):
    TOPIC = "Which card is higher?"
    HINT = "1: the first   2: the second   Q: hear them again   Esc: menu"
    HELP = ["You hear two cards as beeps. The higher the card, the higher "
            "the beep. Press 1 if the first card is higher, and 2 if the "
            "second is. The cards come nearer to each other in each round."]
    KEYS = [("1 or 2", "The first or the second card is higher"),
            ("Q", "Hear the cards again")]

    def setup(self):
        self.game = EarDrill(self.seed)

    def questions(self):
        return {pygame.K_q: self.again}

    def again(self):
        if self.game.state != OVER:
            self.app.play("keys", "battle", tuple(self.game.pair))
        return "Which one is higher?"

    def press(self, key):
        if key in (pygame.K_1, pygame.K_KP1, pygame.K_2, pygame.K_KP2):
            self.game.answer(key in (pygame.K_2, pygame.K_KP2))

    def on_listen(self, pair):
        self.app.play("keys", "battle", pair)
        self.after = 0.5
        self.note("Which one is higher?", log=False)

    def on_answer(self, good, first, second):
        g = self.game
        self.app.play("arcade", "point" if good else "bad")
        self.note(f"{'Right' if good else 'No'}: {rank_name(first)} and "
                  f"{rank_name(second)}.")
        if g.state == OVER:
            self.note(f"{g.right} of {g.ROUNDS} were right.")

    def ready_text(self): return "Which card is higher?"
    def what_to_do(self): return "Press 1 or 2, or Q to hear them again."
    def prompt(self): return "1: the first   2: the second"

    def score_line(self):
        g = self.game
        return f"Round {g.round} of {g.ROUNDS}. Right: {g.right}"

    def board_view(self):
        return self.game.round, self.game.state

    def draw(self, panel, surface):
        for i in (1, 2):
            panel.card(surface, (300 * i + 60, 260, 180, 250), None,
                       key=getattr(pygame, f"K_{i}"))
            panel.text(surface, str(i), (300 * i + 150, 550), 40)

    @classmethod
    def learn_items(cls):
        return [("Right", "arcade", "point", (), 0),
                ("Wrong", "arcade", "bad", (), 0)]
