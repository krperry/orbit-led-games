"""The rules of Spades for partners, and the computer's play.

This file knows nothing about sound, pictures or the keyboard. Team 0 is
south and north, team 1 is west and east.
"""
from dataclasses import dataclass

from cardplay import BETWEEN
from cards import ACE, KING, QUEEN, SUITS, Card
from players import OVER
from tricks import Sim, TrickGame, follow

BID, SEATS = "bid", ("South", "West", "North", "East")
TEAMS = ("South and North", "West and East")
NIL, BLIND = 0, -1                       # a blind nil is bid before looking
BLIND_BEHIND = 100                       # so far behind, or it is forbidden


@dataclass(frozen=True)
class Rules:
    target: int = 500
    blind: bool = False                  # is blind nil allowed?
    bags: bool = True                    # does the tenth bag cost 100?


@dataclass
class TeamScore:
    """What one team gets for a hand, part by part."""
    parts: list[tuple[str, int]]
    bags: int                            # collected so far, under 10

    @property
    def total(self) -> int:
        return sum(points for _, points in self.parts)


def score_team(bids: tuple[int, int], tricks: tuple[int, int], bags: int,
               penalty: bool = True) -> TeamScore:
    """The tricks of a failed nil do not help partner, but they are bags."""
    parts, over = [], 0
    contract = sum(max(0, bid) for bid in bids)
    made = 0
    for bid, count in zip(bids, tricks):
        if bid > 0:
            made += count
            continue
        worth = 200 if bid == BLIND else 100
        name = "blind nil" if bid == BLIND else "nil"
        parts.append((f"{name} {'failed' if count else 'made'}",
                      -worth if count else worth))
        over += count
    if contract:
        if made >= contract:
            parts.append((f"{contract} tricks made", 10 * contract))
            over += made - contract
        else:
            parts.append((f"{contract} tricks failed", -10 * contract))
    if over:
        parts.append((f"{over} bag{'s' * (over > 1)}", over))
    bags += over
    if bags >= 10 and penalty:
        parts.append(("ten bags", -100))
    return TeamScore(parts, bags % 10)


def allowed(hand: list[Card], trick, broken: bool) -> list[Card]:
    if trick:
        return follow(hand, trick)
    return hand if broken else [c for c in hand if c.suit != "S"] or hand


def count_tricks(hand: list[Card]) -> float:
    """How many tricks this hand may take."""
    held = {s: sorted((c.rank for c in hand if c.suit == s), reverse=True)
            for s in SUITS}
    found = 0.0
    for suit in "HDC":
        ranks = held[suit]
        for rank, sure in ((ACE, 0.95), (KING, 0.7), (QUEEN, 0.3)):
            if rank in ranks and len(ranks) > ACE - rank:
                found += sure if len(ranks) < 6 else sure * 0.6
        if len(ranks) < 2 and len(held["S"]) >= 3 - len(ranks):
            found += 0.6 * (2 - len(ranks))      # a spade can take it
    spades = held["S"]
    for i, rank in enumerate(spades):
        higher = ACE - rank - i          # how many above are elsewhere
        if higher <= i:
            found += 0.95
        elif higher <= len(spades) - i - 1 and rank >= 10:
            found += 0.6
        elif i >= 3:
            found += 0.7
    return found


def nil_risk(hand: list[Card]) -> float:
    """How likely is it that this hand must take a trick? About."""
    risk = 0.0
    for suit in SUITS:
        ranks = sorted(c.rank for c in hand if c.suit == suit)
        for i, rank in enumerate(ranks[:3]):
            risk += max(0, rank - (6 + 3 * i)) * (0.12 if suit != "S"
                                                  else 0.2)
        if suit == "S":
            risk += 2.0 * sum(r >= QUEEN for r in ranks) + 0.6 * max(
                0, len(ranks) - 3)
    return risk


def good_bid(hand: list[Card]) -> int:
    """What the computer bids, from its own hand only."""
    if nil_risk(hand) < 0.75:
        return NIL
    return max(1, round(count_tricks(hand) - 0.2))


