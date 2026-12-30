"""The sounds of LED Basketball Advanced, all made from arithmetic.

The fanfare was measured in a video of the handheld and made again. The other
sounds of the handheld follow its manual, which counts whistles and notes.
"""
import numpy as np

from fieldsounds import *                                      # noqa: F403
from fieldsounds import (bell, buzzer, crowd, fall_off, join, mix, noise,
                         pulse, silence, slide, soft, step, whistle)


def fanfare(points: int = 2) -> np.ndarray:
    """Three equal notes and a high one; for three points it comes twice."""
    notes = join(pulse(635, 0.2, 0.35), silence(0.17), pulse(635, 0.1, 0.35),
                 silence(0.06), pulse(635, 0.1, 0.35), silence(0.06),
                 pulse(848, 0.5, 0.35))
    return notes if points < 3 else join(notes, silence(0.1), notes)


def free_throw() -> np.ndarray:
    return join(pulse(635, 0.1, 0.35), silence(0.05), pulse(848, 0.3, 0.35))


def two_buzzers() -> np.ndarray:
    return join(buzzer(0.5), silence(0.15), buzzer(0.5))


def shot() -> np.ndarray:
    return mix(noise(0.06, 0.4, 0.02, 3), slide(350, 1100, 0.12, 0.4))


def blocked() -> np.ndarray:
    return mix(fall_off(noise(0.08, 0.6, 0.001, 5)), pulse(200, 0.1, 0.4))


def swish() -> np.ndarray:
    return mix(fall_off(noise(0.28, 0.5, 0.03, 2)),
               join(silence(0.05), bell(1047, 0.3, 0.5)))


def rim() -> np.ndarray:
    return join(bell(420, 0.09, 0.8), bell(390, 0.09, 0.6),
                bell(360, 0.14, 0.5))


def arc(beat: int = 1, steps: int = 4) -> np.ndarray:
    """The ball on its way: the notes rise, then fall."""
    height = float(np.sin(np.pi * beat / (steps + 1)))
    return soft(700 + 900 * height, 0.05, 0.4, 0.01)


def intro_start() -> np.ndarray:
    bounces = []
    for i in range(8):
        bounces += [step(i // 2) * (0.35 + i * 0.08),
                    silence(0.25 - i * 0.015)]
    return join(whistle(1), silence(0.2), mix(join(*bounces), crowd(1.6)))


def intro_end() -> np.ndarray:
    return join(silence(0.2), shot(), *(part for i in range(1, 6) for part
                in (arc(i, 5), silence(0.05))), swish(), fanfare(2),
                silence(0.2))
