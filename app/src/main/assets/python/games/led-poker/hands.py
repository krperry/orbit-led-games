"""What poker hands are worth. No sound, picture or keys here."""
from collections import Counter
from typing import Iterable

from cards import ACE, SUIT_NAMES, Card, rank_name, ranks_name

HIGH, PAIR, TWO_PAIR, THREE, STRAIGHT, FLUSH, FULL, FOUR, STRAIGHT_FLUSH = (
    range(9))
KINDS = ("high card", "a pair", "two pairs", "three of a kind", "a straight",
         "a flush", "a full house", "four of a kind", "a straight flush")
SUIT_RANK = "CDHS"                       # only the original compares suits


def straight(ranks: set[int]) -> int:
    """The top card of the best straight, or 0. The ace is also low."""
    if ACE in ranks:
        ranks = ranks | {1}
    for top in range(ACE, 4, -1):
        if all(top - n in ranks for n in range(5)):
            return top
    return 0


def value(cards: Iterable[Card]) -> tuple:
    """The best five of any cards, as something that can be compared."""
    cards = list(cards)
    suits: dict[str, set[int]] = {}
    for rank, suit in cards:
        suits.setdefault(suit, set()).add(rank)
    flush = next((ranks for ranks in suits.values() if len(ranks) >= 5),
                 None)
    if flush and (top := straight(flush)):
        return STRAIGHT_FLUSH, top
    count = sorted(((n, rank) for rank, n in Counter(
        rank for rank, _ in cards).items()), reverse=True)
    ranks = sorted((rank for _, rank in count), reverse=True)
    most, first = count[0]

    def rest(*used, many):
        return tuple([r for r in ranks if r not in used][:many])
    if most == 4:
        return FOUR, first, *rest(first, many=1)
    others = [rank for n, rank in count[1:] if n >= 2]
    if most == 3 and others:
        return FULL, first, max(others)
    if flush:
        return FLUSH, *sorted(flush, reverse=True)[:5]
    if top := straight(set(ranks)):
        return STRAIGHT, top
    if most == 3:
        return THREE, first, *rest(first, many=2)
    if most == 2 and others:
        second = max(others)
        return TWO_PAIR, first, second, *rest(first, second, many=1)
    if most == 2:
        return PAIR, first, *rest(first, many=3)
    return HIGH, *ranks[:5]


def with_suits(cards: list[Card]) -> tuple:
    """As above, but an equal hand is decided by the suits."""
    ranks = Counter(c.rank for c in cards)
    order = sorted(cards, key=lambda c: (
        ranks[c.rank], c.rank, SUIT_RANK.index(c.suit)), reverse=True)
    return *value(cards), *(SUIT_RANK.index(c.suit) for c in order)


def name(worth: tuple) -> str:
    """The hand in words, with every card that can decide."""
    kind, *ranks = worth
    more = [rank_name(rank) for rank in ranks]
    if kind == HIGH:
        return f"{more[0]} high" + (
            f", then {', '.join(more[1:])}" if more[1:] else "")
    if kind == STRAIGHT_FLUSH:
        return ("a royal flush" if ranks[0] == ACE else
                f"a straight flush up to the {more[0]}")
    if kind == STRAIGHT:
        return f"a straight up to the {more[0]}"
    if kind == FLUSH:
        return f"a flush with {', '.join(more)}"
    if kind == FULL:
        return (f"a full house, {ranks_name(ranks[0])} and "
                f"{ranks_name(ranks[1])}")
    used = 2 if kind == TWO_PAIR else 1
    words = {PAIR: f"a pair of {ranks_name(ranks[0])}",
             THREE: f"three {ranks_name(ranks[0])}",
             FOUR: f"four {ranks_name(ranks[0])}"}.get(kind) or (
        f"two pairs, {ranks_name(ranks[0])} and {ranks_name(ranks[1])}")
    rest = more[used:]
    return words + (f", with {', '.join(rest)}" if rest else "")


def suit_words() -> str:
    return ", ".join(SUIT_NAMES[suit] for suit in reversed(SUIT_RANK))
