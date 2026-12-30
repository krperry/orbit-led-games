"""Sounds that the games with teams share, made from arithmetic.

This file is the same in all games that have it. sounds.py takes them over
and adds the game's own. A higher note always means farther up the picture.
"""
import numpy as np

from waves import (RATE, bell, fall_off, join, mix, noise, pulse, silence,
                   slide, soft)

ROWS = (262, 294, 330, 392, 440, 523, 587, 659, 784)   # from the bottom


# ---- you and your team ---------------------------------------------------
def step(row: int = 0, good: bool = False) -> np.ndarray:
    """A step with the ball. A second, high note: shoot from here."""
    wave = mix(fall_off(noise(0.03, 0.35, 0.002, 12)),
               soft(ROWS[row], 0.07, 0.55))
    return mix(wave, join(silence(0.03), soft(ROWS[row] * 3, 0.06, 0.4))) \
        if good else wave


def own_step(row: int = 0) -> np.ndarray:
    """Your step as a defender: only the note."""
    return soft(ROWS[row], 0.035, 0.4)


def mate(number: int = 1, row: int = 0, free: bool = False) -> np.ndarray:
    """A team-mate: a bell, or two short notes for the second one. When a
    high note rings with it, a pass would get there."""
    note = ROWS[row] * 2
    wave = bell(note, 0.09, 0.6) if number == 1 else join(
        soft(note, 0.03, 0.4), silence(0.015), soft(note, 0.03, 0.4))
    return join(wave, bell(3136, 0.05, 0.55)) if free else wave


def shot_open() -> np.ndarray:
    """Two quick bells: nobody is in the way of a shot."""
    return join(bell(1568, 0.05, 0.8), bell(2093, 0.09, 0.8))


def edge() -> np.ndarray:
    return soft(90, 0.1, 0.8)


def bump() -> np.ndarray:
    return mix(noise(0.08, 0.5, 0.01, 8), soft(110, 0.1, 0.5))


# ---- the others ------------------------------------------------------------
def defender(ahead: int = 0) -> np.ndarray:
    """A low buzz. ahead is how many rows higher than you, -4 to 4."""
    note = 165 * 2 ** (max(-4, min(4, ahead)) / 4)
    return mix(pulse(note, 0.09, 0.5, 0.5), pulse(note * 1.02, 0.09, 0.3))


def close_one(ahead: int = 0) -> np.ndarray:
    """A defender right beside you: two quick buzzes."""
    note = 330 * 2 ** (max(-1, min(1, ahead)) / 2)
    part = pulse(note, 0.035, 0.45, 0.15)
    return join(part, silence(0.02), part)


def runner(bend: int = 0, near: bool = False) -> np.ndarray:
    """The ball, when you defend. It bends up or down to its row."""
    wave = soft(500, 0.07, 0.6) if bend == 0 else slide(
        500, 500 * 1.6 ** bend, 0.08, 0.6)
    return join(wave, wave) if near else wave


def reach() -> np.ndarray:
    """Somebody beside you is about to take the ball. Move, or pass!"""
    part = slide(500, 1100, 0.06, 0.6)
    return join(part, silence(0.03), part, silence(0.03), part)


def slip() -> np.ndarray:
    """The hand missed the ball."""
    return slide(700, 300, 0.12, 0.35)


# ---- the ball ----------------------------------------------------------------
def throw() -> np.ndarray:
    return mix(noise(0.07, 0.35, 0.02, 4), slide(450, 900, 0.09, 0.35))


def flying(row: int = 0) -> np.ndarray:
    return soft(ROWS[row] * 2, 0.035, 0.35)


def catch() -> np.ndarray:
    """A team-mate has the pass, and now you are that one."""
    return join(soft(392, 0.05, 0.5), soft(587, 0.08, 0.5))


def loose(row: int = 0) -> np.ndarray:
    """The ball lies free. The note is its row."""
    return join(bell(ROWS[row] * 2, 0.08, 0.7), silence(0.02),
                bell(ROWS[row] * 2, 0.06, 0.35))


def meter(light: int = 1, good: bool = False) -> np.ndarray:
    """The meter rises. A good light has a bell in it."""
    note = 300 * 2 ** (light / 6)
    wave = soft(note, 0.08, 0.5)
    return mix(wave, bell(note * 3, 0.09, 0.8)) if good else wave


def hurry() -> np.ndarray:
    return pulse(2100, 0.025, 0.5, 0.1)


def lost() -> np.ndarray:
    return join(pulse(330, 0.12, 0.4, 0.3), pulse(220, 0.2, 0.4, 0.3))


def whistle(times: int = 1, seconds: float = 0.36) -> np.ndarray:
    turn = [pulse(note, 0.0155, 0.3) for note in (2476, 2210, 2790)]
    blow = join(*(turn * round(seconds / 0.0465)))
    return join(*(part for _ in range(times) for part in (
        blow, silence(0.07))))


def buzzer(seconds: float = 0.8) -> np.ndarray:
    return pulse(435, seconds, 0.35, 0.4)


def win() -> np.ndarray:
    return join(*(part for note in (523, 659, 784, 659, 784, 1047)
                  for part in (pulse(note, 0.1, 0.4), silence(0.02))))


def lose() -> np.ndarray:
    return join(*(part for note in (392, 330, 262, 196)
                  for part in (pulse(note, 0.16, 0.4), silence(0.02))))


def crowd(seconds: float = 1.0) -> np.ndarray:
    """People far away, for the opening announcement."""
    count = int(RATE * seconds)
    return noise(seconds, 0.25, 0.3, 14) * (0.8 + 0.2 * np.sin(
        2 * np.pi * 3 * np.arange(count) / RATE))
