"""The sounds of LED Gin Rummy, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import bell, intro_beeps, join, pulse, silence


def picked(place: int = 0) -> np.ndarray:
    return pulse(500 + 35 * place, 0.04, 0.35)


def changed() -> np.ndarray:
    return join(pulse(520, 0.05, 0.4), pulse(780, 0.05, 0.4),
                pulse(520, 0.05, 0.4))


def melded() -> np.ndarray:
    return join(*(part for note in (523, 659, 784) for part in (
        pulse(note, 0.06, 0.4), silence(0.015))))


def dealer_card() -> np.ndarray:
    return join(pulse(300, 0.05, 0.4), silence(0.02), pulse(300, 0.04, 0.3))


def knock() -> np.ndarray:
    return join(*(part for _ in range(3) for part in (
        pulse(140, 0.05, 0.5, 0.3), silence(0.07))))


def gin() -> np.ndarray:
    return join(*(bell(note, 0.12, 0.5) for note in (784, 988, 1175, 1568)))


def intro_start() -> np.ndarray:
    return intro_beeps(262, 330, 392, 330)


def intro_end() -> np.ndarray:
    return intro_beeps(784, 988, 1175, 1568)
