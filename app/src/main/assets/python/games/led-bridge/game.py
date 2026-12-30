"""The rules of contract bridge: deals, contracts, scores and the computer.

This file knows nothing about sound, pictures or the keyboard.
"""
import random
from bisect import bisect_right

from bidding import STANDARD, Auction, Contract, choose
from cardplay import BETWEEN
from cards import ACE, SUITS, Card, in_order, new_deck
from players import OVER
from tricks import Sim, TrickGame

SOUTH, WEST, NORTH, EAST = range(4)
SEATS = ("South", "West", "North", "East")
BID = "bid"
DUPLICATE, RUBBER = "duplicate", "rubber"
DECLARE, DEFEND, CALLS = "declare", "defend", "calls"
# the difference in points from which each number of IMPs counts
IMPS = (20, 50, 90, 130, 170, 220, 270, 320, 370, 430, 500, 600, 750, 900,
        1100, 1300, 1500, 1750, 2000, 2250, 2500, 3000, 3500, 4000)


def imps(difference: int) -> int:
    count = bisect_right(IMPS, abs(difference))
    return count if difference > 0 else -count


# ---- scores --------------------------------------------------------------
def trick_points(contract: Contract) -> int:
    """What the tricks that were bid are worth."""
    each = 20 if contract.denom in "CD" else 30
    first = 10 if contract.denom == "N" else 0
    return (each * contract.level + first) * contract.times


def bonuses(contract: Contract, vulnerable: bool, tricks: int) -> int:
    """Overtricks, slams and the 50 for a doubled contract that was made."""
    over = tricks - contract.level - 6
    each = (20 if contract.denom in "CD" else 30) if contract.times == 1 \
        else (100 if vulnerable else 50) * contract.times
    slam = {6: 750 if vulnerable else 500,
            7: 1500 if vulnerable else 1000}.get(contract.level, 0)
    return over * each + slam + {1: 0, 2: 50, 4: 100}[contract.times]


def penalty(contract: Contract, vulnerable: bool, down: int) -> int:
    if contract.times == 1:
        return down * (100 if vulnerable else 50)
    steps = (200, 300, 300) if vulnerable else (100, 200, 200)
    return sum(steps[i] if i < 3 else 300
               for i in range(down)) * contract.times // 2


def score(contract: Contract, vulnerable: bool, tricks: int) -> int:
    """The score of one duplicate board for the declarer's side."""
    if tricks < contract.level + 6:
        return -penalty(contract, vulnerable, contract.level + 6 - tricks)
    below = trick_points(contract)
    game = (500 if vulnerable else 300) if below >= 100 else 50
    return below + game + bonuses(contract, vulnerable, tricks)


def board_dealer(number: int) -> int:
    """Board 1 is dealt by north, and then clockwise."""
    return (NORTH + number - 1) % 4


