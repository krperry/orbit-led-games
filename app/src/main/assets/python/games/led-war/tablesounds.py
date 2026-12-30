"""Sounds that many of the card and board games share.

This file is the same in all games that have it. sounds.py takes them over
and adds the game's own.
"""
import numpy as np

from waves import (bell, fall_off, join, mix, noise, pulse, silence, slide,
                   soft)


# ---- for blind players ---------------------------------------------------
def step() -> np.ndarray:
    return soft(620, 0.02, 0.3)


def edge() -> np.ndarray:
    return soft(110, 0.07, 0.7)


def refused() -> np.ndarray:
    return join(soft(300, 0.07, 0.6), silence(0.03), soft(225, 0.13, 0.6))


def mark() -> np.ndarray:
    return join(soft(700, 0.03, 0.5), soft(1050, 0.05, 0.5))


def unmark() -> np.ndarray:
    return join(soft(1050, 0.03, 0.5), soft(700, 0.05, 0.5))


def your_turn() -> np.ndarray:
    return join(bell(880, 0.09, 0.45), bell(1175, 0.14, 0.45))


# ---- the game's own beeps ------------------------------------------------
def beep(note: float = 880, seconds: float = 0.08) -> np.ndarray:
    return pulse(note, seconds, 0.4)


def place() -> np.ndarray:
    return mix(fall_off(noise(0.05, 0.5, 0.001, 3)), pulse(520, 0.05, 0.3))


def draw_card() -> np.ndarray:
    return fall_off(noise(0.09, 0.5, 0.002, 2))


def trick(mine: bool = True) -> np.ndarray:
    """Four cards are gathered: up for your side, down for another."""
    notes = (660, 880) if mine else (440, 330)
    return join(*(pulse(note, 0.06, 0.35) for note in notes))


def shuffle() -> np.ndarray:
    return join(*(part for i in range(7) for part in (
        fall_off(noise(0.04, 0.35 + i * 0.02, 0.001, 2)), silence(0.02))))


def win() -> np.ndarray:
    return join(*(part for note in (523, 659, 784, 659, 784, 1047)
                  for part in (pulse(note, 0.1, 0.4), silence(0.02))))


def lose() -> np.ndarray:
    return join(*(part for note in (392, 330, 262, 196)
                  for part in (pulse(note, 0.16, 0.4), silence(0.02))))


def tie() -> np.ndarray:
    return join(pulse(440, 0.12, 0.4), silence(0.05), pulse(440, 0.12, 0.4),
                silence(0.05), pulse(440, 0.2, 0.4))


def point() -> np.ndarray:
    return join(pulse(784, 0.07, 0.4), pulse(1047, 0.12, 0.4))


def bad() -> np.ndarray:
    """The buzz of a handheld."""
    return pulse(110, 0.35, 0.45, 0.3)


def hit() -> np.ndarray:
    return mix(fall_off(noise(0.16, 0.5, 0.001, 5)), slide(500, 140, 0.16,
                                                          0.5))


def intro_beeps(*notes: float) -> np.ndarray:
    return join(*(part for note in notes for part in (
        pulse(note, 0.11, 0.4), silence(0.05))), silence(0.25))
