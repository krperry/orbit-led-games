"""The sounds of LED Bridge, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import bell, intro_beeps, join, pulse


def key_tone() -> np.ndarray:
    return pulse(1000, 0.03, 0.3)


def call(kind: str = "bid") -> np.ndarray:
    """A bid beeps, a pass is low, a double is a warning."""
    if kind == "pass":
        return pulse(330, 0.05, 0.35)
    if kind == "double":
        return join(pulse(700, 0.05, 0.4), pulse(500, 0.05, 0.4),
                    pulse(700, 0.08, 0.4))
    return pulse(784, 0.08, 0.4)


def contract() -> np.ndarray:
    return join(bell(523, 0.1, 0.45), bell(784, 0.16, 0.45))


def dummy() -> np.ndarray:
    """The cards of dummy are laid down."""
    return join(*(pulse(400 + 60 * i, 0.035, 0.35) for i in range(6)))


def intro_start() -> np.ndarray:
    return intro_beeps(392, 440, 494, 587)


def intro_end() -> np.ndarray:
    return intro_beeps(587, 784, 988, 1175)
