"""The sounds of LED Chess, all made from arithmetic. The handheld of 1977
had no sound at all."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import (bell, fall_off, intro_beeps, join, mix, noise,
                         pulse, silence, soft)


def put(mine: bool = True) -> np.ndarray:
    """A piece is put down."""
    return mix(fall_off(noise(0.05, 0.5, 0.001, 7)),
               pulse((165, 220)[mine], 0.05, 0.4))


def take(mine: bool = True) -> np.ndarray:
    """A piece is taken."""
    return join(fall_off(noise(0.04, 0.5, 0.001, 3)), silence(0.03),
                put(mine))


def castle() -> np.ndarray:
    return join(put(), silence(0.08), put())


def check() -> np.ndarray:
    return join(pulse(988, 0.08, 0.4), silence(0.03), pulse(988, 0.08, 0.4))


def crown() -> np.ndarray:
    """A pawn becomes a new piece."""
    return join(*(bell(note, 0.09, 0.4) for note in (659, 880, 1319)))


def mate() -> np.ndarray:
    return join(*(part for note in (784, 988, 1175) for part in (
        pulse(note, 0.09, 0.4), silence(0.02))), pulse(1568, 0.3, 0.4))


def clock() -> np.ndarray:
    return pulse(1568, 0.03, 0.35)


# ---- for blind players -----------------------------------------------------
def square(light: bool = True) -> np.ndarray:
    """The colour of a square: light is high, dark is low."""
    return soft((330, 660)[light], 0.06, 0.5)


def typed() -> np.ndarray:
    return pulse(1047, 0.025, 0.3)


def intro_start() -> np.ndarray:
    return join(*(part for i in (1, 0, 1, 0) for part in (
        put(bool(i)), silence(0.2))))


def intro_end() -> np.ndarray:
    return intro_beeps(440, 554, 659, 880)
