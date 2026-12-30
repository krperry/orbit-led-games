"""The auction of bridge, and how the computer bids.

Every call of the computer comes from a list of rules. A rule says which
hand it needs, so the same list also tells what a call of the others means.
Nobody ever looks at another hand.
"""
from dataclasses import dataclass, field
from typing import Callable, NamedTuple

from cards import ACE, SUIT_NAMES, SUITS, Card

PASS, DOUBLE, REDOUBLE = "P", "X", "XX"
DENOMS = "CDHSN"                         # from the lowest to the highest
DENOM_NAMES = {**SUIT_NAMES, "N": "no-trump"}
BIDS = [f"{level}{denom}" for level in range(1, 8) for denom in DENOMS]
SIMPLE, STANDARD = "natural", "with conventions"


def call_name(call: str) -> str:
    if call in (PASS, DOUBLE, REDOUBLE):
        return {PASS: "pass", DOUBLE: "double", REDOUBLE: "redouble"}[call]
    name = DENOM_NAMES[call[1]]
    if call[0] == "1" and call[1] != "N":
        name = name[:-1]
    return f"{call[0]} {name}"


class Contract(NamedTuple):
    declarer: int
    level: int
    denom: str
    times: int                           # 1, or 2 doubled, 4 redoubled

    @property
    def name(self) -> str:
        return call_name(f"{self.level}{self.denom}") + {
            1: "", 2: " doubled", 4: " redoubled"}[self.times]


class Auction:
    """The calls in order, and which calls are allowed."""

    def __init__(self, dealer: int, calls: tuple[str, ...] = ()) -> None:
        self.dealer, self.calls = dealer, list(calls)

    def seat(self, number: int) -> int:
        return (self.dealer + number) % 4

    @property
    def turn(self) -> int:
        return self.seat(len(self.calls))

    @property
    def last_bid(self) -> tuple[int, str] | None:
        for i in range(len(self.calls) - 1, -1, -1):
            if self.calls[i] in BIDS:
                return self.seat(i), self.calls[i]
        return None

    @property
    def times(self) -> int:
        for call in reversed(self.calls):
            if call == REDOUBLE:
                return 4
            if call == DOUBLE:
                return 2
            if call in BIDS:
                return 1
        return 1

    def allows(self, call: str) -> bool:
        if self.over:
            return False
        if call == PASS:
            return True
        last = self.last_bid
        if call in BIDS:
            return last is None or BIDS.index(call) > BIDS.index(last[1])
        if last is None:
            return False
        theirs = (last[0] - self.turn) % 2 == 1
        if call == DOUBLE:
            return theirs and self.times == 1
        return call == REDOUBLE and not theirs and self.times == 2

    def allowed(self) -> list[str]:
        return [c for c in (PASS, DOUBLE, REDOUBLE, *BIDS) if self.allows(c)]

    @property
    def over(self) -> bool:
        passes = 0
        for call in reversed(self.calls):
            if call != PASS:
                break
            passes += 1
        return passes >= (4 if passes == len(self.calls) else 3)

    @property
    def contract(self) -> Contract | None:
        """The last bid. The first of that side to name it is declarer."""
        last = self.last_bid
        if last is None:
            return None
        seat, bid = last
        for i, call in enumerate(self.calls):
            if call in BIDS and call[1] == bid[1] and (
                    self.seat(i) - seat) % 2 == 0:
                return Contract(self.seat(i), int(bid[0]), bid[1],
                                self.times)
        raise AssertionError("a bid without a bidder")

    def cheapest(self, denom: str) -> int:
        """The lowest level at which this can be bid now."""
        return next((level for level in range(1, 8)
                     if self.allows(f"{level}{denom}")), 9)


# ---- a hand --------------------------------------------------------------
def high(hand: list[Card]) -> int:
    """Ace 4, king 3, queen 2, jack 1."""
    return sum(max(0, c.rank - 10) for c in hand)


def lengths(hand: list[Card]) -> dict[str, int]:
    return {suit: sum(c.suit == suit for c in hand) for suit in SUITS}


def is_balanced(hand: list[Card]) -> bool:
    long = sorted(lengths(hand).values())
    return long[0] >= 2 and long[1] >= 3 or long in ([2, 3, 4, 4],
                                                     [3, 3, 3, 4])