def board_vulnerable(number: int) -> tuple[bool, bool]:
    """(north and south, east and west), in turns of 16 boards."""
    number = (number - 1) % 16
    both = "none", "ns", "ew", "all"
    now = both[(number + number // 4) % 4]
    return now in ("ns", "all"), now in ("ew", "all")


def honors(hands: list[list[Card]], denom: str) -> tuple[int, int] | None:
    """(seat, points) for four or five honors in one hand, in rubber."""
    for seat, hand in enumerate(hands):
        if denom == "N":
            if sum(c.rank == ACE for c in hand) == 4:
                return seat, 150
        else:
            count = sum(c.suit == denom and c.rank >= 10 for c in hand)
            if count >= 4:
                return seat, 150 if count == 5 else 100
    return None


class Rubber:
    """The sheet of rubber bridge. Sides: 0 north and south, 1 the others.
    """

    def __init__(self) -> None:
        self.below, self.above = [0, 0], [0, 0]
        self.games, self.tricks = [0, 0], [0, 0]
        self.over = False

    def vulnerable(self, side: int) -> bool:
        return self.games[side] > 0

    @property
    def totals(self) -> list[int]:
        return [self.tricks[s] + self.above[s] for s in (0, 1)]

    def enter(self, contract: Contract, tricks: int) -> str:
        """Write down a hand. Returns "", "game" or "rubber"."""
        side = contract.declarer % 2
        vulnerable = self.vulnerable(side)
        if tricks < contract.level + 6:
            self.above[1 - side] += penalty(
                contract, vulnerable, contract.level + 6 - tricks)
            return ""
        worth = trick_points(contract)
        self.below[side] += worth
        self.tricks[side] += worth
        self.above[side] += bonuses(contract, vulnerable, tricks)
        if self.below[side] < 100:
            return ""
        self.games[side] += 1
        self.below = [0, 0]
        if self.games[side] < 2:
            return "game"
        self.above[side] += 500 if self.games[1 - side] else 700
        self.over = True
        return "rubber"


# ---- the computer's cards ------------------------------------------------
class BridgeSim(Sim):
    """Simple rules for each card, for declarer and for the defence."""
    declarer = 0

    def policy(self, options: list[Card]) -> Card:
        low = min(options, key=self.cheap)
        if not self.trick:
            return self.lead(options)
        winning = self.winning()
        partner = (self.due + 2) % 4
        takers = [c for c in options if self.beats(c)]
        place = len(self.trick)
        if not takers:
            return low
        best = next(c for s, c in self.trick if s == winning)
        if winning == partner and (place == 3 or self.master(best)
                                   or best.suit == self.trump):
            return low
        led = self.trick[0][1].suit
        cheap = min(takers, key=self.cheap)
        if place == 3:
            return cheap
        if options[0].suit != led:       # trump it
            return cheap
        top = max(takers, key=lambda c: c.rank)
        if place == 1:                   # second hand plays low
            if self.master(top) and (self.trick[0][1].rank >= 10
                                     or self.due % 2 == self.declarer % 2):
                return top if self.trump else low
            return low if top.rank < 14 or self.trump == "" else top
        # third hand: win, or force out something high
        if winning == partner and best.rank >= top.rank - 1:
            return low
        run = [c for c in takers if all(
            Card(r, c.suit) in takers or Card(r, c.suit) in self.gone
            for r in range(c.rank + 1, top.rank))]
        return min(run, key=lambda c: c.rank)

    def cheap(self, one: Card) -> tuple:
        """Low cards go first, and no trumps."""
        length = sum(c.suit == one.suit for c in self.hands[self.due])
        return one.suit == self.trump, one.rank, -length

    def lead(self, options: list[Card]) -> Card:
        mine = self.hands[self.due]
        other = (self.due + 2) % 4
        long = {s: [c for c in mine if c.suit == s] for s in SUITS}
        offence = self.due % 2 == self.declarer % 2
        out = [c for c in map(lambda r: Card(r, self.trump), range(2, 15))
               if self.trump and c not in self.gone and c not in mine
               and not (other in self.open and c in self.hands[other])]
        masters = [c for c in options if self.master(c)]
        if offence and self.trump and out:
            trumps = long[self.trump]
            if trumps:                   # draw their trumps
                top = trumps[0] if trumps[0].rank > trumps[-1].rank \
                    else max(trumps)
                return top if self.master(top) else min(trumps)
        sure = [c for c in masters if c.suit != self.trump or offence]
        if sure and (offence or len(self.gone) > 26):
            return min(sure, key=lambda c: (len(long[c.suit]), -c.rank))

        def worth(suit):
            held = long[suit]
            if not held or suit == self.trump and not offence:
                return -9
            ranks = sorted((c.rank for c in held), reverse=True)
            row = len(ranks) > 1 and ranks[0] - ranks[1] == 1 \
                and ranks[0] > 10
            count = len(held)
            if self.trump and not offence and count == 1:
                return 4.5               # hope to trump later
            help_ = 0
            if other in self.open:
                help_ = max((c.rank - 9 for c in self.hands[other]
                             if c.suit == suit), default=-1)
            under = self.trump and ranks[0] == 14 and not row
            return count + 2 * row + help_ - 3 * bool(under)
        suit = max(SUITS, key=worth)
        held = sorted(long[suit], key=lambda c: -c.rank)
        if not held:
            return min(options, key=self.cheap)
        if len(held) > 1 and held[0].rank > 10 \
                and held[0].rank - held[1].rank == 1:
            return held[0]
        return held[3] if len(held) > 3 else held[-1]

    def value(self, seat):
        return self.won[seat] + self.won[(seat + 2) % 4]


class Bridge(TrickGame):
    """A session: some boards of duplicate, or one rubber."""
    SIM = BridgeSim

    def __init__(self, humans=(0,), seed=0, level=1, pace=0.8,
                 scoring=DUPLICATE, boards=4, system=STANDARD,
                 want="", partner_plays=True, compare=False,
                 deals: int | None = None) -> None:
        super().__init__(SEATS, humans, seed, level, pace)
        self.scoring, self.boards, self.system = scoring, boards, system
        self.want, self.partner_plays = want, partner_plays
        self.compare = compare
        self.source = deals if deals is not None else seed
        self.totals = [0, 0]
        self.imps = 0
        self.rubber = Rubber()
        self.number = 0
        self.replay = False
        self.results: list[tuple] = []
        self.new_board()

    # ---- a new deal ------------------------------------------------------
    @property
    def vulnerable(self) -> tuple[bool, bool]:
        if self.scoring == RUBBER:
            return self.rubber.vulnerable(0), self.rubber.vulnerable(1)
        return board_vulnerable(self.number)

    def new_board(self, again: bool = False) -> None:
        if not again:
            self.number += 1
            self.dealt = self.find_deal()
        self.replay = again
        self.hands = [hand[:] for hand in self.dealt]
        self.trick, self.last, self.won = [], [], [0] * 4
        self.gone, self.open = set(), set()
        self.contract: Contract | None = None
        self.trump, self.result = "", None
        self.auction = Auction(self.dealer)
        self.state = BID
        self.tell("dealt", self.number, self.dealer)
        if self.want in (DECLARE, DEFEND):
            while not self.auction.over:
                seat = self.auction.turn
                self.auction.calls.append(self.advice(seat).call)
            self.end_auction()
        else:
            self.turn(self.auction.turn)

    @property
    def dealer(self) -> int:
        return board_dealer(self.number)

    def find_deal(self) -> list[list[Card]]:
        """The cards of a board depend only on the seed and its number."""
        dice = random.Random(f"{self.source} {self.number}")
        me = min(self.humans, default=SOUTH)
        for _ in range(400):
            deck = new_deck(dice)
            hands = [in_order(deck[seat::4]) for seat in range(4)]
            if self.want not in (DECLARE, DEFEND):
                break
            auction = Auction(self.dealer)
            while not auction.over:
                auction.calls.append(choose(hands[auction.turn], auction,
                                            self.system).call)
            contract = auction.contract
            if contract and (contract.declarer == me if self.want == DECLARE
                             else (contract.declarer - me) % 2):
                break
        return hands

    # ---- the auction -----------------------------------------------------
    def advice(self, seat: int):
        """What the computer would call with this hand."""
        return choose(self.hands[seat], self.auction, self.system)

    def call(self, call: str) -> bool:
        if self.state != BID or not self.auction.allows(call):
            self.tell("bad call", call)
            return False
        seat = self.auction.turn
        rule = self.advice(seat) if self.want == CALLS \
            and seat in self.humans else None
        self.auction.calls.append(call)
        self.tell("called", seat, call)
        if rule:
            self.tell("advice", call, rule)
        if self.auction.over:
            self.end_auction()
        else:
            self.turn(self.auction.turn)
        return True

    def end_auction(self) -> None:
        self.contract = self.auction.contract
        self.actor = None
        if self.contract is None:
            self.tell("passed out")
            self.board_over(0)
            return
        self.tell("contract", self.contract)
        if self.want == CALLS:
            self.next_or_end()
            return
        self.trump = self.contract.denom.replace("N", "")
        self.start_tricks((self.contract.declarer + 1) % 4)

    # ---- the play --------------------------------------------------------
    @property
    def dummy(self) -> int:
        return (self.contract.declarer + 2) % 4 if self.contract else -1

    def controller(self, seat):
        """The declarer plays the cards of dummy."""
        if self.contract is None or seat % 2 != self.contract.declarer % 2:
            return seat
        declarer = self.contract.declarer
        if declarer not in self.humans and self.dummy in self.humans \
                and not self.partner_plays:
            return self.dummy            # a person plays for the computer
        return declarer

    def card_played(self, seat, one):
        if not self.open:
            self.open = {self.dummy}
            self.tell("dummy", self.dummy)

    def view(self, seat):
        """The declarer sees dummy. Dummy's cards are chosen by declarer."""
        hands = [self.hands[s] if s == seat or s in self.open else []
                 for s in range(4)]
        sim = self.SIM(hands, self.trick, self.due, self.trump, self.won,
                       self.gone | {c for _, c in self.trick}, self.open)
        sim.declarer = self.contract.declarer
        return sim

    def play_over(self):
        declarer = self.contract.declarer
        self.board_over(self.won[declarer] + self.won[self.dummy])

    def tricks_of(self, side: int) -> int:
        return self.won[side] + self.won[side + 2]

    # ---- the end of a board ----------------------------------------------
    def board_over(self, tricks: int) -> None:
        self.actor = None
        contract, step = self.contract, ""
        got = 0                          # for north and south
        if contract:
            side = contract.declarer % 2
            got = score(contract, self.vulnerable[side], tricks)
            got = -got if side else got
        self.result = contract, tricks, got
        other = None
        if not self.replay:
            if self.scoring == RUBBER:
                if contract:
                    step = self.rubber.enter(contract, tricks)
                    extra = honors(self.dealt, contract.denom)
                    if extra:
                        self.rubber.above[extra[0] % 2] += extra[1]
                        self.tell("honors", *extra)
                self.totals = self.rubber.totals
            else:
                self.totals[got < 0] += abs(got)
                if self.compare:
                    other = self.computer_table()
                    self.imps += imps(got - other)
            self.results.append((self.number, contract, tricks, got, other))
        self.tell("board over", contract, tricks, got, step, other)
        self.next_or_end()

    def next_or_end(self) -> None:
        over = (self.rubber.over if self.scoring == RUBBER
                else self.number >= self.boards)
        self.state = BETWEEN
        if over and not self.replay:
            self.state = OVER
            self.tell("game over")
        elif over:
            self.tell("replay over")

    def go_on(self) -> None:
        if self.replay and self.scoring != RUBBER \
                and self.number >= self.boards:
            self.state = OVER
            self.tell("game over")
        elif self.state == BETWEEN:
            self.new_board()

    def play_again(self) -> None:
        """The same board once more. It does not count."""
        if self.state == BETWEEN:
            self.new_board(again=True)

    def computer_table(self) -> int:
        """Four computer players of regular strength play the same board."""
        other = Bridge((), 1, 1, 0.01, boards=1, system=self.system)
        other.number = self.number - 1
        other.boards = self.number
        other.take_events()
        other.find_deal = lambda: self.dealt
        other.new_board()
        other.AT_ONCE = True
        while other.state not in (OVER, BETWEEN):
            other.wait = 0.0
            if other.thoughts:
                other.tick()
            elif other.actor is None:
                other.step()
            else:
                other.choose(other.actor)
        return other.result[2]

    # ---- the computer ----------------------------------------------------
    def choose(self, seat):
        if self.state == BID:
            self.call(self.advice(seat).call)
        else:
            super().choose(seat)


def tricks_text(count: int) -> str:
    """How a contract ended."""
    if count == 0:
        return "just made"
    return (f"made with {count} over" if count > 0
            else f"{-count} down")


