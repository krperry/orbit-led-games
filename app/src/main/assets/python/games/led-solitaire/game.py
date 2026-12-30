"""The rules of Klondike, FreeCell and Spider.

Every pile has a name. A move takes the last cards of one pile to another.
why_not() gives the reason if a move is not allowed. Covered cards are never
told: open_cards() leaves them out.
"""
import random
from dataclasses import dataclass, field

from cards import ACE, KING, SUIT_NAMES, SUITS, Card, new_deck, rank_name
from players import OVER, Turns

STOCK, WASTE, HOME, CELL, COLUMN = "stock", "waste", "home", "cell", "column"


def low(one: Card) -> int:
    return 1 if one.rank == ACE else one.rank


def is_red(one: Card) -> bool:
    return one.suit in "HD"


@dataclass
class Pile:
    kind: str
    name: str
    cards: list[Card] = field(default_factory=list)
    covered: int = 0                     # so many lie face down

    @property
    def top(self) -> Card | None:
        return self.cards[-1] if self.cards else None

    @property
    def open(self) -> list[Card]:
        return self.cards[self.covered:]

    def copy(self) -> "Pile":
        return Pile(self.kind, self.name, self.cards[:], self.covered)


class Solitaire(Turns):
    """What all these games share: piles, moves and undo."""
    COLUMNS = 7
    WIN = 52                             # cards at home

    def __init__(self, seed=0, undo=True, **rules) -> None:
        super().__init__(0.25)
        self.seed, self.can_undo = seed, undo
        self.set_rules(**rules)
        self.deal()

    def set_rules(self) -> None: ...

    def deal(self) -> None:
        """The same seed always gives the same cards."""
        self.state, self.wait = "play", 0.0
        self.moves, self.past = 0, []
        self.piles: list[Pile] = []
        self.lay_out(new_deck(random.Random(self.seed)))
        self.was_stuck = False
        self.tell("dealt")

    def lay_out(self, deck: list[Card]) -> None: ...

    def add(self, kind, name, cards=(), covered=0) -> Pile:
        self.piles.append(Pile(kind, name, list(cards), covered))
        return self.piles[-1]

    def of(self, kind: str) -> list[Pile]:
        return [pile for pile in self.piles if pile.kind == kind]

    def one(self, kind: str) -> Pile | None:
        return next(iter(self.of(kind)), None)

    @property
    def home_count(self) -> int:
        return sum(len(p.cards) for p in self.of(HOME))

    # ---- moves -----------------------------------------------------------
    def is_run(self, cards: list[Card]) -> bool:
        """Can these be moved together?"""
        return all(low(a) == low(b) + 1 and is_red(a) != is_red(b)
                   for a, b in zip(cards, cards[1:]))

    def why_not(self, source: Pile, count: int, target: Pile) -> str:
        """"" if this move is allowed, or else the reason."""
        if source is target:
            return "It lies there already."
        if not source.cards or source.kind == STOCK:
            return "There is no card to move."
        if count > len(source.open):
            return "Covered cards cannot be moved."
        if source.kind != COLUMN and count > 1:
            return "Only the top card can be moved."
        cards = source.cards[-count:]
        if not self.is_run(cards):
            return "These cards are no run, so they do not move together."
        if target.kind == HOME:
            return self.why_not_home(cards, target)
        if target.kind == CELL:
            return ("" if count == 1 and not target.cards else
                    "A free cell holds one card." if count > 1 else
                    "That cell is full.")
        if target.kind != COLUMN:
            return "Cards cannot be put there."
        return self.why_not_column(cards, target)

    def why_not_home(self, cards, target) -> str:
        if len(cards) > 1:
            return "Cards go home one by one."
        one = cards[0]
        if SUIT_NAMES[one.suit] not in target.name:
            return f"That place is for {target.name.split()[-1]}."
        if low(one) != len(target.cards) + 1:
            need = rank_name(ACE if not target.cards
                             else len(target.cards) + 1)
            return f"The {need} of {SUIT_NAMES[one.suit]} is next."
        return ""

    def why_not_column(self, cards, target) -> str:
        head, top = cards[0], target.top
        if top is None:
            return ""
        if low(top) != low(head) + 1:
            return f"The {top.name} needs a {rank_name(low(top) - 1)}." if (
                low(top) > 2) else f"Only an ace fits on the {top.name}." if (
                low(top) == 2) else "Nothing fits on an ace."
        if is_red(top) == is_red(head):
            return "The colors must alternate."
        return ""

    def move(self, source: Pile, count: int, target: Pile) -> bool:
        if self.state != "play":
            return False
        reason = self.why_not(source, count, target)
        if reason:
            self.tell("refused", reason)
            return False
        self.remember()
        cards = source.cards[-count:]
        del source.cards[-count:]
        on = target.top
        target.cards += cards
        self.moves += 1
        self.tell("moved", source, cards, target, on)
        self.uncover(source)
        self.after_move(target)
        self.check_end()
        return True

    def uncover(self, pile: Pile) -> None:
        if pile.covered and pile.covered >= len(pile.cards):
            pile.covered = len(pile.cards) - 1
            self.tell("uncovered", pile, pile.top)

    def after_move(self, target: Pile) -> None: ...

    def home_for(self, one: Card) -> Pile:
        return next(p for p in self.of(HOME)
                    if SUIT_NAMES[one.suit] in p.name)

    def check_end(self) -> None:
        if self.home_count == self.WIN:
            self.state = OVER
            self.tell("game over")
        elif not self.useful_moves() and not self.hidden_help():
            if not self.was_stuck:
                self.tell("stuck")
            self.was_stuck = True
        else:
            self.was_stuck = False

    # ---- undo ------------------------------------------------------------
    def remember(self) -> None:
        self.past.append(([pile.copy() for pile in self.piles], self.extra()))

    def extra(self):
        """More that undo must bring back."""

    def bring_back(self, extra) -> None: ...

    def undo(self) -> bool:
        if not self.can_undo or not self.past or self.state == OVER:
            self.tell("no undo", not self.can_undo)
            return False
        self.piles, extra = self.past.pop()
        self.bring_back(extra)
        self.moves += 1                  # it counts as a move
        self.was_stuck = False
        self.tell("undone")
        return True

    # ---- what can be done ------------------------------------------------
    def legal_moves(self) -> list[tuple[Pile, int, Pile]]:
        """All moves between piles, by what can be seen."""
        found = []
        for source in self.piles:
            if source.kind in (STOCK, HOME):
                continue
            for count in range(1, len(source.open) + 1):
                if not self.is_run(source.cards[-count:]):
                    break
                empty = False            # one empty column is enough
                for target in self.piles:
                    if self.why_not(source, count, target):
                        continue
                    if not target.cards and target.kind in (COLUMN, CELL):
                        if empty and target.kind == COLUMN:
                            continue
                        empty = target.kind == COLUMN or empty
                    found.append((source, count, target))
        return found

    def useful_moves(self) -> list[tuple[Pile, int, Pile]]:
        """Without those that only carry a whole column to an empty one."""
        return [(s, n, t) for s, n, t in self.legal_moves()
                if not (s.kind == COLUMN and n == len(s.cards)
                        and t.kind == COLUMN and not t.cards)]

    def hidden_help(self) -> bool:
        """Could the stock still bring a card that fits?"""
        return False

    def hint(self) -> tuple[Pile, int, Pile] | None:
        """A good looking move. It uses open cards only."""
        def worth(move):
            source, count, target = move
            rest = len(source.cards) - count
            top = source.cards[-count]
            if target.kind == HOME:
                need = min(len(p.cards) for p in self.of(HOME))
                return 90 if low(top) <= need + 2 else 40
            if source.kind == COLUMN and source.covered and (
                    rest == source.covered):
                return 80 + source.covered
            if source.kind == WASTE:
                return 60
            if source.kind == COLUMN and rest == 0 and target.cards:
                return 50
            return self.other_worth(move)
        moves = self.useful_moves()
        best = max(moves, key=worth, default=None)
        return best if best and worth(best) > 0 else None

    def other_worth(self, move) -> int:
        return 0

    def send_home(self) -> int:
        """All cards that can go home, one after the other."""
        sent = 0
        while self.state == "play":
            found = next(((s, n, t) for s, n, t in self.legal_moves()
                          if t.kind == HOME), None)
            if found is None:
                break
            self.move(*found)
            sent += 1
        if not sent:
            self.tell("refused", "No card can go home now.")
        return sent

    def draw(self) -> bool:
        self.tell("refused", "This game has no stock.")
        return False


