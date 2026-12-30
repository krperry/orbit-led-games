"""Keys, words and sounds of Go Fish, and the drill."""
import random

import pygame

from cardplay import CardPlay
from cards import by_rank, names, rank_name, ranks_name
from game import PLAY, SHORT, GoFish
from handheld import hand_words
from players import ACT, OVER, Play, Turns
from shell import ON_OFF, plural

OPPONENTS, DECK, NOTEBOOK = ("Opponents", "Cards in the deck", "Notebook")
OPTIONS = {OPPONENTS: (("1", "2", "3"), "2"),
           DECK: (("52", "28"), "52"), NOTEBOOK: (ON_OFF, "on")}
PEOPLE = ("You", "Ada", "Bruno", "Clara")


class PlayFish(CardPlay):
    TOPIC, RECORD = "Go Fish", "fish"
    HINT = ("Left, Right: rank   Up, Down: whom   Enter: ask   H: hand   "
            "T: table   N: notebook   S: books   F1: help")
    HELP = [
        "Collect books: all four cards of one rank. Two or three players "
        "get seven cards each, and four players five.",
        "Left and Right Arrow go through the ranks in your hand. Up and "
        "Down Arrow choose whom to ask. Press Enter: you hear the question. "
        "Press Enter once more to ask it.",
        "If the player has cards of that rank, you get all of them and ask "
        "again. If not, you go fish and draw a card. If it is the rank you "
        "asked for, it is shown and you ask again. Or else your turn ends.",
        "A book is laid down by itself. If you have no cards on your turn, "
        "you draw one and go on. With an empty deck you wait.",
        "The game ends when all books are made. Most books win, and more "
        "than one player can win.",
        "H reads your cards, T tells how many cards everybody has, S the "
        "books, and L what you can ask for. N is the notebook: what "
        "everybody at the table could know from the questions. You can turn "
        "it off in the options and remember by yourself."]
    KEYS = [("Left and Right Arrow", "Go through your ranks"),
            ("Up and Down Arrow", "Whom to ask"),
            ("Enter or Space", "Ask, or go on"), ("H", "Your cards"),
            ("T", "The table"), ("L", "What you can ask for"),
            ("N", "The notebook"), ("S", "The books")]

    def setup(self, two=False, notebook=False):
        chosen = self.app.chosen
        short = chosen[DECK] == "28"
        count = int(chosen[OPPONENTS]) + 1
        self.game = GoFish(
            ("Player 1", "Player 2") if two else PEOPLE[:count],
            (0, 1) if two else (0,), self.seed, self.level, self.pace,
            short)
        self.notebook = notebook or chosen[NOTEBOOK] == "on"
        self.whom, self.sure = 1, None
        self.RECORD = "" if two or notebook else "short" if short else "fish"

    def questions(self):
        return {**super().questions(), pygame.K_n: self.notebook_text}

    def hand(self):
        return by_rank(self.game.hands[self.seat], True)

    def legal(self): return self.hand()

    # ---- keys ------------------------------------------------------------
    @property
    def rank(self) -> int:
        return self.card.rank

    def question(self) -> str:
        return f"Ask {self.game.names[self.whom]} for " \
               f"{ranks_name(self.rank)}?"

    def walk(self, key):
        g = self.game
        ranks = g.ranks(self.seat)
        if key not in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP,
                       pygame.K_DOWN, pygame.K_HOME, pygame.K_END) \
                or not ranks:
            return super().walk(key)
        self.sure = None
        if key in (pygame.K_UP, pygame.K_DOWN):
            others = [s for s in range(len(g.names)) if s != self.seat]
            step = 1 if key == pygame.K_DOWN else -1
            self.whom = others[(others.index(self.whom) + step)
                               % len(others)]
            self.app.play("keys", "step" if len(others) > 1 else "edge")
            self.say(f"{g.names[self.whom]}, "
                     f"{plural(len(g.hands[self.whom]), 'card')}.")
            return True
        hand = self.hand()
        now = ranks.index(self.rank)
        new = {pygame.K_HOME: 0, pygame.K_END: len(ranks) - 1,
               pygame.K_LEFT: max(0, now - 1)}.get(
                   key, min(len(ranks) - 1, now + 1))
        self.at = next(i for i, c in enumerate(hand)
                       if c.rank == ranks[new])
        self.app.play("keys", "edge" if new == now else "step")
        count = len(g.has(self.seat, self.rank))
        self.say(f"{count} {ranks_name(self.rank)}." if count > 1
                 else f"One {rank_name(self.rank)}.")
        return True

    def command(self, key):
        if key not in ACT:
            return
        asked = self.whom, self.rank
        if self.sure != asked:
            self.sure = asked
            self.app.play("keys", "mark")
            self.say(f"{self.question()} Enter.")
        else:
            self.sure = None
            self.game.ask(*asked)

    # ---- what happened ---------------------------------------------------
    def on_dealt(self, each):
        self.app.play("arcade", "shuffle")
        self.after = 0.45
        self.note(f"{plural(each, 'card')} each.")
        if len(self.game.humans) == 1:
            self.note(self.hand_text(), log=False)

    def on_ask(self, seat, whom, rank):
        self.app.play("arcade", "asks")
        self.note(f"{self.verb(seat, 'ask', 'asks')} {self.whom_text(whom)} "
                  f"for {ranks_name(rank)}.")

    def whom_text(self, seat):
        who = self.who(seat)
        return "you" if who == "You" else who

    def on_got(self, seat, whom, got):
        self.app.play("arcade", "trick", seat in self.game.humans)
        self.note(f"{self.verb(seat, 'get', 'gets')} the {names(got)}.",
                  short=f"{self.verb(seat, 'get', 'gets')} {len(got)}.")

    def on_go_fish(self, seat, whom, rank):
        self.app.play("arcade", "go_fish")
        self.note("Go fish.")

    def on_no_deck(self):
        self.note("The deck is empty.")

    def on_drew(self, seat, one, empty):
        self.app.play("arcade", "draw_card")
        if empty:
            self.note(f"{self.verb(seat, 'have', 'has')} no cards and "
                      f"{'draw' if self.who(seat) == 'You' else 'draws'} "
                      "one.")
        if self.who(seat) == "You":
            self.note(f"You draw the {one.name}.")

    def on_lucky(self, seat, one):
        self.app.play("arcade", "point")
        self.note(f"{self.verb(seat, 'fish', 'fishes')} the {one.name}, as "
                  "asked!")

    def on_book(self, seat, rank):
        self.app.play("arcade", "book", seat in self.game.humans)
        self.after = 0.6
        self.note(f"{self.verb(seat, 'have', 'has')} a book of "
                  f"{ranks_name(rank)}!")

    def on_game_over(self, winners):
        g = self.game
        mine = len(g.humans) == 1 and 0 in winners
        self.app.play("arcade", "win" if winners == [0] or len(g.humans) > 1
                      else "tie" if mine else "lose")
        self.after = 0.9
        best = self.keep(len(g.books[0])) if winners == [0] else ""
        who = " and ".join(self.who(s) for s in winners)
        one = len(winners) == 1 and who != "You"
        self.note(f"All books are made. {who} {'wins' if one else 'win'} "
                  f"with {plural(len(g.books[winners[0]]), 'book')}.{best} "
                  f"{self.score_text()}")

    def tell_notes(self):
        g = self.game
        if self.whom == self.seat:       # the other player's turn began
            self.whom = (self.seat + 1) % len(g.names)
        if self.notes and g.human_turn and not self.covered:
            self.at = min(self.at, max(0, len(self.hand()) - 1))
            self.sure = None
            self.note("Your turn.", log=False)
        super().tell_notes()

    # ---- words -----------------------------------------------------------
    def hand_text(self):
        if self.covered:
            return self.cover_text()
        return f"{plural(len(self.hand()), 'card')}: " \
               f"{hand_words(self.hand())}."

    def table_text(self):
        g = self.game
        return " ".join(
            f"{self.verb(s, 'have', 'has')} {plural(len(h), 'card')}."
            for s, h in enumerate(g.hands)) + \
            f" {plural(len(g.deck), 'card')} in the deck."

    def score_text(self):
        g = self.game
        return " ".join(
            f"{self.verb(s, 'have', 'has')} {plural(len(b), 'book')}"
            + (": " + ", ".join(map(ranks_name, b)) if b else "") + "."
            for s, b in enumerate(g.books))

    def legal_text(self):
        if self.covered:
            return self.cover_text()
        return "You can ask for " + ", ".join(
            ranks_name(r) for r in self.game.ranks(self.seat)) + "."

    def notebook_text(self):
        """Only what everybody heard."""
        if not self.notebook:
            return "The notebook is off. You must remember by yourself."
        g, words = self.game, []
        for seat, known in enumerate(g.public):
            if seat == self.seat:
                continue
            found = [f"{'at least ' if n > 1 else ''}{n} "
                     f"{ranks_name(r) if n > 1 else rank_name(r)}"
                     for r, n in sorted(known.items()) if n]
            none = [ranks_name(r) for r, n in sorted(known.items()) if not n]
            text = f"{g.names[seat]}: {', '.join(found) or 'nothing known'}"
            if none:
                text += f", and no {', no '.join(none)}"
            words.append(text + ".")
        return " ".join(words)

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if not g.human_turn:
            return "The others play."
        return "Your turn. Choose a rank and press Enter."

    def ready_text(self): return f"{self.app.line}."

    def prompt(self):
        g = self.game
        if self.covered:
            return "The cards are hidden. Press Enter"
        if g.state == PLAY and g.human_turn and self.card:
            return self.question() + (" Enter asks" if self.sure else "")
        return self.what_to_do()

    def score_line(self):
        return "   ".join(f"{n} {len(b)}" for n, b in zip(
            self.game.names, self.game.books))

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (*super().board_view(), tuple(map(tuple, g.hands)),
                self.whom, self.sure, len(g.deck))

    def draw(self, panel, surface):
        g = self.game
        panel.others(surface, [
            (g.names[s], len(h), g.actor == s or s == self.whom
             and g.human_turn)
            for s, h in enumerate(g.hands) if s != self.seat])
        panel.pond(surface, len(g.deck), [
            (n, b) for n, b in zip(g.names, g.books)])
        hand = [None] * len(self.hand()) if self.covered else self.hand()
        panel.row(surface, (70, 530, 1060, 140), hand, self.at, wide=94,
                  high=140)

    @classmethod
    def learn_items(cls):
        return [
            *(i for i in super().learn_items() if i[2] != "place"),
            ("Somebody asks", "arcade", "asks", (), 0),
            ("Go fish", "arcade", "go_fish", (), 0),
            ("You get cards", "arcade", "trick", (True,), 0),
            ("Somebody else gets cards", "arcade", "trick", (False,), 0),
            ("The card that was asked for is fished", "arcade", "point",
             (), 0),
            ("You have a book", "arcade", "book", (True,), 0),
            ("Somebody else has a book", "arcade", "book", (False,), 0)]

    def try_out(self):
        g = self.game
        if g.human_turn:
            g.ask(1, g.ranks(0)[0])


