"""The sounds of LED Space Defense, all made from arithmetic.

Each sector has its own note, low on the left and high on the right. What
comes down pings in the note of its sector, quicker as it gets near.
"""
import numpy as np

from waves import (bell, fall_off, join, mix, noise, pulse, silence, slide,
                   soft)

NOTES = (196, 294, 440, 659, 988)        # sectors 0 to 4, left to right


def ping(kind: str, sector: int, near: bool) -> np.ndarray:
    note = NOTES[sector]
    if kind == "meteor":                 # a rough knock
        wave = mix(pulse(note, 0.07, 0.4, 0.3),
                   fall_off(noise(0.05, 0.35, 0.001, 5)))
    elif kind == "drone":                # a quick trill
        wave = join(*(pulse(note * bend, 0.016, 0.42, 0.15)
                      for bend in (1, 1.12, 1, 1.12, 1)))
    else:                                # two soft bells
        wave = join(bell(note, 0.06, 0.6), bell(note * 1.5, 0.1, 0.6))
    if near:                             # in reach of a pulse: a sharp edge
        wave = mix(wave, fall_off(pulse(note * 4, 0.02, 0.2, 0.3)))
    return wave


def drifted(start: int, end: int) -> np.ndarray:
    """A drone goes over to the next sector."""
    return slide(NOTES[start], NOTES[end], 0.12, 0.45)


def warning(sector: int) -> np.ndarray:
    """It is just above the station, on this side."""
    note = NOTES[sector]
    return join(*(part for _ in range(2) for part in (
        pulse(note * 2, 0.045, 0.45, 0.5), silence(0.025))))


def moved(sector: int) -> np.ndarray:
    """You: a clean, round tone."""
    return soft(NOTES[sector], 0.06, 0.6)


def lined_up() -> np.ndarray:
    """A hazard is in reach, straight above you."""
    return join(soft(1800, 0.02, 0.45), silence(0.015),
                soft(1800, 0.02, 0.45))


def edge() -> np.ndarray:
    return soft(75, 0.1, 0.8)


def beam(sector: int) -> np.ndarray:
    """The pulse goes up."""
    return mix(slide(NOTES[sector], NOTES[sector] * 3, 0.12, 0.45),
               fall_off(noise(0.08, 0.2, 0.001, 2)))


def not_ready() -> np.ndarray:
    return join(soft(130, 0.04, 0.8), silence(0.02), soft(130, 0.04, 0.8))


def no_energy() -> np.ndarray:
    return slide(250, 60, 0.25, 0.7)


def energy_back() -> np.ndarray:
    return slide(400, 900, 0.14, 0.4)


def nothing_hit() -> np.ndarray:
    return fall_off(noise(0.16, 0.45, 0.02, 10))


def stopped(kind: str, sector: int) -> np.ndarray:
    """A hazard bursts. A drone also gives a falling whistle."""
    burst = fall_off(noise(0.2, 0.6, 0.001, 3))
    if kind == "drone":
        return mix(burst, slide(NOTES[sector] * 4, NOTES[sector], 0.25, 0.4))
    return mix(burst, bell(NOTES[sector] * 2, 0.25, 0.5))


def impact() -> np.ndarray:
    """The station is hit."""
    return mix(fall_off(noise(0.55, 0.8, 0.002, 18)),
               slide(120, 45, 0.5, 0.5))


def absorbed() -> np.ndarray:
    """The shield takes the hit."""
    return mix(bell(330, 0.3, 0.45), bell(349, 0.3, 0.4))


def pod_safe() -> np.ndarray:
    return join(bell(784, 0.09, 0.6), bell(988, 0.09, 0.6),
                bell(1175, 0.25, 0.6))


def pod_lost() -> np.ndarray:
    """You hit a pod."""
    return join(pulse(311, 0.12, 0.45, 0.3), pulse(233, 0.12, 0.45, 0.3),
                pulse(156, 0.3, 0.45, 0.3))


def shield_on() -> np.ndarray:
    return join(slide(200, 600, 0.2, 0.5),
                mix(soft(300, 0.5, 0.25), soft(306, 0.5, 0.25)))


def shield_off() -> np.ndarray:
    return slide(600, 200, 0.25, 0.5)


