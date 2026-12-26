"""The sounds of LED Basketball, all made from arithmetic.

A higher note always means nearer the hoop. Each thing on the court has its
own kind of sound: you are a round bouncing thump, the defenders are three
different buzzes, and the ball in the air is a clear whistle.
"""
import numpy as np

from waves import (RATE, bell, fall_off, join, mix, noise, pulse, silence,
                   slide, soft)

ROW_NOTES = (262, 330, 392, 494, 587)            # the court's rows


# ---- you -----------------------------------------------------------------
def step(row: int) -> np.ndarray:
    """A bounce of the ball at each step."""
    return mix(fall_off(noise(0.03, 0.35, 0.002, 12)),
               soft(ROW_NOTES[row], 0.07, 0.55))


def dribble(row: int) -> np.ndarray:
    """The same, quieter, while you stand still."""
    return step(row) * 0.45


def edge() -> np.ndarray:
    return soft(90, 0.1, 0.8)


def bump() -> np.ndarray:
    """You walked into a defender."""
    return mix(noise(0.08, 0.5, 0.01, 8), soft(110, 0.1, 0.5))


def spot_step(row: int) -> np.ndarray:
    """A step to a place where a shot can go in."""
    return mix(step(row), join(silence(0.03),
                               soft(ROW_NOTES[row] * 3, 0.06, 0.4)))


def open_way() -> np.ndarray:
    """Nobody is between you and the basket. Shoot!"""
    return join(bell(1568, 0.05, 0.8), bell(2093, 0.09, 0.8))


# ---- the defenders -------------------------------------------------------
def defender(number: int, ahead: int) -> np.ndarray:
    """ahead is how many rows nearer the hoop than you it is, -4 to 4."""
    if number == 0:                              # a low growl
        note = 131 * 2 ** (ahead / 5)
        return mix(pulse(note, 0.09, 0.5, 0.5),
                   pulse(note * 1.02, 0.09, 0.3, 0.5))
    if number == 1:                              # two quick thin buzzes
        note = 330 * 2 ** (ahead / 5)
        part = pulse(note, 0.035, 0.45, 0.15)
        return join(part, silence(0.02), part)
    note = 700 * 2 ** (ahead / 5)                # a wobble, high up
    t = np.arange(int(RATE * 0.1)) / RATE
    return soft(note, 0.1, 0.4) * (0.6 + 0.4 * np.sin(2 * np.pi * 40 * t))


def reach() -> np.ndarray:
    """A defender next to you is about to grab for the ball. Move!"""
    part = slide(500, 1100, 0.06, 0.6)
    return join(part, silence(0.03), part, silence(0.03), part)


def slip() -> np.ndarray:
    """The grab failed."""
    return slide(700, 300, 0.12, 0.35)


# ---- the shot ------------------------------------------------------------
def meter(level: int, right: bool) -> np.ndarray:
    """The meter climbs. The right light rings with a second, higher note."""
    note = 300 * 2 ** (level / 6)
    wave = soft(note, 0.08, 0.5)
    if right:
        wave = mix(wave, bell(note * 3, 0.09, 0.8))
    return wave


def arc(beat: int, steps: int) -> np.ndarray:
    """The ball in the air: the notes rise, then fall."""
    height = np.sin(np.pi * beat / (steps + 1))
    return soft(700 + 900 * float(height), 0.05, 0.4, 0.01)


def whole_shot(steps: int) -> np.ndarray:
    return join(*(part for beat in range(1, steps + 1)
                  for part in (arc(beat, steps), silence(0.04))))


def let_go() -> np.ndarray:
    return noise(0.06, 0.4, 0.02, 3)


def swish() -> np.ndarray:
    """Through the net."""
    return mix(fall_off(noise(0.28, 0.5, 0.03, 2)),
               join(silence(0.05), bell(1047, 0.35, 0.5)))


def rim() -> np.ndarray:
    """A miss: the ball rattles off the rim."""
    return join(bell(420, 0.09, 0.8), bell(390, 0.09, 0.6),
                bell(360, 0.14, 0.5))


def loose(row: int) -> np.ndarray:
    """The loose ball bounces. The row is its note, as for your steps."""
    return join(bell(ROW_NOTES[row] * 2, 0.08, 0.7), silence(0.02),
                bell(ROW_NOTES[row] * 2, 0.06, 0.35))


def rebound() -> np.ndarray:
    """The ball is yours again."""
    return join(soft(392, 0.06, 0.5), soft(587, 0.1, 0.5))


def jump() -> np.ndarray:
    """You jumped too soon or too far away."""
    return noise(0.12, 0.3, 0.05, 8)


def hoop() -> np.ndarray:
    """Where the hoop is, when you ask for it."""
    return join(bell(1175, 0.12, 0.6), bell(1175, 0.3, 0.6))


# The original's sounds. Notes and times were measured in videos of it.
def blocked() -> np.ndarray:
    """A defender stopped the shot."""
    return pulse(2540, 0.08, 0.35, 0.5)


def basket() -> np.ndarray:
    """Ta-taaa! Two points."""
    return join(pulse(3186, 0.2, 0.35, 0.5), pulse(2540, 0.58, 0.35, 0.5))


def referee() -> np.ndarray:
    """The whistle: three notes in quick turns."""
    turn = [pulse(note, 0.0155, 0.35, 0.5) for note in (2842, 3251, 3789)]
    return join(*(turn * 16))


def buzzer(seconds: float = 1.5) -> np.ndarray:
    """The end of a quarter, or of the game when it is long."""
    return mix(pulse(1600, seconds, 0.2, 0.5), pulse(2675, seconds, 0.2, 0.5))


def clock_tick() -> np.ndarray:
    """The pace of the defense."""
    return pulse(2540, 0.006, 0.35, 0.5)


# ---- the clock and the score ---------------------------------------------
def hurry() -> np.ndarray:
    """One of the last five seconds of the shot clock. Short and thin."""
    return pulse(2100, 0.025, 0.5, 0.1)


def points(count: int) -> np.ndarray:
    return join(*([pulse(660, 0.09, 0.5, 0.3), silence(0.05)] * count))


def lost() -> np.ndarray:
    """The other side has the ball."""
    return join(pulse(330, 0.12, 0.5, 0.3), pulse(220, 0.2, 0.5, 0.3))


def whistle() -> np.ndarray:
    """A possession starts."""
    t = np.arange(int(RATE * 0.22)) / RATE
    return soft(2300, 0.22, 0.3, 0.02) * (0.7 + 0.3 * np.sign(
        np.sin(2 * np.pi * 32 * t)))


def horn() -> np.ndarray:
    """The end of a quarter."""
    return mix(pulse(233, 0.7, 0.45, 0.4, 0.02),
               pulse(294, 0.7, 0.35, 0.4, 0.02))


def final_horn() -> np.ndarray:
    return join(horn(), silence(0.12), horn())


# ---- the opening announcement --------------------------------------------
def intro_start() -> np.ndarray:
    """An empty gym: the whistle, then a dribble that comes closer."""
    bounces = []
    for i in range(8):
        bounces += [step(i // 2) * (0.35 + i * 0.08),
                    silence(0.27 - i * 0.015)]
    return join(whistle(), silence(0.4), *bounces)


def intro_end() -> np.ndarray:
    """Two quick steps, a shot, and the net."""
    return join(silence(0.25), step(3), silence(0.12), step(4),
                silence(0.15), let_go(), whole_shot(5), silence(0.05),
                swish(), silence(0.1), points(2), horn() * 0.8,
                silence(0.2))
