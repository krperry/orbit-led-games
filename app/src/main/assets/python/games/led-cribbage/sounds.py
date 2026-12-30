"""The sounds of LED Cribbage, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import (bell, fall_off, intro_beeps, join, mix, noise,
                         pulse, silence)


def key_tone() -> np.ndarray:
    return pulse(1000, 0.03, 0.3)


def peg(count: int = 2) -> np.ndarray:
    """A peg goes up the board, one hole for each point."""
    count = min(12, count)
    return join(*(part for i in range(count) for part in (
        mix(pulse(500 + 45 * i, 0.035, 0.4),
            fall_off(noise(0.035, 0.3, 0.001, 4))), silence(0.045))))


def go() -> np.ndarray:
    return join(pulse(260, 0.09, 0.4), pulse(195, 0.12, 0.4))


def starter() -> np.ndarray:
    return join(fall_off(noise(0.08, 0.5, 0.002, 2)), bell(988, 0.14, 0.45))


def new_count() -> np.ndarray:
    return join(pulse(880, 0.05, 0.35), pulse(440, 0.08, 0.35))


def away() -> np.ndarray:
    return join(fall_off(noise(0.07, 0.4, 0.002, 2)), silence(0.03),
                fall_off(noise(0.07, 0.4, 0.002, 2)))


def intro_start() -> np.ndarray:
    return intro_beeps(330, 392, 523, 392)


def intro_end() -> np.ndarray:
    return intro_beeps(659, 784, 1047, 1319)
