"""The sounds of LED Solitaire, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import bell, intro_beeps, join, pulse, slide


def pick_up() -> np.ndarray:
    return slide(350, 600, 0.09, 0.45)


def home(rank: int = 1) -> np.ndarray:
    """A card goes home. The higher the card, the higher the bell."""
    return bell(440 * 2 ** (rank / 12), 0.16, 0.5)


def uncover() -> np.ndarray:
    return join(pulse(600, 0.03, 0.35), pulse(800, 0.06, 0.35))


def back() -> np.ndarray:
    """A move is taken back."""
    return slide(700, 350, 0.14, 0.45)


def intro_start() -> np.ndarray:
    return intro_beeps(523, 440, 349, 440)


def intro_end() -> np.ndarray:
    return intro_beeps(698, 880, 1047, 1397)
