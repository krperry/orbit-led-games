"""The sounds of LED Ski Slalom, all made from arithmetic.

Each lane has one note, from low on the left to high on the right, for you,
the gates and everything in the snow. So one ear is enough. Gates are clear
bells, trees are buzzing knocks, and rough snow is a crunch.
"""
import numpy as np

from waves import (RATE, bell, fall_off, join, mix, noise, pulse, silence,
                   slide, soft)

LANE_NOTES = (196, 294, 440, 659, 988)


# ---- you -----------------------------------------------------------------
def wind(step: int) -> np.ndarray:
    """A rush of air that repeats without a seam. A step is 5 miles an hour.

    It is built from many quiet tones, each of which fits the loop exactly.
    """
    count = RATE // 2
    pitch = np.fft.rfftfreq(count, 1 / RATE)
    middle = 260 * 1.19 ** step
    strength = np.exp(-(np.log2(np.maximum(pitch, 1) / middle) / 0.3) ** 2)
    turns = np.random.default_rng(1980).uniform(0, 2 * np.pi, len(pitch))
    wave = np.fft.irfft(strength * np.exp(1j * turns), count)
    return 0.6 * wave / np.abs(wave).max()


def lane(number: int) -> np.ndarray:
    """You turn into this lane: skis carve, then the note of the lane."""
    return mix(join(noise(0.08, 0.35, 0.02, 2), silence(0.05)),
               soft(LANE_NOTES[number], 0.13, 0.6))


def edge() -> np.ndarray:
    """There is no lane on that side."""
    return join(soft(75, 0.05, 0.8), silence(0.02), soft(75, 0.05, 0.8))


# ---- on the slope --------------------------------------------------------
def gate(number: int, way: int | None = None) -> np.ndarray:
    """The next gate: a bell with the note of its lane.

    Then a slide says which way to turn, up for right and down for left. When
    you are in its lane there are two bells instead. With way None there is
    only the bell.
    """
    note = LANE_NOTES[number]
    first = bell(note, 0.07, 0.9)
    if way is None:
        return first
    if way == 0:
        return join(first, bell(note, 0.07, 0.9))
    return join(first, slide(*((700, 1150) if way > 0 else (700, 425)),
                             0.055, 0.5))


def tree(number: int, yours: bool) -> np.ndarray:
    """A buzzing knock, three times. In your own lane it growls."""
    note = LANE_NOTES[number]
    part = mix(fall_off(noise(0.028, 0.5, 0.001, 6)),
               pulse(note, 0.028, 0.5, 0.25))
    if yours:
        part = mix(part, pulse(92, 0.028, 0.6, 0.5))
    return join(part, silence(0.014), part, silence(0.014), part)


def rough(number: int, yours: bool) -> np.ndarray:
    """A crunch of rough snow, with the note of its lane in it."""
    note = LANE_NOTES[number]
    grain = 1 + np.sign(np.sin(2 * np.pi * 45 * np.arange(
        int(RATE * 0.11)) / RATE))
    wave = (noise(0.11, 0.35, 0.01, 3) + soft(note, 0.11, 0.35)) * grain / 1.6
    return mix(wave, pulse(92, 0.11, 0.35, 0.5)) if yours else wave


def warning() -> np.ndarray:
    """You will hit a tree in less than a second."""
    part = pulse(1500, 0.035, 0.6, 0.2)
    return join(part, silence(0.025), part)


def fall() -> np.ndarray:
    return mix(fall_off(noise(0.7, 0.8, 0.002, 10)),
               join(*(slide(420 - 90 * n, 200 - 40 * n, 0.14, 0.6)
                      for n in range(4))))


def up_again() -> np.ndarray:
    """You stand, and push off."""
    return join(soft(220, 0.08, 0.6), soft(330, 0.08, 0.6),
                noise(0.2, 0.4, 0.05, 3))


def in_rough() -> np.ndarray:
    """You are in rough snow."""
    return join(*(mix(soft(65, 0.035, 0.8), noise(0.035, 0.4, 0.005, 12))
                  for _ in range(6)))


def smooth() -> np.ndarray:
    return slide(180, 360, 0.12, 0.6, 0.02)


# ---- the run -------------------------------------------------------------
def passed() -> np.ndarray:
    return join(bell(1047, 0.06, 0.8), bell(1568, 0.16, 0.8))


def missed(way: int) -> np.ndarray:
    """Two low buzzes, then a slide to the side where the gate was."""
    buzz = pulse(110, 0.09, 0.6, 0.4)
    return join(buzz, silence(0.03), buzz, silence(0.03),
                slide(*((400, 700) if way > 0 else (400, 230)), 0.14, 0.6))


