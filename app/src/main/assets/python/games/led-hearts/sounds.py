"""The sounds of LED Hearts, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import (bell, intro_beeps, join, mix, pulse, silence,
                         slide)


def points(count: int = 1) -> np.ndarray:
    """Penalty points: low beats, one for each heart."""
    if count >= 13:
        return queen()
    return join(*(part for _ in range(min(6, max(1, count))) for part in (
        pulse(196, 0.06, 0.45, 0.35), silence(0.05))))


def queen() -> np.ndarray:
    """The queen of spades falls."""
    return mix(slide(700, 110, 0.5, 0.5), pulse(98, 0.5, 0.25))


def broken() -> np.ndarray:
    """Hearts are broken."""
    return join(bell(880, 0.08, 0.45), bell(622, 0.08, 0.45),
                bell(440, 0.16, 0.45))


def moon() -> np.ndarray:
    return join(slide(200, 1600, 0.6, 0.45), bell(1568, 0.3, 0.45))


def passed() -> np.ndarray:
    """Three cards go to a neighbour."""
    return join(*(part for note in (440, 494, 554) for part in (
        pulse(note, 0.04, 0.35), silence(0.05))))


def intro_start() -> np.ndarray:
    return intro_beeps(440, 523, 440, 659)


def intro_end() -> np.ndarray:
    return intro_beeps(659, 523, 659, 880)
