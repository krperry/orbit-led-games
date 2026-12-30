"""The sounds of LED Go Fish, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import bell, intro_beeps, join, pulse, silence, slide


def go_fish() -> np.ndarray:
    """Plop, into the water."""
    return join(slide(900, 250, 0.12, 0.5), silence(0.03),
                slide(250, 500, 0.07, 0.35))


def asks() -> np.ndarray:
    """A question goes up at its end."""
    return join(pulse(440, 0.08, 0.4), silence(0.03),
                slide(440, 700, 0.14, 0.45))


def book(mine: bool = True) -> np.ndarray:
    """Four cards of one rank."""
    notes = (523, 659, 784, 1047) if mine else (523, 440, 349, 262)
    return join(*(bell(note, 0.09, 0.5) for note in notes))


def intro_start() -> np.ndarray:
    return intro_beeps(392, 440, 494, 440)


def intro_end() -> np.ndarray:
    return intro_beeps(784, 659, 784, 988)
