"""The sounds of LED Karate. What all duels share is in cues.py.

A higher note means higher up in the picture. The opponent is a tap on wood
with a note in it, which comes faster as you get closer.
"""
import numpy as np

from cues import (  # noqa: F401
    ROW_NOTES, bump, clash, defeat, edge, get_set, go, heart, locked,
    my_dash, my_guard, my_guard_down, my_miss, my_windup, my_zone, parry,
    ring_bell, rival_guard, rival_guard_down, rival_miss, rival_zone,
    scored, stopped, struck, tick, tired, victory, warning, windup)
from waves import bell, fall_off, join, mix, noise, silence, slide, soft


def step(row: int) -> np.ndarray:
    """Bare feet on the mat, with the note of the row."""
    return mix(noise(0.06, 0.2, 0.02, 6), soft(ROW_NOTES[row] / 2, 0.06,
                                               0.5))


def tone(above: int) -> float:
    """The note of a place, seen from yours."""
    return 440 * 2 ** (above / 6)


def presence(above: int, reach: int) -> np.ndarray:
    """A wooden tap. The note rises if the opponent is higher up than you,
    and falls if lower down. In reach there are one or two bells."""
    note = tone(above)
    bend = 1.35 if above > 0 else 0.74 if above < 0 else 1.0
    tap = mix(fall_off(noise(0.012, 0.5, 0.001, 2)),
              fall_off(slide(note, note * bend, 0.08, 0.75), 0.2))
    if not reach:
        return tap
    ping = bell(note * 3, 0.045, 0.7)
    return join(tap, *([ping] * reach))


def rival_step(above: int, closer: int = 0) -> np.ndarray:
    """The opponent's feet: up if they come closer, down if they go."""
    note = tone(above) / 2
    pat = mix(noise(0.05, 0.25, 0.012, 4), soft(note, 0.05, 0.5))
    if not closer:
        return pat
    return join(pat, silence(0.02),
                soft(note * (1.5 if closer > 0 else 0.67), 0.05, 0.6))


def rival_dash(above: int) -> np.ndarray:
    note = tone(above)
    return mix(noise(0.13, 0.25, 0.03, 1), slide(note * 1.6, note, 0.13, 0.4))


# ---- the opening announcement --------------------------------------------
def gong() -> np.ndarray:
    return mix(bell(131, 2.2, 0.9), bell(196, 1.8, 0.5), bell(277, 1.4, 0.4))


def intro_start() -> np.ndarray:
    """A gong, and soft steps."""
    walk = [part for n in range(8) for part in (
        rival_step(0, 1) if n % 2 else step(2), silence(0.18))]
    return mix(gong(), join(silence(1.0), *walk))


def intro_end() -> np.ndarray:
    return join(windup("quick", 0.42, "high"), parry(), silence(0.1),
                windup("long", 0.7, "low"), silence(0.05), scored(2),
                silence(0.1), gong())