def start() -> np.ndarray:
    return join(*(part for _ in range(3)
                  for part in (pulse(440, 0.08, 0.5, 0.3), silence(0.06))),
                pulse(880, 0.28, 0.5, 0.3))


def finish() -> np.ndarray:
    return join(*(part for tone in (659, 784, 988, 1319)
                  for part in (bell(tone, 0.1, 0.8), silence(0.01))),
                bell(1568, 0.5, 0.9))


def time_left() -> np.ndarray:
    return bell(2093, 0.07, 0.6)


def over() -> np.ndarray:
    return join(pulse(392, 0.15, 0.5, 0.3), silence(0.04),
                pulse(330, 0.15, 0.5, 0.3), silence(0.04),
                pulse(262, 0.5, 0.5, 0.3, 0.1))


# ---- the original game ---------------------------------------------------
THREE_LANES = (196, 330, 587)            # left, middle and right
UP_THE_TRACK = -1                        # your notes go down with you


def your_lane(number: int) -> np.ndarray:
    return soft(THREE_LANES[number], 0.11, 0.6)


def your_row(row: int) -> np.ndarray:
    """How far you have come."""
    way = UP_THE_TRACK * row
    return soft(660 * 2 ** (way / 6), 0.05, 0.3)


def comes(number: int, away: int, yours: bool) -> np.ndarray:
    """Something comes toward you in this lane, this many rows ahead."""
    note = THREE_LANES[number]
    part = pulse(note, 0.055, 0.5, 0.3)
    if yours:
        part = mix(part, pulse(note / 2.02, 0.055, 0.5, 0.5),
                   pulse(note * 1.06, 0.055, 0.4, 0.3))
    return part * (1.0 - 0.12 * min(6, away))


def watch_out() -> np.ndarray:
    part = pulse(1400, 0.03, 0.6, 0.2)
    return join(part, silence(0.025), part)


def gear_step(gear: int) -> np.ndarray:
    return join(noise(0.015, 0.5, 0.002, 4), soft(150 * gear, 0.07, 0.6))


def no_way() -> np.ndarray:
    return join(soft(75, 0.05, 0.8), silence(0.02), soft(75, 0.05, 0.8))


def lap_done() -> np.ndarray:
    return join(*(bell(tone, 0.08, 0.8) for tone in (784, 988, 1319)))


# The rest sound like the handheld. RESEARCH.md says which were measured.
def beep_once() -> np.ndarray:
    return pulse(968, 0.18, 0.45, 0.5)


def running(gear: int) -> np.ndarray:
    """The shush of the skis. It repeats without a seam."""
    count = int(RATE * 0.36 / gear ** 0.5)
    swell = 0.35 + 0.65 * np.sin(np.pi * np.arange(count) / count) ** 2
    return noise(count / RATE + 0.001, 0.22, 0.0, 3)[:count] * swell


def victory_siren() -> np.ndarray:
    """The runs are done in time: a warbling siren."""
    up, down = slide(900, 1500, 0.11, 0.45), slide(1500, 900, 0.11, 0.45)
    return join(*((up, down) * 6))


def defeat() -> np.ndarray:
    """A flat, steady horn."""
    return pulse(180, 1.2, 0.45, 0.5)


# ---- the opening announcement --------------------------------------------
def rush(steps) -> np.ndarray:
    """Wind that changes its pitch, with soft joints."""
    fade = int(RATE * 0.06)
    out = np.zeros(int(RATE * 0.2) * len(steps) + fade)
    for number, step in enumerate(steps):
        part = wind(step)[:int(RATE * 0.2) + fade].copy()
        part[:fade] *= np.linspace(0, 1, fade)
        part[-fade:] *= np.linspace(1, 0, fade)
        begin = int(RATE * 0.2) * number
        out[begin:begin + len(part)] += part
    return out


def intro_start() -> np.ndarray:
    """The start signal, and three gates go by."""
    wave = join(start(), rush([*range(1, 13), 12, 12, 11, 11, 10]) * 0.7)
    for at, number in ((1.6, 1), (2.4, 3), (3.2, 0)):
        begin, part = int(RATE * at), join(lane(number), passed())
        wave[begin:begin + len(part)] += part * 0.8
    return wave * 0.7


def intro_end() -> np.ndarray:
    return join(silence(0.15), start(), rush(range(2, 13)) * 0.7, finish(),
                silence(0.2))