def points(hand: list[Card], fit: bool = False) -> int:
    """High cards, and one for each card over four in a suit. With a fit it
    is short suits that count: a void 3, one card 2, two cards 1."""
    long = lengths(hand).values()
    return high(hand) + (sum(max(0, 3 - n) for n in long) if fit else
                         sum(max(0, n - 4) for n in long))


def stops(hand: list[Card], suit: str) -> bool:
    """An ace, a guarded king, or a queen with two more cards."""
    mine = [c.rank for c in hand if c.suit == suit]
    return bool(mine) and max(mine) + len(mine) >= 15


def opening_suit(hand: list[Card]) -> str:
    """The longest suit. A major needs five cards."""
    long = lengths(hand)
    for suit in "SH":
        if long[suit] >= 5 and long[suit] == max(long.values()):
            return suit
    if long["D"] >= 4 and long["D"] >= long["C"]:
        return "D"
    if long["C"] >= 3 and long["C"] >= long["D"]:
        return "C"
    return "S" if long["S"] >= 5 else "H" if long["H"] >= 5 else "D"


def for_takeout(hand: list[Card], suits: list[str]) -> str:
    """The longest of these, and of two the higher one."""
    long = lengths(hand)
    return max(suits, key=lambda s: (long[s], DENOMS.index(s)), default="")


def longest_new(hand: list[Card], suits: list[str]) -> str:
    """The longest of these. Of two with five the higher, of two with four
    the lower."""
    long = lengths(hand)
    best = max((long[s] for s in suits), default=0)
    same = [s for s in suits if long[s] == best]
    if not same:
        return ""
    return (max if best >= 5 else min)(same, key=DENOMS.index)


# ---- rules ---------------------------------------------------------------
@dataclass
class Rule:
    call: str
    low: int = 0
    most: int = 40
    long: dict[str, int] = field(default_factory=dict)   # at least
    balanced: bool = False
    forcing: bool = False
    fit: bool = False                    # count short suits, not long ones
    cards_only: bool = False             # count high cards only
    note: str = ""
    test: Callable[[list[Card]], bool] | None = None
    kind: str = ""                       # takeout, aces, answer

    def suits(self, hand: list[Card]) -> bool:
        count = high(hand) if self.cards_only else points(hand, self.fit)
        long = lengths(hand)
        return (self.low <= count <= self.most
                and all(long[s] >= n for s, n in self.long.items())
                and (not self.balanced or is_balanced(hand))
                and (self.test is None or self.test(hand)))

    @property
    def words(self) -> str:
        """What the call tells."""
        found = []
        if self.most >= 38:
            if self.low:
                found.append(f"{self.low} points or more")
        elif self.low:
            found.append(f"{self.low} to {self.most} points")
        else:
            found.append(f"up to {self.most} points")
        found += [f"at least {n} {SUIT_NAMES[s]}"
                  for s, n in self.long.items() if n > 2]
        if self.balanced:
            found.append("an even hand")
        if self.note:
            found.append(self.note)
        if self.forcing:
            found.append("partner should not pass")
        return ", ".join(found) or "nothing special"


@dataclass
class Shown:
    """What a player has told with the calls so far."""
    low: int = 0
    most: int = 40
    long: dict[str, int] = field(default_factory=lambda: dict.fromkeys(
        SUITS, 0))
    forcing: bool = False                # the last call
    kind: str = ""                       # of the last call
    named: list[str] = field(default_factory=list)   # suits, as bid
    bids: int = 0
    aces: int | None = None

    def hear(self, call: str, rule: Rule | None) -> None:
        self.forcing, self.kind = False, ""
        if call in BIDS:
            self.bids += 1
        if rule is None:                 # somebody bids in another way
            if call in BIDS and call[1] != "N":
                self.long[call[1]] = max(self.long[call[1]], 4)
                self.named.append(call[1])
                self.low = max(self.low, min(self.most, 6))
            return
        self.low = max(self.low, min(rule.low, self.most))
        self.most = max(self.low, min(self.most, rule.most))
        for suit, count in rule.long.items():
            self.long[suit] = max(self.long[suit], count)
        if rule.balanced:
            for suit in SUITS:
                self.long[suit] = max(self.long[suit], 2)
        self.forcing, self.kind = rule.forcing, rule.kind
        if call in BIDS and call[1] in rule.long:
            self.named.append(call[1])
        if rule.kind == "answer":
            self.aces = "CDHS".index(call[1])


