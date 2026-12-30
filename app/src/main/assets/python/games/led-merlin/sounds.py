"""The sounds of LED Merlin, all made from arithmetic.

Every button has a note of its own: 1 is a low sol, 2 to 9 are a scale from
do to do, and 10 is the re above it. 0 is a rest.
"""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import intro_beeps, join, pulse, silence, slide, soft

SCALE = (0, 196, 262, 294, 330, 349, 392, 440, 494, 523, 587)
SIGNALS = (262, 330, 392, 523, 659)


def note(button: int) -> np.ndarray:
    if not button:                       # a rest: only a small tick
        return soft(90, 0.05, 0.5)
    return pulse(SCALE[button], 0.26, 0.4)


def signal(number: int) -> np.ndarray:
    """1 to 5 beats too, so that nobody needs to know pitches."""
    part = pulse(SIGNALS[number], 0.05, 0.4)
    return join(*(piece for _ in range(number + 1)
                  for piece in (part, silence(0.02))))


def place_other() -> np.ndarray:
    return pulse(330, 0.09, 0.4)


def turned(on: int) -> np.ndarray:
    return slide(400, 700, 0.07, 0.4) if on else slide(700, 400, 0.07, 0.4)


def tick_on() -> np.ndarray:
    return soft(980, 0.03, 0.45)


def tick_off() -> np.ndarray:
    return soft(240, 0.03, 0.55)


def intro_start() -> np.ndarray:
    return intro_beeps(262, 330, 392, 523)


def intro_end() -> np.ndarray:
    return intro_beeps(392, 523, 659, 523, 784)
