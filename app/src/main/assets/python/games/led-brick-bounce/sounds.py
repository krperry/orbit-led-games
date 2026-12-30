"""The sounds of LED Brick Bounce, all made from arithmetic. Both handhelds
had one simple beeper; nobody has written down its notes."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import (bell, fall_off, intro_beeps, join, mix, noise,
                         pulse, silence, slide, soft)


def height(place: int) -> float:
    """The note of a column, 0 to 10: low is left, high is right."""
    return 262 * 2 ** (place / 5)


# ---- the ball --------------------------------------------------------------
def racket() -> np.ndarray:
    return pulse(440, 0.06, 0.45)


def side() -> np.ndarray:
    """The ball bounces off the edge."""
    return pulse(330, 0.03, 0.3)


def brick(row: int = 0) -> np.ndarray:
    """A brick breaks. Higher rows sound higher."""
    return pulse(1175 * 2 ** (-row / 6), 0.07, 0.4)


def crack() -> np.ndarray:
    """A hard brick is hit for the first time."""
    return mix(fall_off(noise(0.05, 0.4, 0.001, 3)),
               pulse(587, 0.05, 0.35))


def steel() -> np.ndarray:
    return bell(1976, 0.12, 0.5)


def missed() -> np.ndarray:
    return slide(330, 98, 0.45, 0.45)


def one_missed() -> np.ndarray:
    return slide(440, 220, 0.18, 0.4)


def wall_gone() -> np.ndarray:
    return join(*(part for note in (523, 659, 784, 1047) for part in (
        pulse(note, 0.08, 0.4), silence(0.02))))


def serve() -> np.ndarray:
    return slide(330, 880, 0.12, 0.4)


def air() -> np.ndarray:
    """You hit nothing."""
    return fall_off(noise(0.1, 0.3, 0.03, 5))


def gift() -> np.ndarray:
    return join(*(bell(note, 0.07, 0.5) for note in (1047, 1319, 1760)))


def new_row() -> np.ndarray:
    return join(pulse(196, 0.07, 0.4), silence(0.03), pulse(165, 0.1, 0.4))


def over() -> np.ndarray:
    return join(*(part for note in (440, 349, 262) for part in (
        pulse(note, 0.16, 0.4), silence(0.03))))


# ---- for blind players -----------------------------------------------------
def lands(place: int = 0, second: bool = False) -> np.ndarray:
    """Where the ball will come down: a fall to the note of the column. The
    second ball buzzes."""
    low = height(place)
    if second:
        return join(pulse(low * 1.5, 0.05, 0.3, 0.25),
                    pulse(low, 0.12, 0.35, 0.25))
    return join(slide(low * 2, low, 0.09, 0.4), soft(low, 0.09, 0.6))


def step(place: int = 0, under: bool = False) -> np.ndarray:
    """The paddle moves. It rings when it is under the ball's place."""
    low = height(place)
    tone = pulse(low, 0.03, 0.3)
    return mix(tone, bell(2093, 0.05, 0.5)) if under else tone


def ball(place: int = 0, close: int = 0) -> np.ndarray:
    """The ball comes down through a column; close grows from 0 to 3."""
    return soft(height(place), 0.03 + 0.008 * close, 0.25 + 0.1 * close)


def near(close: int = 0) -> np.ndarray:
    """One button: the ball comes nearer, 0 to 3."""
    return soft(330 * 2 ** (close / 4), 0.04, 0.45)


def now() -> np.ndarray:
    """One button: hit it."""
    return pulse(1480, 0.05, 0.4)


def typed() -> np.ndarray:
    return pulse(1047, 0.025, 0.3)


def intro_start() -> np.ndarray:
    return join(*(part for i in (4, 2, 0) for part in (
        racket(), silence(0.1), brick(i), silence(0.1))))


def intro_end() -> np.ndarray:
    return intro_beeps(440, 554, 659, 880)