def hear_all(auction: Auction, system: str
             ) -> tuple[list[Shown], list[Rule | None]]:
    """Go through the calls: what each player showed, and by which rule."""
    shown, used = [Shown() for _ in range(4)], []
    so_far = Auction(auction.dealer)
    for call in auction.calls:
        seat = so_far.turn
        rule = next((r for r in rules_for(so_far, shown, system)
                     if r.call == call), None)
        shown[seat].hear(call, rule)
        used.append(rule)
        so_far.calls.append(call)
    return shown, used


def choose(hand: list[Card], auction: Auction, system: str = STANDARD
           ) -> Rule:
    """The first rule that fits the hand."""
    shown, _ = hear_all(auction, system)
    for rule in rules_for(auction, shown, system):
        if auction.allows(rule.call) and rule.suits(hand):
            return rule
    return Rule(PASS)


# ---- which rules hold now ------------------------------------------------
def rules_for(auction: Auction, shown: list[Shown], system: str
              ) -> list[Rule]:
    seat = auction.turn
    me, partner = shown[seat], shown[(seat + 2) % 4]
    ours = [(auction.seat(i), c) for i, c in enumerate(auction.calls)
            if c not in (PASS,) and auction.seat(i) % 2 == seat % 2]
    theirs = [c for i, c in enumerate(auction.calls)
              if c in BIDS and auction.seat(i) % 2 != seat % 2]
    if not ours:
        if not theirs:
            return openings(len(auction.calls))
        return overcalls(auction, theirs, partner)
    first = next((c for _, c in ours if c in BIDS), "")
    if me.bids == 0 and partner.bids == 1 and not any(
            s == seat for s, _ in ours):
        opened = next(c for c in auction.calls if c in BIDS) == first
        if first == "2C" and opened:
            return after_two_clubs()
        if first in ("1N", "2N") and (opened or first == "1N"):
            return [r for r in after_no_trump(int(first[0]), system)
                    if auction.allows(r.call)]
        if opened and first[0] == "1":
            return responses(auction, first[1], bool(theirs))
    if partner.kind == "takeout" and me.bids == 0:
        return after_takeout(auction, theirs)
    if partner.kind == "transfer" and auction.calls[-1] == PASS:
        return [Rule(next_suit(auction), note="as partner asked")]
    if partner.kind == "stayman" and auction.calls[-1] == PASS:
        level = auction.last_bid[1][0]
        return [Rule(f"{level}H", long={"H": 4}),
                Rule(f"{level}S", long={"S": 4}),
                Rule(f"{level}D", note="no major suit with four cards")]
    return later(auction, me, partner, theirs, system)


def next_suit(auction: Auction) -> str:
    """The bid that a transfer asks for: one step higher."""
    return BIDS[BIDS.index(auction.last_bid[1]) + 1]


def openings(passes: int) -> list[Rule]:
    found = [
        Rule("2C", 22, forcing=True, note="any strong hand"),
        Rule("2N", 20, 21, balanced=True, cards_only=True),
        Rule("1N", 15, 17, balanced=True, cards_only=True,
             test=lambda h: opening_suit(h) in "CD")]
    for suit, least in (("S", 5), ("H", 5), ("D", 3), ("C", 3)):
        found.append(Rule(f"1{suit}", 13, 21, {suit: least},
                          test=lambda h, s=suit: opening_suit(h) == s))
    if passes < 3:
        for suit in "SHD":
            found.append(Rule(f"2{suit}", 6, 10, {suit: 6}, cards_only=True,
                              note="a weak hand", test=lambda h, s=suit:
                              lengths(h)[s] == 6 and good(h, s)))
        for suit in "SHDC":
            found.append(Rule(f"3{suit}", 5, 10, {suit: 7}, cards_only=True,
                              note="a weak hand"))
    return [*found, Rule(PASS, 0, 12)]


