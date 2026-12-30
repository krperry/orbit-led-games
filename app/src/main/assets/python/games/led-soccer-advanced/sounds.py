"""The sounds of LED Soccer Advanced, all made from arithmetic.

The goal tune and the two notes of the kicks were measured in a video of the
handheld and made again.
"""
import numpy as np

from fieldsounds import *                                      # noqa: F403
from fieldsounds import (ROWS, bell, crowd, fall_off, flying, join, mix,
                         noise, pulse, silence, slide, soft, step, throw,
                         whistle)

GOAL_TUNE = ((490, 0.07), (490, 0.07), (490, 0.08), (590, 0.3), (490, 0.1),
             (590, 0.3))


def goal() -> np.ndarray:
    return join(*(part for note, seconds in GOAL_TUNE for part in (
        pulse(note * 2, seconds, 0.35), silence(0.03))))


def tick() -> np.ndarray:
    """Every second of the clock."""
    return pulse(1575, 0.006, 0.2)


def section() -> np.ndarray:
    """The section with the goal, or your own one."""
    return join(pulse(788, 0.08, 0.35), silence(0.04), pulse(788, 0.08,
                                                             0.35))


def low_kick() -> np.ndarray:
    return mix(fall_off(noise(0.05, 0.5, 0.001, 6)), pulse(350, 0.12, 0.4))


def high_kick() -> np.ndarray:
    return mix(fall_off(noise(0.05, 0.5, 0.001, 6)), pulse(1575, 0.12, 0.3))


def buzz() -> np.ndarray:
    """The handheld's sound for a ball that nobody has."""
    return pulse(120, 0.16, 0.4, 0.3)


def keeper(row: int = 2) -> np.ndarray:
    """The goalkeeper: a slow wobble at his row."""
    count = int(44100 * 0.13)
    t = np.arange(count) / 44100
    return soft(ROWS[row] * 1.5, 0.13, 0.5) * (
        0.6 + 0.4 * np.sin(2 * np.pi * 28 * t))


def aim(row: int = 4) -> np.ndarray:
    """The part of the goal that you aim at."""
    return join(bell(ROWS[row] * 2, 0.06, 0.6), bell(ROWS[row] * 2, 0.09,
                                                     0.6))


def shot(row: int = 4) -> np.ndarray:
    """A hard kick, and a note for the part of the goal."""
    return join(mix(fall_off(noise(0.06, 0.6, 0.001, 5)),
                    pulse(150, 0.07, 0.5)), bell(ROWS[row] * 2, 0.16, 0.7))


def windup() -> np.ndarray:
    """The computer is about to shoot."""
    return slide(250, 600, 0.4, 0.4)


def saved() -> np.ndarray:
    return join(fall_off(noise(0.08, 0.6, 0.001, 8)), keeper(2))


def blocked() -> np.ndarray:
    return mix(fall_off(noise(0.08, 0.6, 0.001, 5)), pulse(200, 0.1, 0.4))


def over() -> np.ndarray:
    return slide(600, 1800, 0.35, 0.35)


def intro_start() -> np.ndarray:
    return join(whistle(1), mix(crowd(1.8), join(silence(0.3), *(
        part for i in (1, 3, 5) for part in (throw(), silence(0.05),
                                             step(i), silence(0.22))))))


def intro_end() -> np.ndarray:
    return join(silence(0.15), shot(4), *(part for i in range(4) for part in
                (flying(4), silence(0.04))), goal(), crowd(0.9),
                silence(0.1))
