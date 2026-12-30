"""What cards are worth in cribbage: in a hand, in the crib and in play."""
from itertools import combinations
from typing import NamedTuple

from cards import ACE, JACK, SUIT_NAMES, Card, in_order, ranks_name


class Points(NamedTuple):
    worth: int
    words: str                           # why
    cards: tuple[Card, ...] = ()


def low(one: Card) -> int:
    """Its place in a run. The ace is always low."""
    return 1 if one.rank == ACE else one.rank


def pips(one: Card) -> int:
    """What it adds to the count. Pictures are 10."""
    return min(10, low(one))


SAME = {2: (2, "a pair of"), 3: (6, "three"), 4: (12, "four")}


def runs(hand: list[Card]) -> list[tuple[Card, ...]]:
    """The longest runs, once for each way to make them."""
    for size in range(len(hand), 2, -1):
        found = [some for some in combinations(hand, size)
                 if is_run([low(c) for c in some])]
        if found:
            return found
    return []


def is_run(places: list[int]) -> bool:
    return (len(set(places)) == len(places) >= 3
            and max(places) - min(places) == len(places) - 1)


def run_words(some) -> str:
    places = sorted(some, key=low)
    first, last = (c.name.split()[0] for c in (places[0], places[-1]))
    return f"a run from {first} to {last}"


def count_hand(hand: list[Card], starter: Card, crib: bool = False
               ) -> list[Points]:
    """Fifteens, pairs, runs, a flush and his nobs, in that order."""
    everything = in_order([*hand, starter], ace_low=True)
    found = [Points(2, "fifteen", some) for size in range(2, 6)
             for some in combinations(everything, size)
             if sum(map(pips, some)) == 15]
    for rank in sorted({c.rank for c in everything}):
        same = tuple(c for c in everything if c.rank == rank)
        if len(same) > 1:
            worth, words = SAME[len(same)]
            found.append(Points(worth, f"{words} {ranks_name(rank)}", same))
    found += [Points(len(some), run_words(some), some)
              for some in runs(everything)]
    if len({c.suit for c in hand}) == 1 and len(hand) == 4:
        five = starter.suit == hand[0].suit
        if five or not crib:             # the crib needs all five
            found.append(Points(4 + five, "a flush of "
                                + SUIT_NAMES[hand[0].suit]))
    nobs = Card(JACK, starter.suit)
    if nobs in hand:
        found.append(Points(1, "his nobs", (nobs,)))
    return found


def total(found: list[Points]) -> int:
    return sum(each.worth for each in found)


def count_words(found: list[Points]) -> str:
    """fifteen 4, a pair of tens 6: with the sum so far, as at a table."""
    words, so_far = [], 0
    for each in found:
        so_far += each.worth
        words.append(f"{each.words}, {so_far}")
    return "; ".join(words) if words else "nothing"


def count_play(played: list[Card]) -> list[Points]:
    """What the last card of these scores in the play."""
    found, count = [], sum(map(pips, played))
    if count in (15, 31):
        found.append(Points(2, "fifteen" if count == 15 else "thirty-one"))
    same = 1
    while same < len(played) and played[-same - 1].rank == played[-1].rank:
        same += 1
    if same > 1:
        worth, words = SAME[min(4, same)]
        found.append(Points(worth, f"{words} {ranks_name(played[-1].rank)}"))
    for size in range(len(played), 2, -1):
        some = played[-size:]
        if is_run([low(c) for c in some]):
            found.append(Points(size, f"a run of {size}"))
            break
    return found
