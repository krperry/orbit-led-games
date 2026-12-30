"""The sounds of LED Spades, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import bell, intro_beeps, join, pulse, silence, slide


def bid(number: int = 3) -> np.ndarray:
    """The more tricks, the higher the beep. Nil is a slide down."""
    if number <= 0:
        return slide(600, 200, 0.2, 0.45)
    return join(pulse(330 + 60 * number, 0.05, 0.4), silence(0.02),
                pulse(330 + 60 * number, 0.07, 0.4))


def broken() -> np.ndarray:
    """The first spade falls."""
    return join(bell(330, 0.08, 0.5), bell(494, 0.08, 0.5),
                bell(740, 0.16, 0.5))


def bag() -> np.ndarray:
    """A trick more than was bid."""
    return pulse(150, 0.16, 0.45, 0.35)


def nil_failed() -> np.ndarray:
    return join(pulse(440, 0.08, 0.45), pulse(311, 0.08, 0.45),
                pulse(220, 0.2, 0.45))


def intro_start() -> np.ndarray:
    return intro_beeps(294, 349, 440, 349)


def intro_end() -> np.ndarray:
    return intro_beeps(587, 698, 880, 1175)
