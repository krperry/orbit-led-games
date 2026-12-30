"""Sets and runs, and the best way to use a hand. No sound or keys here.

The ace is low: ace, 2, 3 is a run, but queen, king, ace is not.
"""
from functools import lru_cache
from typing import Iterable

from cards import ACE, SUIT_NAMES, Card, by_rank, rank_name, ranks_name

Meld = frozenset[Card]


def low(card: Card) -> int:
    return 1 if card.rank == ACE else card.rank


def points(cards: Iterable[Card]) -> int:
    """Picture cards count 10 and an ace 1."""
    return sum(min(10, low(c)) for c in cards)


def is_meld(cards: Iterable[Card]) -> bool:
    cards = list(cards)
    if len(cards) < 3:
        return False
    if len({c.rank for c in cards}) == 1:
        return len({c.suit for c in cards}) == len(cards) <= 4
    ranks = sorted(low(c) for c in cards)
    return (len({c.suit for c in cards}) == 1
            and ranks == [*range(ranks[0], ranks[0] + len(ranks))])


@lru_cache(20_000)
def all_melds(cards: frozenset[Card]) -> tuple[Meld, ...]:
    found: set[Meld] = set()
    for rank in {c.rank for c in cards}:
        same = [c for c in cards if c.rank == rank]
        if len(same) >= 3:
            found.add(frozenset(same))
        if len(same) == 4:
            found |= {frozenset(same) - {c} for c in same}
    for suit in SUIT_NAMES:
        line = sorted((c for c in cards if c.suit == suit), key=low)
        for i in range(len(line)):
            for j in range(i + 3, len(line) + 1):
                if low(line[j - 1]) - low(line[i]) == j - i - 1:
                    found.add(frozenset(line[i:j]))
    return tuple(sorted(found, key=lambda m: (-points(m), sorted(m))))


@lru_cache(20_000)
def partitions(cards: frozenset[Card]) -> tuple[tuple[Meld, ...], ...]:
    """Every way to put melds on the table that do not share a card."""
    found: list[tuple[Meld, ...]] = [()]
    melds = all_melds(cards)
    for i, meld in enumerate(melds):
        later = set(melds[i + 1:])
        found += [(meld, *more) for more in partitions(cards - meld)
                  if set(more) <= later or not more]
    return tuple(dict.fromkeys(found))


@lru_cache(20_000)
def _best(cards: frozenset[Card]) -> tuple[Meld, ...]:
    return min(partitions(cards), key=lambda melds: (
        points(cards.difference(*melds)), len(melds)))


def best(cards: Iterable[Card]) -> tuple[int, tuple[Meld, ...], set[Card]]:
    """The least deadwood: its points, the melds, and the cards left."""
    cards = frozenset(cards)
    melds = _best(cards)
    rest = set(cards.difference(*melds))
    return points(rest), melds, rest


def deadwood(cards: Iterable[Card]) -> int:
    return best(cards)[0]


def lay_off(rest: Iterable[Card], melds: Iterable[Meld]) -> set[Card]:
    """Which of these cards fit on the melds of the other player."""
    left, melds, gone = set(rest), list(melds), set()
    again = True
    while again:
        again = False
        for card in sorted(left, key=low, reverse=True):
            for i, meld in enumerate(melds):
                if is_meld(meld | {card}):
                    melds[i] = meld | {card}
                    left.discard(card)
                    gone.add(card)
                    again = True
                    break
    return gone


def defend(cards: Iterable[Card], melds: Iterable[Meld]) -> tuple:
    """The best melds and layoffs against a knock: (points, melds, laid off,
    cards left)."""
    cards, melds = frozenset(cards), tuple(melds)

    def result(own):
        rest = cards.difference(*own)
        gone = lay_off(rest, melds)
        return points(rest - gone), own, gone, set(rest - gone)
    return min(map(result, partitions(cards)), key=lambda r: (
        r[0], len(r[2])))


def meld_text(meld: Iterable[Card]) -> str:
    cards = sorted(meld, key=low)
    if len({c.rank for c in cards}) == 1:
        return f"{len(cards)} {ranks_name(cards[0].rank)}"
    return (f"{rank_name(cards[0].rank)} to {rank_name(cards[-1].rank)} of "
            f"{SUIT_NAMES[cards[0].suit]}")


def melds_text(melds: Iterable[Meld]) -> str:
    return ", ".join(map(meld_text, melds)) or "no melds"


def least(cards: Iterable[Card]) -> list[Card]:
    return by_rank(cards, ace_low=True)
