"""The sounds of LED Pinball, all made from arithmetic."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import (bell, fall_off, intro_beeps, join, mix, noise,
                         pulse, silence, slide, soft)


def shooter(power: int = 0) -> np.ndarray:
    """The spring is pulled: four steps up."""
    note = (262, 330, 415, 523)[power]
    return pulse(note, 0.3, 0.38)


def shot() -> np.ndarray:
    return slide(300, 1100, 0.3, 0.45)


def twang() -> np.ndarray:
    """The spring gate at the top."""
    return join(*(pulse(note, 0.03, 0.4, 0.3) for note in (
        500, 380, 500, 380, 500, 380)))


def bumper(number: int = 0, lit: bool = False) -> np.ndarray:
    """A bell, and two of them if the bumper is lit."""
    note = (1047, 1319, 1568)[number]
    return join(bell(note, 0.12, 0.6), bell(note, 0.16, 0.6)) if lit \
        else bell(note, 0.2, 0.55)


def lane() -> np.ndarray:
    return join(pulse(880, 0.05, 0.4), pulse(1175, 0.08, 0.4))


def target() -> np.ndarray:
    """A target is knocked out."""
    return join(fall_off(noise(0.05, 0.5, 0.001, 2)),
                pulse(660, 0.05, 0.4), pulse(990, 0.12, 0.4))


def flipper() -> np.ndarray:
    """Clunk."""
    return mix(fall_off(noise(0.05, 0.45, 0.001, 8)), pulse(140, 0.05, 0.4))


def hole(left: int = 1) -> np.ndarray:
    """The hole holds the ball and gives points."""
    return join(pulse(392, 0.06, 0.4), pulse(523, 0.06, 0.4))


def cave(lit: bool = False) -> np.ndarray:
    if not lit:
        return join(slide(500, 150, 0.2, 0.45), slide(150, 300, 0.12, 0.4))
    return join(*(slide(400 + i * 120, 900 + i * 200, 0.08, 0.42)
                  for i in range(5)))


def kicked() -> np.ndarray:
    """The kicker throws the ball back."""
    return mix(fall_off(noise(0.12, 0.5, 0.001, 3)),
               slide(200, 900, 0.14, 0.45))


def free_ball() -> np.ndarray:
    return join(*(pulse(note, 0.07, 0.4) for note in (
        523, 659, 784, 1047, 784, 1047)))


def bonus() -> np.ndarray:
    return join(*(pulse(note, 0.05, 0.4) for note in (
        660, 784, 660, 784, 988, 1175)))


def drain() -> np.ndarray:
    """The ball is lost."""
    return slide(700, 110, 0.5, 0.45)


def tilt() -> np.ndarray:
    return join(*(pulse(note, 0.09, 0.42, 0.3) for note in (
        220, 160, 220, 160)))


# ---- for blind players -----------------------------------------------------
def ball(height: int = 4) -> np.ndarray:
    """Where the ball is: 0 is at the bottom and 8 at the top."""
    return soft(240 * 2 ** (height / 4), 0.045, 0.5)


def ready(side: str = "left", flipper: bool = True) -> np.ndarray:
    """Press now: left is two low beeps, right is one high beep. For a nudge
    the sound is thin and quiet.
    """
    if side == "left":
        one = pulse(311, 0.05, 0.55 if flipper else 0.3,
                    0.5 if flipper else 0.12)
        return join(one, silence(0.03), one)
    return pulse(1245, 0.13, 0.5 if flipper else 0.3,
                 0.5 if flipper else 0.12)


def intro_start() -> np.ndarray:
    return join(bumper(0), bumper(1), bumper(2), silence(0.1))


def intro_end() -> np.ndarray:
    return join(shot(), bumper(0, True), intro_beeps(1047, 1319, 1568))
