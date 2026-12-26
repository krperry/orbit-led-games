"""The sounds of LED Gravity, all made from arithmetic.

Each track has its own note. A falling thing beats in the note of its track.
The beat gets quicker and a little lower toward the bottom. The kind of thing
is in the tone colour.
"""
import numpy as np

from waves import (bell, fall_off, join, mix, noise, pulse, silence, slide,
                   soft)

NOTES = (247, 392, 622, 988)             # tracks 0 to 3, left to right
BEATS = {3: 2, 2: 2, 1: 3}               # in a row; one in all others


def tone(kind: str, note: float, seconds: float) -> np.ndarray:
    if kind == "round":
        return soft(note, seconds, 0.75)
    if kind == "square":
        return pulse(note, seconds, 0.4, 0.2)
    if kind == "orb":
        return bell(note, seconds, 0.75)
    return mix(soft(note, seconds, 0.45),        # a pod hums
               soft(note * 1.03, seconds, 0.35))


def lane(track: int, kind: str, row: int, ticks: int) -> np.ndarray:
    """A thing comes to a row. ticks is how long it stays there."""
    note = NOTES[track] * 2 ** (-(7 - row) * 0.45 / 12)
    beats = BEATS.get(row, 1)
    space = ticks / 100 / beats
    length = min(0.09, space * 0.6)
    if row == 0:                         # the beat itself
        return mix(tone(kind, note, min(0.16, ticks / 100 * 0.8)),
                   fall_off(noise(0.02, 0.4, 0.001, 2)))
    return join(*(part for _ in range(beats) for part in (
        tone(kind, note, length), silence(space - length))))[
            :-max(1, int((space - length) * 44100 * 0.9))]


def select(track: int) -> np.ndarray:
    """You go to a gate, or move the pod."""
    return join(soft(NOTES[track], 0.03, 0.4), soft(NOTES[track], 0.03, 0.2))


def edge() -> np.ndarray:
    return soft(75, 0.1, 0.8)


def hit(track: int, timing: int) -> np.ndarray:
    """Caught. Exact is a bright chord. Early ends high, and late low."""
    note = NOTES[track]
    if not timing:
        return mix(bell(note * 2, 0.22, 0.4), bell(note * 3, 0.22, 0.4))
    return join(bell(note * 2, 0.07, 0.6),
                bell(note * (3 if timing < 0 else 1.5), 0.09, 0.5))


def rise(start: int, end: int, ticks: int) -> np.ndarray:
    """An orb goes up, from the note of one track to that of another."""
    length = min(0.45, ticks / 100 * 0.75)
    return mix(slide(NOTES[start], NOTES[end] * 1.02, length, 0.4),
               fall_off(noise(length, 0.08, 0.01, 4)))


def early() -> np.ndarray:
    """You pressed before the window. The gate sticks for a moment."""
    return join(pulse(150, 0.04, 0.5, 0.3), silence(0.02),
                pulse(150, 0.04, 0.5, 0.3))


def late() -> np.ndarray:
    return slide(300, 110, 0.18, 0.5)


def empty() -> np.ndarray:
    return fall_off(noise(0.05, 0.6, 0.001, 12))


def missed(track: int) -> np.ndarray:
    """It is lost: a crash, in the note of the track."""
    return mix(slide(NOTES[track], NOTES[track] / 3, 0.3, 0.4),
               fall_off(noise(0.3, 0.6, 0.002, 6)))


def wrong_bin() -> np.ndarray:
    return join(pulse(185, 0.1, 0.5, 0.3), silence(0.02),
                pulse(139, 0.2, 0.5, 0.3))


def ring(start: int, end: int) -> np.ndarray:
    """The ring goes to the next track: up is right, down is left."""
    return join(slide(NOTES[start] * 2, NOTES[end] * 2, 0.06, 0.25),
                bell(NOTES[end] * 2, 0.12, 0.5))


def aligned() -> np.ndarray:
    """The pod is above the ring."""
    return join(soft(1700, 0.025, 0.5), silence(0.02), soft(2100, 0.04, 0.5))


def bump() -> np.ndarray:
    """The pod hits the edge of the ring."""
    return mix(fall_off(noise(0.12, 0.6, 0.001, 8)), pulse(110, 0.1, 0.4))


def docked(track: int, timing: int) -> np.ndarray:
    clamp = fall_off(noise(0.05, 0.6, 0.001, 5))
    return join(clamp, hit(track, timing))