def good(hand: list[Card], suit: str) -> bool:
    """Two of the four highest cards of the suit."""
    return sum(c.rank >= 11 for c in hand if c.suit == suit) >= 2


def responses(auction: Auction, suit: str, contested: bool) -> list[Rule]:
    """Partner opened one of a suit."""
    found, major = [], suit in "HS"
    at = auction.cheapest
    if major:
        found += [Rule(f"4{suit}", 13, 16, {suit: 4}, fit=True),
                  Rule(f"3{suit}", 10, 12, {suit: 3}, fit=True),
                  Rule(f"2{suit}", 6, 9, {suit: 3}, fit=True)]
    new = [s for s in "CDHS" if s != suit]
    for level in (1, 2):
        here = [s for s in new if at(s) == level]
        for s in sorted(here, key=DENOMS.index):
            least = 4 if level == 1 or s in "CD" else 5
            found.append(Rule(
                f"{level}{s}", 6 if level == 1 else 11, 40, {s: least},
                forcing=True, test=lambda h, s=s, here=here: longest_new(
                    h, here) == s))
    if contested:
        major4 = [s for s in "HS" if s != suit and at(s) < 4]
        found.append(Rule(DOUBLE, 8, 40, dict.fromkeys(major4, 4),
                          kind="takeout", forcing=True,
                          note="for the other suits"))
    if not major:
        found += [Rule(f"3{suit}", 10, 12, {suit: 5}, fit=True),
                  Rule(f"2{suit}", 6, 9, {suit: 5}, fit=True)]
    found += [Rule("3N", 13, 17, balanced=True),
              Rule("2N", 11, 12, balanced=True),
              Rule("1N", 6, 10)]
    return [*found, Rule(PASS, 0, 9 if contested else 5)]


def after_no_trump(level: int, system: str) -> list[Rule]:
    """Partner opened one or two no-trump."""
    low = 15 if level == 1 else 20
    game, up = 25 - low, level + 1
    found = [Rule("7N", 37 - low, balanced=True, cards_only=True),
             Rule("6N", 33 - low, 36 - low, balanced=True, cards_only=True)]
    if system == STANDARD:
        found += [
            Rule(f"{up}H", 0, 40, {"S": 5}, forcing=True, kind="transfer",
                 note="a transfer to spades"),
            Rule(f"{up}D", 0, 40, {"H": 5}, forcing=True, kind="transfer",
                 note="a transfer to hearts"),
            Rule(f"{up}C", max(4, game - 2), 40, forcing=True,
                 kind="stayman", note="asks for a major suit with four "
                 "cards", test=lambda h: max(lengths(h)["H"],
                                             lengths(h)["S"]) == 4)]
    else:
        for s in "SH":
            found += [Rule(f"4{s}", game, 40, {s: 6}),
                      Rule(f"3{s}", game, 40, {s: 5}, forcing=True)]
            if level == 1:
                found.append(Rule(f"2{s}", 0, game - 3, {s: 5},
                                  note="to play"))
        if level == 1:
            found.append(Rule("2D", 0, game - 3, {"D": 5}, note="to play"))
    found.append(Rule("3N", game, 32 - low))
    if level == 1:
        found.append(Rule("2N", game - 2, game - 1))
    return [*found, Rule(PASS, 0, game - 1)]


def after_two_clubs() -> list[Rule]:
    return [Rule("2S", 8, 40, {"S": 5}, forcing=True),
            Rule("2H", 8, 40, {"H": 5}, forcing=True),
            Rule("3D", 8, 40, {"D": 5}, forcing=True),
            Rule("3C", 8, 40, {"C": 5}, forcing=True),
            Rule("2N", 8, 40, forcing=True),
            Rule("2D", 0, 7, note="waiting", forcing=True)]


