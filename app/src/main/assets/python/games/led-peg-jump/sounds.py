"""The sounds of LED Peg Jump, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import intro_beeps, join, pulse, slide


def key_tone() -> np.ndarray:
    return pulse(1000, 0.03, 0.3)


def dot() -> np.ndarray:
    """A light is chosen and blinks."""
    return join(pulse(700, 0.05, 0.4), pulse(900, 0.05, 0.4))


def jump() -> np.ndarray:
    return join(slide(400, 900, 0.12, 0.5), pulse(500, 0.05, 0.4))


def back() -> np.ndarray:
    """A jump is taken back."""
    return slide(700, 350, 0.14, 0.45)


def intro_start() -> np.ndarray:
    return intro_beeps(523, 440, 349, 440)


def intro_end() -> np.ndarray:
    return intro_beeps(698, 880, 1047, 1397)
