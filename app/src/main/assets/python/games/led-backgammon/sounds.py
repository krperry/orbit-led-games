"""The sounds of LED Backgammon, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import (bell, fall_off, intro_beeps, join, mix, noise,
                         pulse, silence, soft)


def tones(*notes, length=0.08, gap=0.03) -> np.ndarray:
    return join(*(part for note in notes for part in (
        pulse(note, length, 0.42), silence(gap))))


def roll() -> np.ndarray:
    """One tone, and three that rise."""
    return join(tones(440, gap=0.09), tones(523, 659, 784))


def hit() -> np.ndarray:
    """A short tone, and four that rise."""
    return join(tones(330, length=0.04, gap=0.06),
                tones(440, 554, 659, 880, length=0.07))


def buzz(seconds: float = 0.25) -> np.ndarray:
    return pulse(110, seconds, 0.4, 0.3)


def moved() -> np.ndarray:
    """The double signal of a move."""
    return tones(988, 988, length=0.04)


def cube() -> np.ndarray:
    return pulse(1319, 0.06, 0.4)


def doubled() -> np.ndarray:
    return tones(1319, 1319, length=0.1, gap=0.08)


def victory(times: int = 1) -> np.ndarray:
    """Six notes, twice for a gammon, three times for a backgammon."""
    return join(*(part for _ in range(times) for part in (
        tones(523, 659, 784, 659, 784, 1047, length=0.1), silence(0.12))))


def defeat(times: int = 1) -> np.ndarray:
    """Two long buzzes, and more for a gammon or a backgammon."""
    return join(*(part for _ in range(2 * times) for part in (
        buzz(0.4), silence(0.12))))


# ---- for blind players -----------------------------------------------------
def point(height: int = 0) -> np.ndarray:
    """A point: the row at your side is low, and the other one high."""
    return soft((370, 740)[height], 0.07, 0.5)


def off() -> np.ndarray:
    """A man leaves the board."""
    return mix(bell(1175, 0.2, 0.4), fall_off(noise(0.05, 0.3, 0.001, 4)))


def intro_start() -> np.ndarray:
    return join(*(part for _ in range(5) for part in (
        fall_off(noise(0.03, 0.5, 0.001, 4)), silence(0.05))), roll())


def intro_end() -> np.ndarray:
    return intro_beeps(523, 659, 784, 1047)