class Klondike(Solitaire):
    def set_rules(self, draw=1, passes=0):
        self.drawn, self.most_passes = draw, passes     # 0: no limit

    def lay_out(self, deck):
        self.passes = 1
        self.add(STOCK, "stock")
        self.add(WASTE, "waste")
        for suit in SUITS:
            self.add(HOME, f"home of {SUIT_NAMES[suit]}")
        for n in range(1, 8):
            self.add(COLUMN, f"column {n}", [deck.pop() for _ in range(n)],
                     n - 1)
        stock = self.one(STOCK)
        stock.cards, stock.covered = deck, len(deck)

    def why_not_column(self, cards, target):
        if target.top is None:
            return "" if cards[0].rank == KING else (
                "Only a king may go to an empty column.")
        return super().why_not_column(cards, target)

    def extra(self): return self.passes

    def bring_back(self, extra):
        self.passes = extra

    def draw(self):
        stock, waste = self.one(STOCK), self.one(WASTE)
        if self.state != "play":
            return False
        if not stock.cards:
            if not waste.cards:
                self.tell("refused", "The stock is empty.")
                return False
            if self.most_passes and self.passes >= self.most_passes:
                self.tell("refused", "You may not go through the stock "
                          "again.")
                return False
            self.remember()
            stock.cards, waste.cards = waste.cards[::-1], []
            stock.covered = len(stock.cards)
            self.passes += 1
            self.moves += 1
            self.tell("turned over", self.passes)
            return True
        self.remember()
        cards = [stock.cards.pop() for _ in range(min(self.drawn,
                                                      len(stock.cards)))]
        stock.covered = len(stock.cards)
        waste.cards += cards
        self.moves += 1
        self.tell("drew", cards)
        self.check_end()
        return True

    def hidden_help(self):
        """Go through the stock in thought, but tell nothing about it."""
        stock = self.one(STOCK).cards[:]
        waste = self.one(WASTE).cards[:]
        turns = 0
        while True:
            if not stock:
                if turns or not waste or (self.most_passes and self.passes
                                          >= self.most_passes):
                    return False
                stock, waste, turns = waste[::-1], [], 1
            for _ in range(min(self.drawn, len(stock))):
                waste.append(stock.pop())
            trial = Pile(WASTE, "", [waste[-1]])
            if any(not self.why_not(trial, 1, p) for p in self.piles
                   if p.kind in (HOME, COLUMN)):
                return True


