"""The sounds of LED Football Advanced, all made from arithmetic.

The handheld's sounds were measured in a video of one and made again. High
and fast always means that a defender is near.
"""
import numpy as np

from waves import (bell, fall_off, join, mix, noise, pulse, silence, slide,
                   soft)

LANES = (330, 494, 740)                  # the three lanes, bottom to top
ROWS = (262, 311, 370, 440, 523, 622, 740)   # the seven rows
CHARGE = ((772, 0.07), (1029, 0.1), (1285, 0.1), (1543, 0.23), (1285, 0.1),
          (1543, 0.27))


# ---- the game's own sounds -------------------------------------------------
def charge() -> np.ndarray:
    return join(*(part for note, seconds in CHARGE for part in (
        pulse(note, seconds, 0.35), silence(0.015))))


def buzzer(seconds: float = 0.87) -> np.ndarray:
    return pulse(435, seconds, 0.35, 0.4)


def ball_in_play() -> np.ndarray:
    return pulse(1840, 0.3, 0.3)


def whistle(times: int = 1) -> np.ndarray:
    turn = [pulse(note, 0.0155, 0.3) for note in (2476, 2210, 2790)]
    blow = join(*(turn * 8))
    return join(*(part for _ in range(times) for part in (
        blow, silence(0.05))))


def two_tones() -> np.ndarray:
    """A safety."""
    return join(pulse(1029, 0.22, 0.35), silence(0.05),
                pulse(772, 0.35, 0.35))


def fanfare() -> np.ndarray:
    """A touchdown or a field goal."""
    return join(charge(), silence(0.05), *(part for note in (
        1285, 1543, 2058) for part in (pulse(note, 0.12, 0.35),
                                       silence(0.02))))


def first_down() -> np.ndarray:
    return pulse(1285, 0.12, 0.35)


def tick() -> np.ndarray:
    return pulse(1840, 0.006, 0.18)


def boot() -> np.ndarray:
    """A foot meets the ball."""
    return mix(fall_off(noise(0.06, 0.6, 0.001, 6)), slide(180, 700, 0.14,
                                                          0.5))


def throw() -> np.ndarray:
    return mix(noise(0.09, 0.3, 0.03, 3), slide(500, 1100, 0.12, 0.35))


def catch() -> np.ndarray:
    return join(mix(fall_off(noise(0.05, 0.6, 0.001, 4)),
                    pulse(660, 0.05, 0.35)), pulse(990, 0.09, 0.35))


def snap() -> np.ndarray:
    """The ball goes back to you."""
    return join(pulse(220, 0.04, 0.45, 0.3), silence(0.02),
                fall_off(noise(0.05, 0.5, 0.001, 5)))


# ---- for blind players: the original ---------------------------------------
def step(lane: int = 1) -> np.ndarray:
    """One yard. The note is the lane, high at the top."""
    return soft(LANES[lane] / 2, 0.05, 0.6)


def edge() -> np.ndarray:
    return soft(65, 0.12, 0.8)


def defender(distance: int = 1) -> np.ndarray:
    """In your lane, in front of you: high when he is near."""
    return pulse(1400 * 2 ** (-(distance - 1) / 3), 0.06, 0.45)


def beside(distance: int = 1, above: bool = True) -> np.ndarray:
    """In the lane above you, or below: two short ones, up or down."""
    note = 1400 * 2 ** (-max(0, distance - 1) / 3)
    notes = (note, note * 1.3) if above else (note, note / 1.3)
    return join(*(pulse(each, 0.03, 0.3, 0.2) for each in notes))


def clear() -> np.ndarray:
    """Nobody in front of you in this lane."""
    return soft(180, 0.014, 0.3)


def receiver(where: int = 0) -> np.ndarray:
    """A bell: he is in your lane, or it bends up or down to his."""
    if where == 0:
        return bell(1047, 0.12, 0.6)
    return slide(1047, 1047 * 1.5 ** where, 0.12, 0.4)


def open_pass() -> np.ndarray:
    """Two quick bells: a pass will be caught. Throw!"""
    return join(bell(1568, 0.06, 0.8), bell(2093, 0.1, 0.8))


def flying(place: int = 0) -> np.ndarray:
    return soft(700 + place * 60, 0.035, 0.4)


def ready() -> np.ndarray:
    """You have the kicked ball. Run!"""
    return soft(880, 0.03, 0.35)


# ---- for blind players: the new games ----------------------------------------
def stride(row: int = 3) -> np.ndarray:
    """A step with the ball. The note is the row, high at the top."""
    return mix(fall_off(noise(0.03, 0.3, 0.001, 9)),
               soft(ROWS[row] / 2, 0.06, 0.6))


def target(which: int = 0, row: int = 3, free: bool = False) -> np.ndarray:
    """A receiver at his row. A second, high note: he is open."""
    note = ROWS[row] * 2
    wave = bell(note, 0.09, 0.6) if which == 0 else join(
        soft(note, 0.03, 0.4), silence(0.015), soft(note, 0.03, 0.4))
    return join(wave, bell(3136, 0.05, 0.55)) if free else wave


def chaser(near: int = 1, bend: int = 0) -> np.ndarray:
    """A defender near you: in front in your row, or above or below it."""
    note = 1200 * 2 ** (-(near - 1) / 2.5)
    if bend == 0:
        return pulse(note, 0.06, 0.45)
    return join(*(pulse(note * f, 0.03, 0.4, 0.2)
                  for f in ((1, 1.35) if bend > 0 else (1, 0.74))))


def runner(bend: int = 0, near: bool = False) -> np.ndarray:
    """The one with the ball, when you defend. It bends to his row."""
    wave = soft(500, 0.07, 0.6) if bend == 0 else slide(
        500, 500 * 1.6 ** bend, 0.08, 0.6)
    return join(wave, wave) if near else wave


def own_step(row: int = 3) -> np.ndarray:
    """Your step as a defender."""
    return soft(ROWS[row] / 2, 0.035, 0.4)


def meter(light: int = 1, good: bool = False) -> np.ndarray:
    note = 300 * 2 ** (light / 6)
    wave = soft(note, 0.08, 0.5)
    return mix(wave, bell(note * 3, 0.09, 0.8)) if good else wave


def lost() -> np.ndarray:
    return join(pulse(330, 0.12, 0.4, 0.3), pulse(220, 0.2, 0.4, 0.3))


def win() -> np.ndarray:
    return join(*(part for note in (523, 659, 784, 659, 784, 1047)
                  for part in (pulse(note, 0.1, 0.4), silence(0.02))))


def lose() -> np.ndarray:
    return join(*(part for note in (392, 330, 262, 196)
                  for part in (pulse(note, 0.16, 0.4), silence(0.02))))


# ---- the opening announcement ------------------------------------------------
def intro_start() -> np.ndarray:
    return join(whistle(1), silence(0.15), charge(), silence(0.35))


def intro_end() -> np.ndarray:
    return join(snap(), silence(0.25), throw(), *(
        part for i in range(6) for part in (flying(i), silence(0.05))),
        catch(), silence(0.05), fanfare(), silence(0.2))
