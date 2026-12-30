"""The sounds of LED Tennis, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import (fall_off, intro_beeps, join, mix, noise, pulse,
                         silence, slide, soft)

NOTES = (277, 370, 494, 659, 880)        # the lanes from left to right


def racket(side: int = 0) -> np.ndarray:
    """Tock. The far side sounds higher and thinner."""
    note, duty = ((330, 0.5), (620, 0.25))[side]
    return mix(fall_off(noise(0.04, 0.5, 0.001, 3)),
               pulse(note, 0.06, 0.45, duty))


def toss() -> np.ndarray:
    """The ball is thrown up."""
    return slide(400, 900, 0.25, 0.4)


def now() -> np.ndarray:
    """The ball is there again: serve."""
    return pulse(1175, 0.09, 0.45)


def net() -> np.ndarray:
    return join(fall_off(noise(0.12, 0.5, 0.001, 8)),
                pulse(110, 0.15, 0.4, 0.3))


def long() -> np.ndarray:
    """Out."""
    return join(slide(700, 1300, 0.16, 0.4), pulse(165, 0.18, 0.4, 0.3))


def missed() -> np.ndarray:
    return slide(500, 120, 0.3, 0.45)


def point(mine: bool = True) -> np.ndarray:
    notes = (659, 880) if mine else (440, 330)
    return join(*(pulse(note, 0.09, 0.4) for note in notes))


def game_won(mine: bool = True) -> np.ndarray:
    notes = (523, 659, 784) if mine else (440, 370, 311)
    return join(*(part for note in notes for part in (
        pulse(note, 0.09, 0.4), silence(0.02))))


# ---- for blind players -----------------------------------------------------
def ball(lane: int = 2, mine: bool = True) -> np.ndarray:
    """The ball at a light: the more to the right, the higher. Your own half
    is full and round, the other one short and quiet.
    """
    note = NOTES[lane]
    return soft(note, 0.07, 0.6) if mine else soft(note, 0.03, 0.32)


def hit_now(lane: int = 2) -> np.ndarray:
    """The ball is at your end: hit it."""
    note = NOTES[lane]
    return join(pulse(note, 0.05, 0.5), silence(0.02),
                pulse(note, 0.05, 0.5), silence(0.02),
                pulse(note, 0.05, 0.5))


def aim(lane: int = 2) -> np.ndarray:
    """Where the ball will arrive: a bell-like slide to that lane."""
    note = NOTES[lane]
    return mix(slide(note * 2, note, 0.16, 0.45), soft(note, 0.16, 0.3))


def lane(number: int = 2) -> np.ndarray:
    """You stand in this lane."""
    return pulse(NOTES[number], 0.04, 0.35, 0.12)


def air() -> np.ndarray:
    """You hit the air."""
    return fall_off(noise(0.12, 0.45, 0.01, 2))


def intro_start() -> np.ndarray:
    return join(*(part for i in (0, 1, 0, 1) for part in (
        racket(i), silence(0.17))))


def intro_end() -> np.ndarray:
    return join(racket(0), silence(0.1), intro_beeps(523, 659, 784, 1047))
