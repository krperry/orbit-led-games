"""The few sounds of the table. The games have their own."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from waves import bell, fall_off, join, mix, noise, pulse, silence, soft


def game_starts() -> np.ndarray:
    """Cards are shuffled and one is put down."""
    return join(*(part for i in range(5) for part in (
        fall_off(noise(0.04, 0.4, 0.001, 2)), silence(0.02))),
        mix(pulse(520, 0.07, 0.35), fall_off(noise(0.06, 0.4, 0.001, 3))))


def comes_back() -> np.ndarray:
    return join(bell(784, 0.08, 0.45), bell(523, 0.14, 0.45))


def set_aside() -> np.ndarray:
    return join(soft(600, 0.05, 0.6), soft(450, 0.05, 0.6),
                soft(340, 0.09, 0.6))


def trouble() -> np.ndarray:
    return join(pulse(196, 0.12, 0.4), silence(0.05), pulse(147, 0.2, 0.4))


def intro_start() -> np.ndarray:
    return join(game_starts(), silence(0.08), game_starts())


def intro_end() -> np.ndarray:
    return join(bell(523, 0.1, 0.5), bell(659, 0.1, 0.5),
                bell(784, 0.3, 0.5))
