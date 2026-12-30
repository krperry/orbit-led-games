"""The sounds of LED Crazy Eights, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import bell, intro_beeps, join, pulse, slide

NOTES = {"S": 330, "H": 440, "D": 554, "C": 660}


def suit(name: str = "S") -> np.ndarray:
    """A suit is named: each has its own two notes."""
    note = NOTES[name]
    return join(bell(note, 0.12, 0.5), bell(note * 1.5, 0.18, 0.5))


def eight() -> np.ndarray:
    return slide(300, 1200, 0.25, 0.45)


def skipped() -> np.ndarray:
    return join(pulse(700, 0.05, 0.4), pulse(350, 0.1, 0.4))


def turned() -> np.ndarray:
    return join(slide(400, 800, 0.1, 0.4), slide(800, 400, 0.1, 0.4))


def must_draw() -> np.ndarray:
    return join(pulse(200, 0.08, 0.45, 0.35), pulse(200, 0.12, 0.45, 0.35))


def one_left() -> np.ndarray:
    return join(*(pulse(1000, 0.05, 0.4) for _ in range(2)),
                pulse(1400, 0.1, 0.4))


def intro_start() -> np.ndarray:
    return intro_beeps(523, 622, 523, 622)


def intro_end() -> np.ndarray:
    return intro_beeps(523, 784, 622, 1047)
