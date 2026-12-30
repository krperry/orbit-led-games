"""The sounds of LED Reversi, all made from arithmetic. The handheld had a
few plain tones; nobody has written down how high they were."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import bell, intro_beeps, join, pulse, silence, soft


# ---- the handheld ----------------------------------------------------------
def pressed(mine: bool = True) -> np.ndarray:
    """A square is pressed, or the computer lights one."""
    return pulse((740, 988)[mine], 0.09, 0.4)


def done() -> np.ndarray:
    """The move is complete."""
    return join(pulse(988, 0.05, 0.35), silence(0.02),
                pulse(1319, 0.07, 0.35))


def illegal() -> np.ndarray:
    return pulse(196, 0.25, 0.4)


def melody() -> np.ndarray:
    """You have beaten the computer."""
    notes = ((659, 0.1), (784, 0.1), (1047, 0.1), (784, 0.1), (1047, 0.12),
             (1319, 0.3))
    return join(*(part for note, seconds in notes for part in (
        pulse(note, seconds, 0.4), silence(0.02))))


def low_melody() -> np.ndarray:
    """The computer has won."""
    return join(*(part for note in (523, 440, 349) for part in (
        pulse(note, 0.14, 0.4), silence(0.02))))


# ---- the new games ---------------------------------------------------------
def turn(count: int = 1, black: bool = True) -> np.ndarray:
    """Pieces turn over, one soft bell for each."""
    note = 523 if black else 784
    return join(*(bell(note * 2 ** (i / 12), 0.045, 0.45)
                  for i in range(min(count, 12))))


def hurry() -> np.ndarray:
    return pulse(1568, 0.04, 0.35)


# ---- for blind players -----------------------------------------------------
def square(what: int = 0) -> np.ndarray:
    """What lies there: nothing is low and soft, black is one tone and
    white is two."""
    if not what:
        return soft(294, 0.06, 0.5)
    tone = soft(587, 0.05, 0.6)
    return tone if what > 0 else join(tone, silence(0.03), tone)


def free() -> np.ndarray:
    """An empty square where you can move."""
    return join(soft(294, 0.04, 0.5), soft(880, 0.05, 0.5))


def typed() -> np.ndarray:
    return pulse(1047, 0.025, 0.3)


def intro_start() -> np.ndarray:
    return join(turn(3, True), silence(0.1), turn(4, False), silence(0.1))


def intro_end() -> np.ndarray:
    return intro_beeps(440, 554, 659, 880)
