"""The sounds of LED Memory Match, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import (bell, fall_off, intro_beeps, join, mix, noise,
                         pulse, silence, slide)

NAMES = ("bird", "engine", "doorbell", "siren", "frog", "clock", "drum",
         "whistle")


def panel(number: int = 0) -> np.ndarray:
    """One of the eight sounds behind the panels."""
    if number == 0:                      # bird
        return join(*(part for _ in range(3) for part in (
            slide(1800, 2600, 0.07, 0.4), silence(0.05))))
    if number == 1:                      # engine
        return join(*(pulse(70 + i % 2 * 14, 0.045, 0.5, 0.3)
                      for i in range(10)))
    if number == 2:                      # doorbell
        return join(bell(784, 0.2, 0.55), bell(622, 0.32, 0.55))
    if number == 3:                      # siren
        return join(*(part for _ in range(2) for part in (
            slide(500, 900, 0.13, 0.4), slide(900, 500, 0.13, 0.4))))
    if number == 4:                      # frog
        return join(*(part for _ in range(2) for part in (
            pulse(180, 0.03, 0.5), pulse(260, 0.03, 0.5),
            pulse(180, 0.03, 0.5), pulse(300, 0.06, 0.5), silence(0.08))))
    if number == 5:                      # clock
        return join(*(part for i in range(4) for part in (
            pulse(1500 if i % 2 else 1100, 0.012, 0.55), silence(0.11))))
    if number == 6:                      # drum
        return join(*(part for length in (0.09, 0.09, 0.2) for part in (
            mix(fall_off(noise(length, 0.45, 0.001, 6)),
                slide(220, 80, length, 0.5)), silence(0.04))))
    return slide(1500, 200, 0.5, 0.42)   # falling whistle


def turn_over() -> np.ndarray:
    """A panel opens in the games with pictures."""
    return join(pulse(500, 0.03, 0.35), pulse(750, 0.05, 0.35))


def match(mine: bool = True) -> np.ndarray:
    notes = (659, 784, 1047) if mine else (523, 440, 349)
    return join(*(pulse(note, 0.07, 0.38) for note in notes))


def miss() -> np.ndarray:
    return join(pulse(262, 0.09, 0.4), pulse(196, 0.14, 0.4))


def melody(two: bool = False) -> np.ndarray:
    """The game begins."""
    return join(*(pulse(note, 0.09, 0.38) for note in (
        523, 659, 523, 784, 659, 1047)))


def flip() -> np.ndarray:
    """Panels change their colour."""
    return join(*(slide(400 + i * 150, 700 + i * 150, 0.07, 0.4)
                  for i in range(3)))


def tick() -> np.ndarray:
    return pulse(1300, 0.05, 0.4)


def intro_start() -> np.ndarray:
    return join(panel(2), silence(0.15))


def intro_end() -> np.ndarray:
    return join(panel(2), silence(0.1), intro_beeps(784, 1047))