def combo(count: int) -> np.ndarray:
    return join(*(bell(800 * 2 ** (i / 6), 0.05, 0.6)
                  for i in range(min(8, count + 2))))


def faster() -> np.ndarray:
    return join(*(soft(500 + 120 * i, 0.04, 0.45) for i in range(5)))


def start() -> np.ndarray:
    return join(pulse(262, 0.09, 0.45, 0.3), pulse(392, 0.09, 0.45, 0.3),
                pulse(523, 0.16, 0.45, 0.3))


def over() -> np.ndarray:
    return join(pulse(523, 0.16, 0.45, 0.3), pulse(392, 0.16, 0.45, 0.3),
                pulse(311, 0.16, 0.45, 0.3),
                pulse(196, 0.5, 0.45, 0.3, 0.1))


# ---- the original games --------------------------------------------------
BALL_NOTES = (392, 523, 698)             # left, middle and right


def ball_note(column: int, top: bool) -> np.ndarray:
    """A ball is tossed, or it is at the top, where the note is higher."""
    return pulse(BALL_NOTES[column] * (1.5 if top else 1), 0.12, 0.4, 0.5)


def ball_row(column: int, now: bool) -> np.ndarray:
    """A ball falls through a row. Now it can be tossed."""
    note = BALL_NOTES[column]
    if now:
        return mix(bell(note * 4, 0.045, 0.9), pulse(note, 0.035, 0.4, 0.3))
    return soft(note, 0.03, 0.4)


def useless(column: int) -> np.ndarray:
    return soft(90, 0.06, 0.8)


def bounce(column: int) -> np.ndarray:
    part = soft(BALL_NOTES[column] / 4, 0.07, 0.8)
    return join(part, silence(0.3), part * 0.6)


def lies(column: int) -> np.ndarray:
    return soft(BALL_NOTES[column] / 2, 0.09, 0.4)


def coin_waits(column: int) -> np.ndarray:
    return bell(BALL_NOTES[column] * 2, 0.09, 0.6)


def coin_falls(column: int) -> np.ndarray:
    note = BALL_NOTES[column]
    return join(pulse(note * 2, 0.03, 0.6, 0.3),
                slide(note * 2, note / 2, 0.5, 0.5, 0.02))


def more_columns(count: int) -> np.ndarray:
    return join(*(bell(tone, 0.07, 0.6)
                  for tone in (784, 1047, 1319)[:count]))


def fewer_columns(count: int) -> np.ndarray:
    return join(*(soft(tone, 0.09, 0.5)
                  for tone in (330, 247, 196)[:4 - count]))


def target_row(row: int) -> np.ndarray:
    """The target is lower in each row, and so is its note."""
    return pulse(330 * 2 ** (-row / 8), 0.035, 0.45, 0.5)


def craft_row(row: int) -> np.ndarray:
    return bell(1320 * 2 ** (-row / 8), 0.045, 0.7)


def craft_speed(speed: int) -> np.ndarray:
    return soft(200 + 70 * speed, 0.06, 0.5)


def in_line() -> np.ndarray:
    return join(bell(1568, 0.04, 0.9), bell(2093, 0.08, 0.9))


def dock_done() -> np.ndarray:
    return join(*(bell(tone, 0.09, 0.7) for tone in (523, 784, 1047)))


# These stand for the sounds of 1980. The manual tells what they were.
def one_beep() -> np.ndarray:
    return pulse(1000, 0.09, 0.4, 0.5)


def level_click() -> np.ndarray:
    return pulse(1800, 0.012, 0.5, 0.5)


def clock_tick() -> np.ndarray:
    return pulse(1500, 0.006, 0.35, 0.5)


def buzzer() -> np.ndarray:
    return pulse(110, 0.8, 0.45, 0.5)


# ---- the opening announcement --------------------------------------------
def falls(track: int, kind: str, ticks: int) -> np.ndarray:
    """A whole fall, and the catch on the beat."""
    parts = []
    for row in range(5, 0, -1):
        wave = lane(track, kind, row, ticks)
        parts.append(np.resize(np.append(wave, silence(ticks / 100)),
                               int(44100 * ticks / 100)))
    return join(*parts, hit(track, 0))


def intro_start() -> np.ndarray:
    return join(falls(1, "round", 20), silence(0.1),
                falls(3, "square", 17), silence(0.1),
                falls(0, "orb", 14), rise(0, 2, 60), silence(0.3))


def intro_end() -> np.ndarray:
    return join(silence(0.2), falls(2, "orb", 13), rise(2, 1, 50),
                falls(1, "orb", 11), combo(5), silence(0.3))
