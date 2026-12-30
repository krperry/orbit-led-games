"""The sounds of LED Maze, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import (bell, fall_off, intro_beeps, join, mix, noise,
                         pulse, silence, slide, soft)

# Always the same: north is high, south is low, east and west between
SIDES = {"north": 880, "east": 587, "south": 294, "west": 440}
ROWS = (988, 784, 587, 440, 330)


def notes(*tones, length=0.12) -> np.ndarray:
    return join(*(part for tone in tones for part in (
        pulse(tone, length, 0.4), silence(0.025))))


# ---- the original ----------------------------------------------------------
def green_song() -> np.ndarray:
    return notes(523, 659, 523, 784, 1047, length=0.13)


def red_song() -> np.ndarray:
    return notes(587, 440, 349, 440, 294, length=0.13)


def winner() -> np.ndarray:
    """A fanfare of its own."""
    return join(notes(523, 523, 698, length=0.11), notes(880, length=0.24),
                notes(698, length=0.1), notes(1047, length=0.42))


def raspberry() -> np.ndarray:
    return mix(pulse(82, 0.55, 0.35, 0.3), pulse(87, 0.55, 0.3, 0.2))


def tick_tock(which: int = 0) -> np.ndarray:
    return pulse((1400, 1000)[which], 0.018, 0.3)


def marker() -> np.ndarray:
    return join(pulse(740, 0.05, 0.4), pulse(988, 0.08, 0.4))


# ---- the mazes -------------------------------------------------------------
def walk(new: bool = True) -> np.ndarray:
    """A step. Twice as short where you have been before."""
    if new:
        return mix(fall_off(noise(0.05, 0.4, 0.001, 5)),
                   pulse(196, 0.06, 0.35))
    return fall_off(noise(0.03, 0.35, 0.001, 9))


def bump() -> np.ndarray:
    return mix(pulse(98, 0.16, 0.45), fall_off(noise(0.1, 0.4, 0.001, 9)))


def locked() -> np.ndarray:
    return join(pulse(220, 0.06, 0.4), silence(0.03), pulse(220, 0.06, 0.4),
                silence(0.03), pulse(147, 0.16, 0.4))


def door() -> np.ndarray:
    return join(pulse(1175, 0.03, 0.35), slide(160, 320, 0.25, 0.4))


def key() -> np.ndarray:
    return join(bell(1319, 0.1, 0.4), bell(1760, 0.2, 0.4))


def treasure() -> np.ndarray:
    return join(*(bell(tone, 0.08, 0.4) for tone in (784, 988, 1319)),
                bell(1568, 0.25, 0.4))


def turn(mine: bool = True) -> np.ndarray:
    return notes(*((659, 880) if mine else (494, 392)), length=0.07)


# ---- for blind players -----------------------------------------------------
def square(row: int = 0) -> np.ndarray:
    """A square of the original: high rows sound high."""
    return soft(ROWS[row], 0.12, 0.55)


def openings(ways: tuple = ("north",)) -> np.ndarray:
    """One note for each open side, always in the order north, east,
    south, west."""
    return join(*(part for way in SIDES if way in ways for part in (
        soft(SIDES[way], 0.075, 0.55), silence(0.03))))


def intro_start() -> np.ndarray:
    return join(green_song(), silence(0.1), red_song())


def intro_end() -> np.ndarray:
    return intro_beeps(392, 523, 659, 784)
