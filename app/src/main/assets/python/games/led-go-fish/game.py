"""The rules of Go Fish, and the computer's play.

This file knows nothing about sound, pictures or the keyboard.
"""
from cardplay import CardGame
from cards import Card, new_deck
from players import OVER

PLAY = "play"
SHORT = (14, 13, 12, 11, 10, 9, 8)       # the ranks of the short deck
REMEMBERS = (0.25, 0.7, 1.0)             # how much of what it heard


class GoFish(CardGame):
    """public is what everybody at the table knows: public[seat][rank] is
    how many cards of that rank the player has at least. 0 means that the
    player had none when somebody asked, and drew nothing since.
    """

    def __init__(self, names=("You", "Ada"), humans=(0,), seed=0, level=1,
                 pace=0.8, short=False) -> None:
        super().__init__(names, humans, seed, level, pace)
        self.deck = [c for c in new_deck(self.dice)
                     if not short or c.rank in SHORT]
        self.all_books = len(self.deck) // 4
        each = 7 if len(names) < 4 else 5
        self.hands = [[self.deck.pop() for _ in range(each)] for _ in names]
        self.books: list[list[int]] = [[] for _ in names]
        self.public: list[dict[int, int]] = [{} for _ in names]
        self.asks: list[tuple] = []      # (who, whom, rank, how many)
        self.tell("dealt", each)
        for seat in range(len(names)):
            self.lay_down(seat)
        self.start(self.dice.randrange(len(names)))

    def has(self, seat: int, rank: int) -> list[Card]:
        return [c for c in self.hands[seat] if c.rank == rank]

    def ranks(self, seat: int) -> list[int]:
        """What this player may ask for, ace first."""
        return sorted({c.rank for c in self.hands[seat]},
                      key=lambda r: r % 14)

    # ---- a turn ----------------------------------------------------------
    def start(self, seat: int) -> None:
        """The first player from here on who can do something."""
        for _ in self.names:
            if not self.hands[seat] and self.deck:
                self.draw(seat, True)    # an empty hand draws one card
            if self.hands[seat]:
                self.turn(seat)
                return
            seat = (seat + 1) % len(self.names)
        self.finish()

    def ask(self, whom: int, rank: int) -> bool:
        seat = self.actor
        if self.state != PLAY or whom == seat or not (
                0 <= whom < len(self.names)) or not self.has(seat, rank):
            self.tell("bad ask", whom, rank)
            return False
        got = self.has(whom, rank)
        self.asks.append((seat, whom, rank, len(got)))
        self.tell("ask", seat, whom, rank)
        known = self.public[seat]
        known[rank] = max(1, known.get(rank, 0)) + len(got)
        self.public[whom][rank] = 0
        again = bool(got)
        if got:
            self.hands[whom] = [c for c in self.hands[whom]
                                if c not in got]
            self.hands[seat] += got
            self.tell("got", seat, whom, got)
        else:
            self.tell("go fish", seat, whom, rank)
            one = self.draw(seat)
            if one and one.rank == rank:
                known[rank] += 1         # it is shown to everybody
                self.tell("lucky", seat, one)
                again = True
        self.lay_down(seat)
        self.start(seat if again else (seat + 1) % len(self.names))
        return True

    def draw(self, seat: int, empty: bool = False) -> Card | None:
        if not self.deck:
            self.tell("no deck")
            return None
        one = self.deck.pop()
        self.hands[seat].append(one)
        known = self.public[seat]        # any rank can have come
        for rank in [r for r, count in known.items() if not count]:
            del known[rank]
        self.tell("drew", seat, one, empty)
        return one

    def lay_down(self, seat: int) -> None:
        for rank in self.ranks(seat):
            if len(self.has(seat, rank)) == 4:
                self.hands[seat] = [c for c in self.hands[seat]
                                    if c.rank != rank]
                self.books[seat].append(rank)
                for known in self.public:
                    known.pop(rank, None)
                self.tell("book", seat, rank)

    def finish(self) -> None:
        self.actor, self.state = None, OVER
        most = max(map(len, self.books))
        self.tell("game over", [s for s, b in enumerate(self.books)
                                if len(b) == most])

    # ---- the computer ----------------------------------------------------
    def choose(self, seat: int) -> None:
        """It uses its own cards and what everybody heard."""
        options = []
        for rank in self.ranks(seat):
            mine = len(self.has(seat, rank))
            for whom in range(len(self.names)):
                if whom == seat:
                    continue
                count = self.public[whom].get(rank)
                if self.dice.random() > REMEMBERS[self.level]:
                    count = None         # forgotten
                value = (mine * 0.6 if count is None else
                         10 + count + mine if count else -5)
                if not count:            # asked a short time ago?
                    value -= self.lately(whom, rank) * REMEMBERS[self.level]
                if not len(self.hands[whom]):
                    value -= 8
                options.append((value + self.dice.random() * 0.5, whom,
                                rank))
        _, whom, rank = max(options)
        self.ask(whom, rank)

    def lately(self, whom: int, rank: int) -> float:
        """High if somebody asked this player for this rank just now."""
        for age, ask in enumerate(reversed(self.asks)):
            if ask[1:3] == (whom, rank):
                return max(0.0, 3 - 0.25 * age)
        return 0.0