def overcalls(auction: Auction, theirs: list[str], partner: Shown
              ) -> list[Rule]:
    """The others opened, and our side has said nothing yet."""
    last = theirs[-1]
    suits = [c[1] for c in theirs if c[1] != "N"]
    free = [s for s in "SHDC" if s not in suits]
    found = []
    if last == "1N" or last[1] == "N":
        found.append(Rule(DOUBLE, 16, cards_only=True, note="to beat it"))
    else:
        if last[0] == "1":
            found.append(Rule("1N", 15, 18, balanced=True, cards_only=True,
                              test=lambda h: all(stops(h, s)
                                                 for s in suits)))
        if int(last[0]) <= 3:
            found.append(Rule(
                DOUBLE, 13, 40, {s: 3 for s in free}, forcing=True,
                kind="takeout", note="partner should name a suit",
                test=lambda h: lengths(h)[last[1]] <= 2))
    for s in "SHDC":
        level = auction.cheapest(s)
        if s in suits or level > 3:
            continue
        found.append(Rule(f"{level}{s}", (8, 11, 13)[level - 1], 17,
                          {s: 5 if level < 3 else 6},
                          test=lambda h, s=s: good(h, s) and longest_new(
                              h, free) == s))
        if level == 1:
            found.append(Rule(f"2{s}", 6, 10, {s: 6}, cards_only=True,
                              note="a weak hand"))
    if last[0] in "12" and last[1] != "N":
        found.append(Rule(DOUBLE, 18, forcing=True, kind="takeout",
                          note="or a very strong hand"))
    return [*found, Rule(PASS, 0, 17)]


def after_takeout(auction: Auction, theirs: list[str]) -> list[Rule]:
    """Partner doubled and wants to hear a suit."""
    suits = {c[1] for c in theirs}
    free = [s for s in "SHDC" if s not in suits]
    forced = auction.calls[-1] == PASS
    found = []
    for s in "SH":
        if s in free:
            found.append(Rule(f"4{s}", 12, 40, {s: 5}))
    found.append(Rule("3N", 13, 40, balanced=True, test=lambda h: all(
        stops(h, s) for s in suits if s != "N")))
    for s in free:
        level = auction.cheapest(s)
        best = (lambda h, s=s: for_takeout(h, free) == s)
        found.append(Rule(f"{level + 1}{s}", 9, 12, {s: 4}, test=best))
        found.append(Rule(f"{level}{s}", 0 if forced else 6, 8, {s: 4},
                          test=best))
    level = auction.cheapest("N")
    found.append(Rule(f"{level}N", 6 + 3 * (level - 1), 11, test=lambda h:
                      all(stops(h, s) for s in suits if s != "N")))
    if forced:
        for s in sorted(free, key=lambda s: auction.cheapest(s)):
            found.append(Rule(f"{auction.cheapest(s)}{s}", 0, 40, {s: 3}))
    return [*found, Rule(PASS)]


def is_game(bid: str) -> bool:
    return int(bid[0]) >= {"N": 3, "S": 4, "H": 4, "D": 5, "C": 5}[bid[1]]


