"""The sounds of LED Darts, all made from arithmetic. As far as we know,
the handheld had only lights and no sound."""
import numpy as np

from tablesounds import *                                      # noqa: F403
from tablesounds import (bell, fall_off, intro_beeps, join, mix, noise,
                         pulse, silence, soft)


# ---- the lights of the handheld, for blind players -------------------------
def runs(light: int = 0) -> np.ndarray:
    """The light jumps. Each of the six has its own tone."""
    return soft(420 + 90 * light, 0.03, 0.4)


def stops(points: int = 0) -> np.ndarray:
    """It stays. More points are higher; a loss falls."""
    if points < 0:
        return join(pulse(262, 0.1, 0.4), pulse(196, 0.2, 0.4))
    if not points:
        return pulse(196, 0.15, 0.4)
    return join(*(pulse(440 + points * 14, 0.06, 0.4) for _ in range(
        1 + (points >= 20) + (points >= 50))), silence(0.02))


# ---- the new games ---------------------------------------------------------
def swing(close: int = 0) -> np.ndarray:
    """The mark swings: the closer to the middle, the higher (0 to 8)."""
    return soft(260 + 45 * close, 0.04, 0.45)


def lift(place: int = 0) -> np.ndarray:
    """The mark goes up, from 0 to 16."""
    return pulse(220 * 2 ** (place / 8), 0.035, 0.3, 0.3)


def middle() -> np.ndarray:
    """The mark is right over the target now."""
    return bell(1760, 0.06, 0.6)


def lands(times: int = 1) -> np.ndarray:
    """A dart in the board; doubles and triples ring too."""
    thud = mix(fall_off(noise(0.06, 0.7, 0.001, 9)), pulse(147, 0.06, 0.4))
    return thud if times < 2 else join(thud, silence(0.03), *(
        bell(1175, 0.07, 0.45) for _ in range(times)))


def bullseye() -> np.ndarray:
    return join(lands(1), *(bell(note, 0.08, 0.5)
                            for note in (1047, 1319, 1568)))


def miss() -> np.ndarray:
    """It falls on the floor."""
    return join(fall_off(noise(0.04, 0.4, 0.001, 3)), silence(0.09),
                pulse(110, 0.09, 0.4))


def bust() -> np.ndarray:
    return join(pulse(220, 0.12, 0.4), pulse(165, 0.25, 0.4))


# ---- choosing a target -----------------------------------------------------
def target(times: int = 1) -> np.ndarray:
    """Single, double, triple, or the bull (4 and 5)."""
    return soft((392, 523, 659, 784, 988)[times - 1], 0.05, 0.5)


def intro_start() -> np.ndarray:
    return join(*(part for i in (1, 2, 3) for part in (
        lands(i), silence(0.12))))


def intro_end() -> np.ndarray:
    return intro_beeps(440, 554, 659, 880)
