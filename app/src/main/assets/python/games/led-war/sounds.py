"""The sounds of LED War, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import (bell, fall_off, intro_beeps, join, mix, noise,
                         pulse, silence, slide)


def rank(number: int = 7) -> np.ndarray:
    """A card is turned up: the higher the card, the higher the beep."""
    note = 220 * 2 ** ((number - 2) / 6)
    return mix(fall_off(noise(0.05, 0.4, 0.001, 3)), pulse(note, 0.13, 0.4))


def battle(ranks: tuple = (7, 9)) -> np.ndarray:
    """The cards one after another, yours first."""
    return join(*(part for one in ranks for part in (
        rank(one), silence(0.05))))


def war(depth: int = 1) -> np.ndarray:
    """Drums, and a trumpet that is higher in each new war."""
    drum = mix(fall_off(noise(0.07, 0.5, 0.001, 6)), slide(200, 90, 0.07,
                                                           0.5))
    note = 392 * 2 ** (min(depth, 5) / 6)
    return join(drum, silence(0.04), drum, silence(0.04), drum,
                pulse(note, 0.1, 0.4), silence(0.02),
                pulse(note * 1.5, 0.2, 0.4))


def face_down(count: int = 1) -> np.ndarray:
    return join(*(part for _ in range(min(count, 4)) for part in (
        fall_off(noise(0.06, 0.45, 0.002, 4)), silence(0.05))))


def captured(mine: bool = True) -> np.ndarray:
    notes = (660, 880) if mine else (440, 330)
    return join(*(pulse(note, 0.07, 0.35) for note in notes))


def big_capture(mine: bool = True) -> np.ndarray:
    """A war is won or lost."""
    notes = (440, 554, 660, 880) if mine else (440, 392, 330, 220)
    return join(*(bell(note, 0.09, 0.5) for note in notes))


def intro_start() -> np.ndarray:
    return intro_beeps(262, 262, 392, 262)


def intro_end() -> np.ndarray:
    return intro_beeps(392, 523, 659, 784)