def combo(count: int) -> np.ndarray:
    return join(*(bell(900 * 2 ** (i / 6), 0.05, 0.6)
                  for i in range(min(8, count + 2))))


def wave_start() -> np.ndarray:
    return join(pulse(330, 0.08, 0.45, 0.3), silence(0.04),
                pulse(330, 0.08, 0.45, 0.3), silence(0.04),
                pulse(494, 0.2, 0.45, 0.3))


def wave_over() -> np.ndarray:
    return join(pulse(494, 0.1, 0.45, 0.3), pulse(587, 0.1, 0.45, 0.3),
                pulse(740, 0.24, 0.45, 0.3))


def won() -> np.ndarray:
    return join(*(part for tone in (523, 659, 784, 659, 784)
                  for part in (pulse(tone, 0.1, 0.45, 0.3), silence(0.02))),
                pulse(1047, 0.5, 0.45, 0.3, 0.1))


def lost() -> np.ndarray:
    return join(impact(), pulse(294, 0.18, 0.45, 0.3),
                pulse(220, 0.18, 0.45, 0.3), pulse(147, 0.5, 0.45, 0.3, 0.1))


# ---- the original game ---------------------------------------------------
THREE_LANES = (196, 330, 587)            # left, middle and right


def guidance(lane: int) -> np.ndarray:
    return soft(THREE_LANES[lane], 0.09, 0.5)


def attacker(lane: int, row: int, lined_up: bool) -> np.ndarray:
    """It comes one row nearer. In your lane it growls."""
    note = THREE_LANES[lane]
    part = pulse(note, 0.06, 0.5, 0.3)
    if lined_up:
        part = mix(part, pulse(note / 2.02, 0.06, 0.5, 0.5),
                   pulse(note * 1.06, 0.06, 0.4, 0.3))
    return part * (0.4 + 0.1 * row)


def missile_ready() -> np.ndarray:
    return join(noise(0.012, 0.6, 0.002, 3), bell(1319, 0.05, 0.6))


def no_missile() -> np.ndarray:
    return soft(90, 0.06, 0.8)


def missile_gone() -> np.ndarray:
    return slide(900, 300, 0.18, 0.4, 0.02)


def no_way() -> np.ndarray:
    return join(soft(75, 0.05, 0.8), silence(0.02), soft(75, 0.05, 0.8))


def flies_by(lane: int) -> np.ndarray:
    return slide(THREE_LANES[lane] * 1.3, THREE_LANES[lane] * 0.6, 0.2, 0.4,
                 0.04)


# These sound like the handheld. The first two were measured in a video.
def launch() -> np.ndarray:
    turn = [pulse(note, 0.01, 0.4, 0.5) for note in (4800, 689, 925)]
    return join(*(turn * 4))


def explosion() -> np.ndarray:
    turn = [pulse(note, 0.011, 0.45, 0.5) for note in (1350, 3540)]
    return join(*(turn * 15))


def all_clear() -> np.ndarray:
    return join(*(part for _ in range(6) for part in (
        slide(700, 1500, 0.2, 0.45), silence(0.05))))


def taps() -> np.ndarray:
    """The first notes of the bugle call. Its tune is from 1862."""
    notes = ((392, 0.3), (392, 0.15), (523, 0.9), (392, 0.3), (523, 0.15),
             (659, 1.1))
    return join(*(part for note, seconds in notes for part in (
        pulse(note, seconds, 0.4, 0.5), silence(0.04))))


# ---- the opening announcement --------------------------------------------
def intro_start() -> np.ndarray:
    """Something comes nearer, and is stopped."""
    parts = []
    for i, space in enumerate((0.42, 0.42, 0.3, 0.3, 0.2, 0.2, 0.13, 0.13,
                               0.13)):
        parts += [ping("meteor", 1, i > 5), silence(space)]
    return join(*parts, beam(1), stopped("meteor", 1), silence(0.35))


def intro_end() -> np.ndarray:
    parts = []
    for i, space in enumerate((0.3, 0.2, 0.13, 0.1, 0.1)):
        parts += [ping("drone", 3, i > 1), silence(space)]
    return join(silence(0.2), *parts, beam(3), stopped("drone", 3),
                silence(0.1), combo(5), silence(0.3))