class FreeCell(Solitaire):
    COLUMNS = 8

    def lay_out(self, deck):
        for n in range(1, 5):
            self.add(CELL, f"free cell {n}")
        for suit in SUITS:
            self.add(HOME, f"home of {SUIT_NAMES[suit]}")
        for n in range(8):
            self.add(COLUMN, f"column {n + 1}", deck[n::8])

    def room(self, target: Pile) -> int:
        """So many cards can be carried, one by one, by way of the cells."""
        cells = sum(not p.cards for p in self.of(CELL))
        empty = sum(not p.cards and p is not target
                    for p in self.of(COLUMN))
        return (cells + 1) * 2 ** empty

    def why_not_column(self, cards, target):
        reason = super().why_not_column(cards, target)
        if not reason and len(cards) > self.room(target):
            return (f"There is only room to carry {self.room(target)} at "
                    "once.")
        return reason

    def other_worth(self, move):
        source, count, target = move
        if source.kind == CELL and target.cards:
            return 45
        if target.kind == COLUMN and target.cards:
            rest = source.cards[:-count]
            joined = rest and self.is_run([rest[-1], source.cards[-count]])
            return 0 if joined else 30
        return 5 if target.kind == CELL and self.room(target) > 2 else 1


class Spider(Solitaire):
    COLUMNS, WIN = 10, 104

    def set_rules(self, suits=1):
        self.suits = suits

    def lay_out(self, deck):
        dice = random.Random(self.seed)
        use = {1: "SSSS", 2: "SSHH", 4: "SHDC"}[self.suits]
        deck = [Card(rank, suit) for suit in use * 2
                for rank in range(2, 15)]
        dice.shuffle(deck)
        self.add(STOCK, "stock")
        for n in range(1, 9):
            self.add(HOME, f"home {n}")
        for n in range(10):
            count = 6 if n < 4 else 5
            self.add(COLUMN, f"column {n + 1}",
                     [deck.pop() for _ in range(count)], count - 1)
        stock = self.one(STOCK)
        stock.cards, stock.covered = deck, len(deck)

    def is_run(self, cards):
        return all(low(a) == low(b) + 1 and a.suit == b.suit
                   for a, b in zip(cards, cards[1:]))

    def why_not_home(self, cards, target):
        return "A run from king to ace goes home by itself."

    def why_not_column(self, cards, target):
        top = target.top
        if top and low(top) != low(cards[0]) + 1:
            return super().why_not_column(cards, target)
        return ""

    def after_move(self, target):
        """A whole suit from king to ace goes home."""
        last = target.cards[-13:]
        if len(target.open) >= 13 and last[0].rank == KING \
                and self.is_run(last):
            del target.cards[-13:]
            home = next(p for p in self.of(HOME) if not p.cards)
            home.cards = last[::-1]
            self.tell("suit done", target, last[0].suit)
            self.uncover(target)

    def draw(self):
        """One card for each column."""
        stock = self.one(STOCK)
        if self.state != "play":
            return False
        if not stock.cards:
            self.tell("refused", "The stock is empty.")
            return False
        if any(not p.cards for p in self.of(COLUMN)):
            self.tell("refused", "First put a card in each empty column.")
            return False
        self.remember()
        for pile in self.of(COLUMN):
            pile.cards.append(stock.cards.pop())
        stock.covered = len(stock.cards)
        self.moves += 1
        self.tell("dealt row", len(stock.cards) // 10)
        for pile in self.of(COLUMN):
            self.after_move(pile)
        self.check_end()
        return True

    def hidden_help(self):
        return bool(self.one(STOCK).cards)

    def other_worth(self, move):
        source, count, target = move
        if target.top is None:
            return 2
        same = target.top.suit == source.cards[-count].suit
        rest = source.cards[:-count]
        joined = rest and self.is_run([rest[-1], source.cards[-count]])
        return 0 if joined else 35 if same else 20
