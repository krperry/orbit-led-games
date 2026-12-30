"""The sounds of LED Poker, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import bell, intro_beeps, join, pulse, silence, soft


def typed(digit: int = 0) -> np.ndarray:
    return pulse(700 + 30 * digit, 0.04, 0.35)


def bet() -> np.ndarray:
    return join(pulse(620, 0.05, 0.4), silence(0.03), pulse(930, 0.07, 0.4))


def matched() -> np.ndarray:
    return join(pulse(620, 0.05, 0.4), silence(0.03), pulse(620, 0.05, 0.4))


def raised() -> np.ndarray:
    return join(*(part for note in (620, 780, 980) for part in (
        pulse(note, 0.05, 0.4), silence(0.02))))


def folded() -> np.ndarray:
    return join(pulse(392, 0.07, 0.4), silence(0.02), pulse(262, 0.12, 0.4))


def checked() -> np.ndarray:
    return join(soft(180, 0.03, 0.8), silence(0.06), soft(180, 0.03, 0.8))


def dealer_card() -> np.ndarray:
    return join(pulse(300, 0.05, 0.4), silence(0.02), pulse(300, 0.04, 0.3))


def showdown() -> np.ndarray:
    return join(bell(660, 0.12, 0.5), bell(990, 0.25, 0.5))


def intro_start() -> np.ndarray:
    return intro_beeps(392, 494, 587, 740)


def intro_end() -> np.ndarray:
    return intro_beeps(587, 740, 880, 1175)
