"""The sounds of LED Bowling, all made from arithmetic.

Low notes are on the left of the lane and high notes on the right, for the
aim, the ball and the pins alike. So one ear is enough.
"""
import numpy as np

from waves import (RATE, bell, fall_off, join, mix, noise, pulse, silence,
                   slide, soft)


def note(x: float) -> float:
    """The pitch of a place across the lane, from -3.6 to 3.6."""
    return 440 * 2 ** (x / 3.6)


# ---- before the ball rolls -----------------------------------------------
def stand(x: float) -> np.ndarray:
    """Where you stand: two quick taps of a shoe on wood."""
    tap = mix(fall_off(noise(0.03, 0.4, 0.002, 10)), soft(note(x), 0.05,
                                                          0.6))
    return join(tap, silence(0.04), tap)


def aim(x: float) -> np.ndarray:
    """The aim. A bell in it means that it points at pin 1."""
    wave = soft(note(x), 0.09, 0.5)
    return mix(wave, bell(1760, 0.12, 0.7)) if abs(x) < 0.01 else wave


def aimed(x: float) -> np.ndarray:
    """The aim stands still now."""
    return join(soft(note(x), 0.07, 0.6), silence(0.03),
                soft(note(x), 0.14, 0.6))


def meter(level: int, right: bool) -> np.ndarray:
    """The power climbs. The right power has a bell in it."""
    tone = 260 * 2 ** (level / 6)
    wave = pulse(tone, 0.07, 0.35, 0.3)
    return mix(wave, bell(tone * 3, 0.1, 0.8)) if right else wave


def edge() -> np.ndarray:
    return soft(80, 0.1, 0.8)


# ---- the ball ------------------------------------------------------------
def throw() -> np.ndarray:
    """The ball lands on the lane."""
    return mix(soft(70, 0.18, 0.8), fall_off(noise(0.12, 0.5, 0.002, 40)))


def roll(beat: int, x: float) -> np.ndarray:
    """The ball rumbles. Its note is its place, and it gets brighter."""
    rumble = noise(0.17, 0.25, 0.02, 60 - 4 * beat)
    return mix(rumble, soft(note(x), 0.1, 0.25 + 0.02 * beat, 0.02))


def hook(way: int) -> np.ndarray:
    return slide(*((500, 750) if way > 0 else (500, 330)), 0.07, 0.5)


def gutter() -> np.ndarray:
    """The ball drops and rattles along the gutter."""
    return join(soft(95, 0.12, 0.9), *(
        mix(soft(60, 0.09, 0.5), noise(0.09, 0.3, 0.02, 50))
        for _ in range(5)))


# ---- the pins ------------------------------------------------------------
def pin(x: float) -> np.ndarray:
    """One pin is knocked over: a hollow wooden clack."""
    tone = note(x)
    return mix(fall_off(noise(0.025, 0.6, 0.001, 3)),
               bell(tone * 2, 0.09, 0.7), bell(tone * 3.1, 0.05, 0.4))


def pin_there(x: float, row: int) -> np.ndarray:
    """A pin that stands. The back rows ring shorter and thinner."""
    return bell(note(x), 0.24 - 0.04 * row, 0.8 - 0.1 * row)


def crash() -> np.ndarray:
    """All ten pins, for the lessons."""
    out = np.zeros(int(RATE * 0.7))
    for i, x in enumerate((0, 1, -1, 2, 0, -2, 3, 1, -1, -3)):
        start, wave = int(RATE * i * 0.055), pin(x) * 0.6
        out[start:start + len(wave)] += wave
    return out


def strike() -> np.ndarray:
    return join(*(part for tone in (523, 659, 784, 1047)
                  for part in (pulse(tone, 0.08, 0.5, 0.3), silence(0.02))),
                pulse(1047, 0.3, 0.5, 0.3, 0.05))


def spare() -> np.ndarray:
    return join(pulse(523, 0.09, 0.5, 0.3), silence(0.03),
                pulse(784, 0.25, 0.5, 0.3, 0.05))


def no_pins() -> np.ndarray:
    return join(pulse(247, 0.12, 0.45, 0.3), pulse(185, 0.2, 0.45, 0.3))


def next_ball() -> np.ndarray:
    """The machine sets the pins."""
    return mix(noise(0.3, 0.2, 0.1, 30), slide(90, 140, 0.3, 0.4, 0.05))


def over() -> np.ndarray:
    return join(pulse(392, 0.15, 0.5, 0.3), silence(0.04),
                pulse(523, 0.15, 0.5, 0.3), silence(0.04),
                pulse(659, 0.6, 0.5, 0.3, 0.1))


# ---- the original game ---------------------------------------------------
def ball_at(x: int, row: int) -> np.ndarray:
    """The ball rolls through a row. The middle has a bell in it."""
    wave = mix(noise(0.05, 0.25, 0.005, 40 - 4 * row),
               soft(note(x), 0.05, 0.6))
    return mix(wave, bell(1760, 0.05, 0.6)) if x == 0 else wave


# These sound like the handheld. The beep of the pins was measured.
def rising_tone(seconds: float) -> np.ndarray:
    return slide(500, 1500, max(0.1, seconds), 0.18, 0.02)


def foul_tone() -> np.ndarray:
    return slide(1400, 200, 0.6, 0.45, 0.02)


def pin_beep() -> np.ndarray:
    return pulse(3531, 0.09, 0.3, 0.5)


def fanfare() -> np.ndarray:
    return join(*(pulse(tone, 0.09, 0.4, 0.5)
                  for tone in (784, 988, 1175, 1568, 1976, 2349)))


# ---- the opening announcement --------------------------------------------
def lane(beats: int = 12) -> np.ndarray:
    return join(throw(), *(roll(beat, 0.6) for beat in range(1, beats)))


def intro_start() -> np.ndarray:
    """A busy bowling alley: a ball rolls far away, and pins fall."""
    far = join(lane(), crash()) * 0.45
    return mix(noise(len(far) / RATE, 0.05, 0.5, 80), far)


def intro_end() -> np.ndarray:
    """Your turn: shoes, a roll and a strike."""
    return join(silence(0.2), stand(0.0), silence(0.3), lane(), crash(),
                strike(), silence(0.3))