# ---- practice --------------------------------------------------------------
class MemoryDrill(Turns):
    """Hear some asks, then say who has a rank."""
    ROUNDS = 8

    def __init__(self, seed):
        super().__init__()
        self.dice, self.round, self.right = random.Random(seed), 0, 0
        self.new()

    def new(self):
        self.round += 1
        count = 2 + (self.round + 1) // 2        # it gets longer
        ranks = self.dice.sample(SHORT, count)
        self.asks = [(self.dice.randrange(1, 4), rank) for rank in ranks]
        self.who, self.rank = self.dice.choice(self.asks)

    def answer(self, who):
        good, old = who == self.who, (self.who, self.rank)
        self.right += good
        if self.round == self.ROUNDS:
            self.state = OVER
        else:
            self.new()
        self.tell("answer", good, *old)


class PlayMemory(Play):
    TOPIC = "Who asked?"
    HINT = "1: Ada   2: Bruno   3: Clara   Q: hear it again   Esc: menu"
    HELP = ["You hear what Ada, Bruno and Clara ask for. Who asks for a "
            "rank also has it. Then you are asked who has one of the ranks. "
            "Press 1 for Ada, 2 for Bruno or 3 for Clara. There are eight "
            "rounds, and they get longer."]
    KEYS = [("1, 2 or 3", "Ada, Bruno or Clara"), ("Q", "Hear it again")]

    def setup(self):
        self.game = MemoryDrill(self.seed)

    def questions(self):
        return {pygame.K_q: self.what_to_do}

    def press(self, key):
        for i in (1, 2, 3):
            if key in (getattr(pygame, f"K_{i}"), getattr(pygame,
                                                          f"K_KP{i}")):
                self.game.answer(i)

    def on_answer(self, good, who, rank):
        g = self.game
        self.app.play("arcade", "point" if good else "bad")
        self.note(f"{'Right' if good else 'No'}, {PEOPLE[who]} has "
                  f"{ranks_name(rank)}.")
        self.note(f"{g.right} of {g.ROUNDS} were right." if g.state == OVER
                  else self.what_to_do(), log=False)

    def what_to_do(self):
        g = self.game
        return " ".join(f"{PEOPLE[who]} asks for {ranks_name(rank)}."
                        for who, rank in g.asks) + \
            f" Who has {ranks_name(g.rank)}?"

    def ready_text(self): return f"Who asked? {self.what_to_do()}"
    def prompt(self): return "1: Ada   2: Bruno   3: Clara"

    def score_line(self):
        g = self.game
        return f"Round {g.round} of {g.ROUNDS}. Right: {g.right}"

    def board_view(self): return self.game.round, self.game.state

    def draw(self, panel, surface):
        for i in (1, 2, 3):
            panel.key(surface, (240 * i, 330, 200, 90), f"{i}: {PEOPLE[i]}",
                      getattr(pygame, f"K_{i}"), size=26)

    @classmethod
    def learn_items(cls):
        return [("Right", "arcade", "point", (), 0),
                ("Wrong", "arcade", "bad", (), 0),
                *PlayFish.learn_items()[:3]]