def later(auction: Auction, me: Shown, partner: Shown, theirs: list[str],
          system: str) -> list[Rule]:
    """Both know something now. Add partner's points to one's own."""
    def need(total):
        return max(0, total - partner.low)
    last_seat, last = auction.last_bid
    ours = last_seat % 2 == auction.turn % 2
    forced = partner.forcing and auction.calls[-1] == PASS
    done = ours and is_game(last)        # we have a game
    at, found = auction.cheapest, []
    suits = {c[1] for c in theirs if c[1] != "N"}
    fits = {s: max(0, 8 - partner.long[s]) for s in "SHDC"
            if partner.long[s] >= 2}

    def safe(hand):
        return all(stops(hand, s) for s in suits)
    # aces
    if partner.kind == "aces" and auction.calls[-1] == PASS:
        return [Rule(f"5{'CDHS'[n % 4]}", kind="answer", note=(
            "no ace or four" if not n else
            f"{n} ace{'s' * (n > 1)}"), test=lambda h, n=n: sum(
                c.rank == ACE for c in h) % 4 == n) for n in range(4)]
    trumps = [s for s in fits if s in partner.named or s in me.named]
    if partner.kind == "answer":
        s = max(trumps or "S", key=lambda s: partner.long[s] + me.long[s])

        def enough(hand, missing):
            return sum(c.rank == ACE for c in hand) + (
                partner.aces or 0) >= 4 - missing
        return [Rule(f"7{s}", need(37), test=lambda h: enough(h, 0)),
                Rule(f"6{s}", test=lambda h: enough(h, 1)),
                Rule(f"5{s}", note="two aces are missing"), Rule(PASS)]
    # slams
    if not (ours and int(last[0]) >= 6):
        for s in trumps:
            if system == STANDARD and at("N") <= 4 and last != "4N":
                found.append(Rule("4N", need(33), 40, forcing=True,
                                  kind="aces", fit=True, note="asks for "
                                  "aces", test=lambda h, s=s: lengths(h)[s]
                                  >= fits[s]))
            else:
                found.append(Rule(f"6{s}", need(33), 40, {s: fits[s]},
                                  fit=True))
        found.append(Rule("6N", need(33), 40, cards_only=True,
                          test=safe))
    if not ours:                         # is their contract too high?
        found.append(Rule(DOUBLE, need(23 if int(last[0]) >= 4 else 26), 40,
                          note="to beat it", test=lambda h: lengths(h).get(
                              last[1], 3) >= 3))
    if done and not (last == "3N"):
        return [*found, Rule(PASS)]
    # games
    for s in "SH":
        if s in fits:
            found.append(Rule(f"4{s}", need(25), 40, {s: fits[s]}, fit=True))
    if done:                             # three no-trump is good enough
        return [*found, Rule(PASS)]
    found.append(Rule("3N", need(25), 40, test=safe))
    for s in "DC":
        if s in fits:
            found.append(Rule(f"5{s}", need(28), 40, {
                s: fits[s] + 1}, fit=True, test=lambda h: not safe(h)))
    # try for a game
    if partner.most + need(25) > 25:
        for s in "SH":
            if s in fits and at(s) <= 3:
                found.append(Rule(f"3{s}", need(23), max(0, need(25) - 1),
                                  {s: fits[s]}, fit=True,
                                  note="partner may go on"))
        if at("N") == 2:
            found.append(Rule("2N", need(23), max(0, need(25) - 1),
                              test=safe, note="partner may go on"))
    # a second suit, the first one again, or partner's
    opener = me.bids > 0 and partner.bids <= 1
    for s in "SHDC":
        if s in fits and partner.long[s] >= 4 and s in partner.named \
                and at(s) <= 2 and not (ours and last[1] == s):
            found.append(Rule(f"{at(s)}{s}", 0, 40, {s: fits[s]}, fit=True))
    if at("N") == 1:
        found.append(Rule("1N", 0, 15, balanced=True, test=safe))
    lowest = me.named[0] if me.named else ""
    for s in "CDHS":
        if s in me.named or s in partner.named or s in suits or at(s) > 3:
            continue
        higher = bool(lowest) and at(s) >= 2 and (
            DENOMS.index(s) > DENOMS.index(lowest))
        low = need(26) if at(s) == 3 else 16 if higher else 0
        found.append(Rule(f"{at(s)}{s}", low, 40, {s: 4},
                          forcing=not opener or low > 15 or me.low >= 22,
                          test=lambda h, s=s: not is_balanced(h)
                          or at(s) == 1))
    for s in me.named[:1]:
        if at(s) <= 2:
            found += [Rule(f"3{s}", 16, 19, {s: 6}),
                      Rule(f"{at(s)}{s}", 0, 40 if me.low >= 22 else 15,
                           {s: 6}, forcing=me.low >= 22)]
        elif at(s) == 3:
            found.append(Rule(f"3{s}", need(22), 40, {s: 6}))
    if ours and last[1] in partner.named[1:] and at(partner.named[0]) <= 2:
        s = partner.named[0]
        found.append(Rule(f"{at(s)}{s}", 0, 11, {s: 2}, note="back to the "
                          "first suit"))
    if at("N") == 2:
        found.append(Rule("2N", max(18 if opener else 0, need(23)), 40,
                          test=safe))
    if forced:                           # something must be said
        for s in sorted(partner.named + me.named, key=at):
            if at(s) <= 4:
                found.append(Rule(f"{at(s)}{s}", 0, 40, {
                    s: 5 if s in me.named else 3}))
        found.append(Rule(f"{min(7, at('N'))}N", note="nothing better"))
    return [*found, Rule(PASS)]