class SpadesSim(Sim):
    bids: list[int]
    broken = False

    def copy(self, hands):
        other = super().copy(hands)
        other.bids = self.bids
        return other

    def legal(self):
        return allowed(self.hands[self.due], self.trick, self.broken)

    def put(self, one):
        self.broken = self.broken or one.suit == "S"
        super().put(one)

    def team(self, seat):
        """What this team would get for the hand."""
        pair = seat, (seat + 2) % 4
        return score_team(tuple(self.bids[s] for s in pair),
                          tuple(self.won[s] for s in pair), 0).total - 5 * (
            max(0, sum(self.won[s] - max(0, self.bids[s]) for s in pair)))

    def value(self, seat):
        return self.team(seat) - self.team((seat + 1) % 4)

    def policy(self, options):
        me, partner = self.due, (self.due + 2) % 4
        if self.bids[me] <= 0 and not self.won[me]:
            return self.stay_under(options)
        low = min(options, key=self.cheap)
        need = max(0, self.bids[me]) + max(0, self.bids[partner]) - sum(
            self.won[s] for s in (me, partner) if self.bids[s] > 0)
        covers = self.bids[partner] <= 0 and not self.won[partner]
        if not self.trick:
            sure = [c for c in options if self.master(c)]
            if sure and need > 0:
                return max(sure, key=lambda c: (c.suit != "S", c.rank))
            if covers:
                return max(options, key=lambda c: c.rank)
            return low
        winning = self.winning()
        if winning == partner:
            best = next(c for s, c in self.trick if s == partner)
            if covers:                   # save the nil of partner
                over = [c for c in options if self.beats(c)]
                return min(over, key=self.cheap) if over else low
            if len(self.trick) == 3 or self.master(best):
                return low
        takers = [c for c in options if self.beats(c)]
        if not takers or need <= 0:
            return low if not takers else self.duck(options)
        if len(self.trick) == 3 or takers[0].suit == "S":
            return min(takers, key=self.cheap)
        top = max(takers, key=lambda c: c.rank)
        return top if self.master(top) or len(self.trick) == 2 else low

    def cheap(self, one):
        return one.suit == "S", one.rank

    def stay_under(self, options):
        if self.trick:
            if options[0].suit != self.trick[0][1].suit:
                safe = [c for c in options if not self.beats(c)] or options
                return max(safe, key=lambda c: (c.suit == "S", c.rank))
            return self.duck(options)
        return min(options, key=lambda c: (c.rank, c.suit == "S"))


class Spades(TrickGame):
    SIM = SpadesSim
    SAMPLES = (0, 5, 16)

    def __init__(self, rules=Rules(), humans=(0,), seed=0, level=1,
                 pace=0.8, nil_practice=False) -> None:
        super().__init__(SEATS, humans, seed, level, pace)
        self.rules, self.nil_practice = rules, nil_practice
        self.scores, self.bags = [0, 0], [0, 0]
        self.round = 0
        self.dealer = self.dice.randrange(4)
        self.new_round()

    def new_round(self) -> None:
        self.round += 1
        self.dealer = (self.dealer + 1) % 4
        self.trick, self.last, self.history = [], [], []
        self.gone, self.won = set(), [0] * 4
        self.broken = False
        self.trump = "S"
        me = min(self.humans, default=0)
        for _ in range(500):
            self.deal_all()
            if not self.nil_practice or 0.4 < nil_risk(self.hands[me]) < 1.2:
                break
        self.bids: list[int | None] = [None] * 4
        self.state = BID
        self.tell("dealt", self.round, self.dealer)
        if self.nil_practice:
            self.bids = [good_bid(hand) or 1 for hand in self.hands]
            self.bids[me] = NIL
            self.tell("bids", list(self.bids))
            self.start_tricks((self.dealer + 1) % 4)
        else:
            self.turn((self.dealer + 1) % 4)

    # ---- bids ------------------------------------------------------------
    def may_be_blind(self, seat: int) -> bool:
        team = seat % 2
        return (self.rules.blind and self.bids[seat] is None and
                self.scores[1 - team] - self.scores[team] >= BLIND_BEHIND)

    def bid(self, number: int) -> bool:
        seat = self.actor
        if self.state != BID or not (
                0 <= number <= 13 or number == BLIND
                and self.may_be_blind(seat)):
            self.tell("bad bid", number)
            return False
        self.bids[seat] = number
        self.tell("bid", seat, number)
        if None in self.bids:
            self.turn((seat + 1) % 4)
        else:
            self.start_tricks((self.dealer + 1) % 4)
        return True

    # ---- play ------------------------------------------------------------
    def legal_cards(self):
        return allowed(self.hands[self.due], self.trick, self.broken)

    def card_played(self, seat, one):
        if one.suit == "S" and not self.broken:
            self.broken = True
            self.tell("broken")

    def team_bid(self, team: int) -> int:
        return sum(max(0, self.bids[s] or 0) for s in (team, team + 2))

    def team_tricks(self, team: int) -> int:
        return self.won[team] + self.won[team + 2]

    def play_over(self):
        self.actor = None
        results = []
        for team in (0, 1):
            pair = team, team + 2
            result = score_team(
                tuple(self.bids[s] for s in pair),
                tuple(self.won[s] for s in pair), self.bags[team],
                self.rules.bags)
            self.scores[team] += result.total
            self.bags[team] = result.bags
            results.append(result)
        self.state = BETWEEN
        self.tell("round over", results)
        if self.nil_practice:
            return
        a, b = self.scores
        if max(a, b) >= self.rules.target:
            if a == b:
                self.tell("tie")         # one more hand decides
            else:
                self.state = OVER
                self.tell("game over", int(b > a))

    def go_on(self) -> None:
        if self.state == BETWEEN:
            self.new_round()

    # ---- the computer ----------------------------------------------------
    def view(self, seat):
        sim = super().view(seat)
        sim.bids, sim.broken = [b or 0 if b != BLIND else b
                                for b in self.bids], self.broken
        return sim

    def choose(self, seat):
        if self.state != BID:
            super().choose(seat)
            return
        number = good_bid(self.hands[seat])
        if self.level == 0:
            number = max(1, number + self.dice.choice((-1, 0, 1)))
        elif number == NIL and self.bids[(seat + 2) % 4] == NIL:
            number = 1                   # two nils cannot help each other
        self.bid(number)
