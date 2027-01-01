"""Keys, words and sounds of solitaire with cards."""
import datetime

import pygame

from cards import Card, names, rank_name
from game import (CELL, COLUMN, HOME, STOCK, WASTE, FreeCell, Klondike, Pile,
                  Spider, low)
from players import ACT, OVER, Play
from shell import plural

DRAW, PASSES = "Cards drawn from the stock", "Times through the stock"
SPIDER, UNDO, HINTS = "Suits in Spider", "Undo", "Hints"
OPTIONS = {
    DRAW: (("1", "3"), "1"),
    PASSES: (("no limit", "3", "1"), "no limit"),
    SPIDER: (("1", "2", "4"), "1"),
    UNDO: (("on", "off"), "on"), HINTS: (("on", "off"), "off")}
NUMBERS = {getattr(pygame, f"K_{pad}{n}"): (n - 1) % 10 for n in range(10)
           for pad in ("", "KP")}
del NUMBERS[pygame.K_KP0]                # screen readers use it


class PlayCards(Play):
    HINT = ("Arrows: piles and cards   1 to 9, 0: column   Enter: take, put  "
            " D: stock   F: home   L: moves   F1: help")
    MOVING = [
        "Left and Right Arrow go through the piles, Up and Down Arrow "
        "through the cards of a column. The number keys go to a column, W to "
        "the waste.",
        "Press Enter to take the card you are on, with all cards on it. Then "
        "go to another pile and press Enter to put them down. The number "
        "keys and F, for home, put them down at once. Delete lets go.",
        "Without a card in hand, F sends the last card of this pile home. E "
        "sends everything home that can go.",
        "G reads all columns, H this pile, S what is home and how many moves "
        "you made, and L the moves you can see. U takes a move back, I gives "
        "a hint, and X deals the same cards again. Undo and hints can be "
        "turned off in the options."]
    KEYS = [("Left and Right Arrow", "Go through the piles"),
            ("Up and Down Arrow", "Go through the cards of a pile"),
            ("1 to 9, and 0 for 10", "Go to a column, or put cards there"),
            ("Enter or Space", "Take cards, or put them down"),
            ("D", "Draw from the stock"), ("W", "Go to the waste"),
            ("F", "Send this card home"),
            ("E", "Send home all cards that can go"),
            ("Delete", "Let go of the cards"),
            ("G", "All columns"), ("H", "This pile"),
            ("L", "The moves you can see"), ("S", "Home, moves and stock"),
            ("U", "Undo"), ("I", "Hint"),
            ("X", "The same deal again")]
    LESS = True

    def setup(self, daily=False, help_=False):
        if daily:
            self.seed = int(datetime.date.today().strftime("%Y%m%d"))
        self.daily = daily
        chosen = self.app.chosen
        undo = chosen[UNDO] == "on" or help_
        self.hints = chosen[HINTS] == "on" or help_
        self.game = self.make(undo)
        if help_ or daily:
            self.RECORD = ""
        self.start_place()

    def make(self, undo):
        raise NotImplementedError

    def start_place(self):
        g = self.game
        self.at = next(i for i, p in enumerate(g.piles) if p.kind == COLUMN)
        self.deep = 0                    # cards above the last one
        self.held: tuple[Pile, int] | None = None

    @property
    def pile(self) -> Pile:
        return self.game.piles[self.at]

    # ---- keys ------------------------------------------------------------
    def questions(self):
        return {pygame.K_g: self.columns_text,
                pygame.K_o: self.columns_text, pygame.K_h: self.pile_text,
                pygame.K_l: self.moves_text, pygame.K_s: self.status_text}

    def press(self, key):
        g, app = self.game, self.app
        if key in (pygame.K_LEFT, pygame.K_RIGHT):
            new = max(0, min(len(g.piles) - 1, self.at + (
                1 if key == pygame.K_RIGHT else -1)))
            app.play("keys", "edge" if new == self.at else "step")
            self.go_to(new)
        elif key in (pygame.K_UP, pygame.K_DOWN):
            self.climb(1 if key == pygame.K_UP else -1)
        elif key in NUMBERS:
            if NUMBERS[key] < g.COLUMNS:
                first = g.piles.index(g.of(COLUMN)[0])
                self.jump_to(first + NUMBERS[key])
            else:
                app.play("keys", "edge")
        elif key == pygame.K_w:
            waste = g.one(WASTE)
            if waste:
                app.play("keys", "step")
                self.go_to(g.piles.index(waste))
            else:
                app.play("keys", "edge")
        elif key in ACT:
            self.take_or_put()
        elif key == pygame.K_DELETE:
            self.held = None
            app.play("keys", "unmark")
            self.say("You hold no card.")
        elif key == pygame.K_d:
            self.held = None
            g.draw()
        elif key == pygame.K_f:
            self.send()
        elif key == pygame.K_e:
            self.held = None
            g.send_home()
        elif key == pygame.K_u:
            self.held = None
            g.undo()
        elif key == pygame.K_x:
            self.start_again()
        elif key == pygame.K_i:
            self.hint()

    def go_to(self, at):
        self.at, self.deep = at, 0
        self.say(self.place_text())

    def jump_to(self, at):
        if self.held:
            self.put(self.game.piles[at])
        else:
            self.app.play("keys", "step")
            self.go_to(at)

    def climb(self, way):
        open_ = len(self.pile.open) if self.pile.kind == COLUMN else 1
        new = self.deep + way
        if not 0 <= new < max(1, open_):
            self.app.play("keys", "edge")
            more = self.pile.covered
            self.say(f"{more} covered." if way > 0 and more
                     and self.pile.kind == COLUMN else
                     self.place_text() if way < 0 else "The first card.")
            return
        self.deep = new
        self.app.play("keys", "step")
        self.say(self.pile.cards[-1 - new].name)

    def take_or_put(self):
        pile = self.pile
        if self.held:
            self.put(pile)
        elif pile.kind == STOCK:
            self.game.draw()
        elif not pile.cards:
            self.app.play("keys", "edge")
            self.say(f"The {pile.name} is empty.")
        else:
            count = self.deep + 1
            if not self.game.is_run(pile.cards[-count:]):
                self.on_refused("These cards are no run, so they do not "
                                "move together.")
                return
            self.held = pile, count
            self.app.play("arcade", "pick_up")
            self.say(f"You take {self.names_of(pile.cards[-count:])}. "
                     "Where to?")

    def put(self, target):
        source, count = self.held
        self.held = None
        if source is target:
            self.app.play("keys", "unmark")
            self.say("Put back.")
            return
        if target.kind == HOME and source.top:
            homes = self.game.of(HOME)   # any place at home will do
            target = next((p for p in homes if not self.game.why_not(
                source, count, p)), target)
        if self.game.move(source, count, target):
            self.at, self.deep = self.game.piles.index(target), 0

    def send(self):
        source, count = self.held or (self.pile, 1)
        self.held = None
        if not source.cards or source.kind in (STOCK, HOME):
            self.on_refused("There is no card to send home.")
            return
        homes = self.game.of(HOME)
        target = next((p for p in homes if not self.game.why_not(
            source, count, p)), None)
        if target is None:
            named = [p for p in homes if self.game.why_not(
                source, count, p).startswith(("The ", "Cards", "A run"))]
            self.on_refused(self.game.why_not(
                source, count, (named or homes)[0]))
            return
        self.game.move(source, count, target)
        self.deep = 0

    def start_again(self):
        self.game.deal()
        self.start_place()

    def hint(self):
        if not self.hints:
            self.on_refused("Hints are off. You can turn them on in the "
                            "options.")
            return
        move = self.game.hint()
        if move:
            self.say(f"You could move {self.move_text(move)}.")
        elif self.game.one(STOCK) and (self.game.one(STOCK).cards
                                       or self.game.one(WASTE)):
            self.say("You could draw from the stock.")
        else:
            self.say("No good move is to be seen.")

    # ---- what happened ---------------------------------------------------
    def on_refused(self, reason):
        self.app.play("keys", "refused")
        self.say(reason)

    def on_dealt(self):
        self.app.play("arcade", "shuffle")
        self.after = 0.45
        self.note(self.columns_text(), log=False)

    def on_moved(self, source, cards, target, on):
        if target.kind == HOME:
            self.app.play("arcade", "home", low(cards[0]))
            self.note(f"{cards[0].name} home.")
        else:
            self.app.play("arcade", "place")
            where = (f"on the {on.name}" if on else f"to {target.name}")
            self.note(f"{self.names_of(cards)} {where}.")

    def on_uncovered(self, pile, one):
        self.note(f"Uncovered: {one.name}.")

    def on_suit_done(self, pile, suit):
        self.app.play("arcade", "point")
        self.note("A whole run from king to ace goes home!")

    def on_drew(self, cards):
        self.app.play("arcade", "draw_card")
        self.at, self.deep = self.game.piles.index(self.game.one(WASTE)), 0
        self.note(f"{cards[-1].name}." if len(cards) == 1 else
                  f"{names(cards)}. The last one is on top.")

    def on_dealt_row(self, left):
        self.app.play("arcade", "shuffle")
        self.deep = 0
        self.note(f"A new row. {self.tops_text()} "
                  f"{plural(left, 'row')} left.")

    def on_turned_over(self, passes):
        self.app.play("arcade", "shuffle")
        self.note(f"The waste is the stock again. Pass {passes}.")

    def on_undone(self):
        self.app.play("arcade", "back")
        self.at = min(self.at, len(self.game.piles) - 1)
        self.deep = 0
        self.note(f"Taken back. {self.place_text()}", log=False)

    def on_no_undo(self, off):
        self.on_refused("Undo is off in the options." if off else
                        "There is nothing to take back.")

    def on_stuck(self):
        self.note("No useful move is left. U takes moves back, X "
                  "deals the same cards again, and Escape leaves the game."
                  if self.game.can_undo else "No useful move is left. X "
                  "deals the same cards again, and Escape leaves the game.")

    def on_game_over(self):
        self.app.play("arcade", "win")
        self.after = 0.9
        best = self.keep(self.game.moves)
        self.note(f"All cards are home! You won with {self.game.moves} "
                  f"moves.{best}")

    # ---- words -----------------------------------------------------------
    def names_of(self, cards: list[Card]) -> str:
        if len(cards) == 1:
            return f"the {cards[0].name}"
        return (f"{len(cards)} cards from {cards[0].name} to "
                f"{cards[-1].name}")

    def place_text(self):
        """Where the player is."""
        g, pile = self.game, self.pile
        if pile.kind == STOCK:
            return f"Stock, {plural(len(pile.cards), 'card')}."
        name = pile.name.capitalize()
        if not pile.cards:
            return f"{name}, empty."
        if pile.kind == COLUMN:
            more = len(pile.open) - 1
            return (f"{name}, {pile.top.name}"
                    + (f", {more} open under it" if more else "")
                    + (f", {pile.covered} covered" if pile.covered else "")
                    + ".")
        if pile.kind == HOME and g.WIN == 104:
            return f"{name}, full."
        return f"{name}, {pile.top.name}."

    def pile_text(self):
        pile = self.pile
        if pile.kind != COLUMN:
            return self.place_text()
        if not pile.cards:
            return f"{pile.name.capitalize()} is empty."
        return (f"{pile.name.capitalize()}: "
                + (f"{pile.covered} covered, then " if pile.covered else "")
                + f"{names(pile.open)}.")

    def columns_text(self):
        """All columns, with all that is open."""
        words = []
        for pile in self.game.of(COLUMN):
            covered = f"{pile.covered} covered, " if pile.covered else ""
            words.append(f"{pile.name.split()[-1]}: {covered}"
                         + (names(pile.open) if pile.cards else "empty")
                         + ".")
        for pile in self.game.of(CELL):
            if pile.cards:
                words.append(f"{pile.name.capitalize()}: {pile.top.name}.")
        waste = self.game.one(WASTE)
        if waste and waste.cards:
            words.append(f"Waste: {waste.top.name}.")
        return " ".join(words)

    def tops_text(self):
        return " ".join(f"{p.name.split()[-1]}: {p.top.name}."
                        for p in self.game.of(COLUMN) if p.top)

    def move_text(self, move):
        source, count, target = move
        cards = source.cards[-count:]
        where = ("home" if target.kind == HOME else
                 f"on the {target.top.name} in {target.name}" if target.top
                 else f"to {target.name}")
        return f"{self.names_of(cards)} {where}"

    def moves_text(self):
        moves = self.game.useful_moves()
        words = [self.move_text(move) for move in moves[:12]]
        more = len(moves) - len(words)
        return (f"{plural(len(moves), 'move')}: {'; '.join(words)}"
                + (f"; and {more} more" if more else "") + "."
                if moves else "No move with the open cards.")

    def status_text(self):
        g = self.game
        homes = [p for p in g.of(HOME)]
        if g.WIN == 104:
            home = f"{sum(bool(p.cards) for p in homes)} of 8 runs are home."
        else:
            home = "Home: " + ", ".join(
                f"{p.name.split()[-1]} " + (
                    rank_name(p.top.rank) if p.cards else "none")
                for p in homes) + "."
        stock = g.one(STOCK)
        return (f"{home} {plural(g.moves, 'move')}."
                + (f" {plural(len(stock.cards), 'card')} in the stock."
                   if stock else "") + self.more_status())

    def more_status(self): return ""

    def ready_text(self):
        return f"{self.app.line}."

    def what_to_do(self):
        if self.game.state == OVER:
            return "Press Enter for the menu."
        if self.held:
            source, count = self.held
            return (f"You hold {self.names_of(source.cards[-count:])}. Go "
                    "to a pile and press Enter.")
        return "Go to a card and press Enter to take it."

    prompt = what_to_do

    def score_line(self):
        g = self.game
        return f"Moves {g.moves}   Home {g.home_count} of {g.WIN}"

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (*super().board_view(), g.moves, len(g.past), self.at,
                self.deep, self.held and self.held[1],
                tuple(len(p.cards) for p in g.piles))

    def draw(self, panel, surface):
        panel.solitaire(surface, self.game.piles, self.at, self.deep,
                        self.held)

    @classmethod
    def learn_items(cls):
        return [
            ("A step to another pile or card", "keys", "step", (), 0),
            ("The end of the piles", "keys", "edge", (), 0),
            ("This move is not allowed", "keys", "refused", (), 0),
            ("You take cards", "arcade", "pick_up", (), 0),
            ("Cards are put down", "arcade", "place", (), 0),
            ("A 2 goes home", "arcade", "home", (2,), 0),
            ("A king goes home", "arcade", "home", (13,), 0),
            ("You draw from the stock", "arcade", "draw_card", (), 0),
            ("The cards are dealt", "arcade", "shuffle", (), 0),
            ("A move is taken back", "arcade", "back", (), 0),
            ("You win", "arcade", "win", (), 0)]

    def try_out(self):
        self.game.draw()


