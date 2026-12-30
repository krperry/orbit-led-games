"""The sounds of LED Checkers, all made from arithmetic. The handheld of 1978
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


def jump(count: int = 1, mine: bool = True) -> np.ndarray:
    """One knock for each man that is taken."""
    return join(*(take(mine) for _ in range(min(count, 6))))


def crown() -> np.ndarray:
    """A man becomes a king."""
    return join(*(bell(note, 0.09, 0.4) for note in (659, 880, 1319)))


# ---- for blind players -----------------------------------------------------
def square(what: int = 0) -> np.ndarray:
    """What stands there: nothing is low and soft, black men are one tone
    and white men are two. Kings are higher."""
    if not what:
        return soft(294, 0.06, 0.5)
    note = 523 if abs(what) == 1 else 784
    tone = soft(note, 0.05, 0.6)
    return tone if what > 0 else join(tone, silence(0.03), tone)


def blank() -> np.ndarray:
    """A light square, where nothing ever stands: a short, dull tick."""
    return soft(147, 0.03, 0.4)


def typed() -> np.ndarray:
    return pulse(1047, 0.025, 0.3)


def intro_start() -> np.ndarray:
    return join(*(part for i in (1, 0, 1, 0) for part in (
        put(bool(i)), silence(0.2))))


def intro_end() -> np.ndarray:
    return intro_beeps(440, 554, 659, 880)
