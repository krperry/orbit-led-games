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