class PlayKlondike(PlayCards):
    TOPIC, RECORD = "Klondike", "klondike"
    HELP = [
        "Bring all cards home: four piles, one for each suit, from ace to "
        "king.",
        "There are seven columns. The last card of each is open. In the "
        "columns you may put a card on one that is one higher and of the "
        "other color: a red 6 on a black 7. An empty column takes only a "
        "king. When you take the last open card away, the next one is "
        "uncovered.",
        "D draws from the stock to the waste. The top card of the waste can "
        "be played. When the stock is empty, D turns the waste over, as "
        "often as the options allow.", *PlayCards.MOVING]

    def make(self, undo):
        passes = self.app.chosen[PASSES]
        return Klondike(self.seed, undo, draw=int(self.app.chosen[DRAW]),
                        passes=0 if passes == "no limit" else int(passes))

    def more_status(self):
        g = self.game
        limit = f" of {g.most_passes}" if g.most_passes else ""
        return f" Pass {g.passes}{limit} through the stock."


class PlayFreeCell(PlayCards):
    TOPIC, RECORD = "FreeCell", "freecell"
    HELP = [
        "All 52 cards lie open in eight columns. Bring them home by suit, "
        "from ace to king. Almost every deal can be won.",
        "In the columns, put a card on one that is one higher and of the "
        "other color. An empty column takes any card.",
        "There are four free cells, at the left of the piles. Each holds one "
        "card for a while. You can move a run at once if there would be room "
        "to carry its cards one by one through empty cells and columns.",
        "This game has no stock.", *PlayCards.MOVING]

    def make(self, undo):
        return FreeCell(self.seed, undo)

    def more_status(self):
        free = sum(not p.cards for p in self.game.of(CELL))
        return f" {plural(free, 'free cell')} empty."


class PlaySpider(PlayCards):
    TOPIC, RECORD = "Spider", "spider"
    HELP = [
        "Two decks, ten columns. Build runs from king down to ace in one "
        "suit. A whole run goes home by itself. Bring all eight home.",
        "Put a card on one that is one higher, of any suit. But only cards "
        "of one suit move together. An empty column takes any card.",
        "D deals a card on each column. That is not allowed while a column "
        "is empty. It can be done five times.",
        "The options have one, two or four suits. One suit is the easiest.",
        *PlayCards.MOVING]

    def make(self, undo):
        return Spider(self.seed, undo, suits=int(self.app.chosen[SPIDER]))

    def more_status(self):
        return f" {plural(self.game.suits, 'suit')}."
