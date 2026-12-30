"""The sounds of LED Blackjack, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import intro_beeps, join, pulse, silence


def typed(digit: int = 0) -> np.ndarray:
    return pulse(700 + 30 * digit, 0.04, 0.35)


def bet() -> np.ndarray:
    return join(pulse(620, 0.05, 0.4), silence(0.03), pulse(930, 0.07, 0.4))


def dealer_card() -> np.ndarray:
    return join(pulse(300, 0.05, 0.4), silence(0.02), pulse(300, 0.04, 0.3))


def blackjack() -> np.ndarray:
    return join(*(part for note in (784, 988, 1175, 1568) for part in (
        pulse(note, 0.08, 0.4), silence(0.02))), pulse(1568, 0.25, 0.4))


def bust() -> np.ndarray:
    return join(*(pulse(note, 0.09, 0.45, 0.3)
                  for note in (260, 208, 165, 131, 104)))


def intro_start() -> np.ndarray:
    return intro_beeps(330, 392, 494, 587)


def intro_end() -> np.ndarray:
    return intro_beeps(784, 988, 1175, 1568)
