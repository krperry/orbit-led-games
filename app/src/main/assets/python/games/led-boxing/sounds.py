"""The sounds of LED Boxing. What all duels share is in cues.py.

A higher note means higher up in the picture. The opponent is a huff of
breath with a note in it, which comes faster as you get closer.
"""
import numpy as np

from cues import (  # noqa: F401
    ROW_NOTES, bump, clash, defeat, edge, get_set, go, heart, locked,
    my_dash, my_guard, my_guard_down, my_miss, my_windup, my_zone, parry,
    ring_bell, rival_guard, rival_guard_down, rival_miss, rival_zone,
    scored, stopped, struck, tick, tired, victory, warning, windup)
from waves import (bell, fall_off, join, mix, noise, pulse, silence, slide,
                   soft)


def step(row: int) -> np.ndarray:
    """Your shoes on the canvas, with the note of the row."""
    return mix(fall_off(noise(0.05, 0.35, 0.004, 10)),
               soft(ROW_NOTES[row] / 2, 0.06, 0.5))


def tone(above: int) -> float:
    """The note of a place, seen from yours."""
    return 392 * 2 ** (above / 7)


def presence(above: int, reach: int) -> np.ndarray:
    """The opponent breathes. The note rises if they are higher up than you,
    and falls if they are lower down. In reach there is a double bell."""
    note = tone(above)
    bend = 1.35 if above > 0 else 0.74 if above < 0 else 1.0
    huff = mix(noise(0.09, 0.16, 0.03, 3),
               slide(note, note * bend, 0.09, 0.6))
    if not reach:
        return huff
    ping = bell(note * 3, 0.045, 0.7)
    return join(huff, *([ping] * reach))


def rival_step(above: int, closer: int = 0) -> np.ndarray:
    """The opponent's shoes: up if they come closer, down if they go."""
    note = tone(above) / 2
    thud = mix(fall_off(noise(0.04, 0.4, 0.003, 14)), soft(note, 0.05, 0.6))
    if not closer:
        return thud
    return join(thud, silence(0.02),
                soft(note * (1.5 if closer > 0 else 0.67), 0.05, 0.6))


def rival_dash(above: int) -> np.ndarray:
    note = tone(above)
    return mix(noise(0.13, 0.3, 0.03, 2), slide(note * 1.6, note, 0.13, 0.4))


# ---- balance and the count -----------------------------------------------
def down(who: int) -> np.ndarray:
    """Someone loses their balance. Yours falls lower."""
    start = 500 if who else 300
    return join(slide(start, start / 4, 0.5, 0.7),
                mix(fall_off(noise(0.15, 0.8, 0.002, 24)),
                    soft(60, 0.2, 0.9)))


def count(number: int, now: bool) -> np.ndarray:
    """One number of the count. With a bell: get up now!"""
    beat = pulse(196 + 14 * number, 0.09, 0.5, 0.4)
    return join(beat, bell(1568, 0.35, 0.95)) if now else beat


def up() -> np.ndarray:
    """Back on your feet."""
    return join(slide(200, 500, 0.18, 0.6), bell(784, 0.2, 0.7))


# ---- the original of 1981 ------------------------------------------------
def my_step() -> np.ndarray:
    """Your step, as on the original."""
    return pulse(605, 0.022, 0.6, 0.5)


def his_step() -> np.ndarray:
    return pulse(468, 0.022, 0.6, 0.5)


def body_hit() -> np.ndarray:
    """A punch lands, as on the original."""
    return pulse(384, 0.04, 0.8, 0.5)


def glove_hit() -> np.ndarray:
    """A punch lands on a block, or on another punch."""
    return pulse(1041, 0.03, 0.7, 0.5)


def round_starts() -> np.ndarray:
    return join(soft(363, 0.3, 0.6), soft(608, 0.35, 0.6))


def one_bell() -> np.ndarray:
    return ring_bell(1)


def round_ends() -> np.ndarray:
    """A quick trill, as on the original."""
    return join(*[pulse(note, 0.035, 0.6, 0.5) for note in (454, 608)] * 5,
                ring_bell(2))


def referee_counts(number: int) -> np.ndarray:
    return join(pulse(484, 0.04, 0.8, 0.5),
                soft(300 + 30 * number, 0.09, 0.6))


def falls(who: int) -> np.ndarray:
    return down(who)


def champion() -> np.ndarray:
    """A short fanfare of our own."""
    notes = ((523, 0.12), (523, 0.12), (698, 0.24), (587, 0.12), (698, 0.12),
             (880, 0.5))
    return join(*(pulse(note, length, 0.5, 0.5) for note, length in notes))


def my_place(row: int) -> np.ndarray:
    """How far you are from your corner: higher is farther."""
    return soft(262 * 2 ** (row / 6), 0.07, 0.4)


def his_feet(mine: str, theirs: str, staggers: bool) -> np.ndarray:
    """Two shoes, and then what a punch could do. High bells: yours can land.
    One bell: wrong lane. A knock on wood: a block is in the way. Lower bells
    are for player 2."""
    shoes = mix(fall_off(noise(0.035, 0.45, 0.003, 9)),
                soft(330, 0.035, 0.6))
    if staggers:
        shoes = join(*[pulse(note, 0.018, 0.5, 0.3)
                       for note in (880, 660)] * 3)
    parts = [shoes]
    for what, high, wood in ((mine, 1568, 620), (theirs, 523, 260)):
        if what == "open":
            parts += [bell(high, 0.045, 0.85)] * 2
        elif what == "lane":
            parts.append(bell(high / 2, 0.08, 0.85))
        elif what == "guard":
            parts.append(pulse(wood, 0.03, 0.6, 0.15))
    return join(*parts)


def his_punch(seconds: float) -> np.ndarray:
    """A punch comes. The end of the sound is where it lands."""
    return slide(420, 1100, seconds, 0.8)


def my_punch() -> np.ndarray:
    return noise(0.07, 0.35, 0.02, 4)


def hit_one() -> np.ndarray:
    """You hit: two bright bells."""
    return join(bell(784, 0.07, 0.9), bell(1175, 0.14, 0.8))


def took_one() -> np.ndarray:
    """You are hit: a thud and two low notes."""
    return struck(1)


def steady_again() -> np.ndarray:
    return soft(392, 0.08, 0.5)


# ---- the opening announcement --------------------------------------------
def intro_start() -> np.ndarray:
    """The bell, and two boxers who come closer."""
    walk = [part for n in range(8) for part in (
        rival_step(0, 1) if n % 2 else step(3), silence(0.2 - n * 0.015))]
    return join(ring_bell(3), *walk)


def intro_end() -> np.ndarray:
    return join(windup("quick", 0.42), parry(), silence(0.1),
                windup("power", 0.7), silence(0.05), scored(2),
                silence(0.15), ring_bell(3))
