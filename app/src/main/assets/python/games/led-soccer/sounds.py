"""The sounds of LED Soccer, all made from arithmetic.

A higher note always means higher up in the picture: each of the seven rows
has a note. Left and right are the two ends of the pitch. You are a round
thump, the ball a flutter, the goalkeeper a slow wobble, and the defenders
are three different buzzes.
"""
import numpy as np

from waves import (RATE, bell, fall_off, join, mix, noise, pulse, silence,
                   slide, soft)

ROW_NOTES = (220, 262, 330, 392, 494, 587, 740)


def wobble(note: float, seconds: float, volume: float,
           speed: float = 24) -> np.ndarray:
    t = np.arange(int(RATE * seconds)) / RATE
    return soft(note, seconds, volume, 0.01) * (
        0.6 + 0.4 * np.sin(2 * np.pi * speed * t))


# ---- the attacker --------------------------------------------------------
def step(row: int) -> np.ndarray:
    """A step with the ball at your feet."""
    return mix(fall_off(noise(0.025, 0.35, 0.002, 14)),
               soft(ROW_NOTES[row], 0.07, 0.55))


def dribble(row: int) -> np.ndarray:
    """The same, quieter, while you stand still."""
    return step(row) * 0.45


def run(row: int) -> np.ndarray:
    """A step without the ball: only the grass and a short note."""
    return mix(noise(0.05, 0.3, 0.01, 4), soft(ROW_NOTES[row], 0.03, 0.4))


def edge() -> np.ndarray:
    return soft(90, 0.1, 0.8)


def bump() -> np.ndarray:
    return mix(noise(0.08, 0.5, 0.01, 8), soft(110, 0.1, 0.5))


def stretch() -> np.ndarray:
    """You reached for a ball that is too far away."""
    return noise(0.12, 0.3, 0.05, 8)


# ---- the others ----------------------------------------------------------
def defender(number: int, above: int) -> np.ndarray:
    """above is how many rows higher than you it is, -6 to 6."""
    if number == 0:                              # a low growl
        note = 131 * 2 ** (above / 6)
        return mix(pulse(note, 0.09, 0.5, 0.5),
                   pulse(note * 1.02, 0.09, 0.3, 0.5))
    if number == 1:                              # two quick thin buzzes
        note = 330 * 2 ** (above / 6)
        part = pulse(note, 0.035, 0.45, 0.15)
        return join(part, silence(0.02), part)
    note = 1100 * 2 ** (above / 6)               # three high clicks
    part = pulse(note, 0.014, 0.5, 0.3)
    return join(part, silence(0.022), part, silence(0.022), part)


def reach() -> np.ndarray:
    """A defender next to you is about to take the ball. Move!"""
    part = slide(500, 1100, 0.06, 0.6)
    return join(part, silence(0.03), part, silence(0.03), part)


def slip() -> np.ndarray:
    return slide(700, 300, 0.12, 0.35)


def keeper(row: int) -> np.ndarray:
    """Where the goalkeeper stands: a wobble with the note of the row."""
    return wobble(ROW_NOTES[row], 0.16, 0.6)


def claims() -> np.ndarray:
    """The goalkeeper comes for the ball. Shoot, or get away!"""
    part = slide(800, 1600, 0.05, 0.6)
    return join(part, silence(0.02), part, silence(0.02), part,
                silence(0.02), part)


# ---- the ball ------------------------------------------------------------
def meter(level: int, right: bool) -> np.ndarray:
    """The meter climbs. The hardest safe shot rings with a bell."""
    note = 300 * 2 ** (level / 6)
    wave = soft(note, 0.07, 0.5)
    return mix(wave, bell(note * 3, 0.085, 0.8)) if right else wave


def aim(row: int) -> np.ndarray:
    """The part of the goal you aim at: two clear bells."""
    note = ROW_NOTES[row]
    return join(bell(note * 2, 0.07, 0.7), bell(note * 2, 0.12, 0.7))


def push() -> np.ndarray:
    return mix(noise(0.03, 0.5, 0.003, 8), soft(150, 0.06, 0.6))


def kick(row: int) -> np.ndarray:
    """A shot: a hard thump, then the note of the row it flies to."""
    return join(mix(fall_off(noise(0.05, 0.8, 0.001, 6)),
                    slide(240, 90, 0.05, 0.8)),
                bell(ROW_NOTES[row] * 2, 0.16, 0.9))


def ball(row: int) -> np.ndarray:
    """The shot flies past this row."""
    return soft(ROW_NOTES[row] * 2, 0.05, 0.45, 0.01)


def roll(row: int) -> np.ndarray:
    """The ball rolls over the grass."""
    return wobble(ROW_NOTES[row] * 2, 0.07, 0.6, 60)


def loose(row: int) -> np.ndarray:
    """The ball lies free: a flutter that repeats."""
    return join(roll(row), silence(0.02), roll(row) * 0.5)


def recover() -> np.ndarray:
    return join(soft(392, 0.06, 0.5), soft(587, 0.1, 0.5))


def block() -> np.ndarray:
    """The shot hits a defender."""
    return mix(fall_off(noise(0.12, 0.7, 0.002, 14)), soft(130, 0.12, 0.7))


def draws_back() -> np.ndarray:
    """The computer is about to shoot."""
    return slide(200, 420, 0.22, 0.6, 0.03)


def posts() -> np.ndarray:
    """The goal, when you ask for it: the lowest row, then the highest."""
    return join(bell(ROW_NOTES[2] * 2, 0.16, 0.7), silence(0.03),
                bell(ROW_NOTES[4] * 2, 0.3, 0.7))


# ---- the match -----------------------------------------------------------
def crowd(seconds: float, volume: float) -> np.ndarray:
    """Many people at once: a soft roar that swells."""
    count = int(RATE * seconds)
    return noise(seconds, volume, 0.05, 10) * np.sin(
        np.linspace(0.15, np.pi, count))


def goal() -> np.ndarray:
    """The net, a roar, and four notes."""
    return mix(crowd(1.1, 0.7), join(
        fall_off(noise(0.15, 0.4, 0.02, 2)),
        *(pulse(tone, 0.1, 0.4, 0.3) for tone in (523, 659, 784)),
        pulse(1047, 0.35, 0.4, 0.3, 0.05)))


def against() -> np.ndarray:
    """The other side scores."""
    return mix(crowd(0.9, 0.5), join(
        *(pulse(tone, 0.13, 0.4, 0.4) for tone in (392, 330)),
        pulse(262, 0.4, 0.4, 0.4, 0.05)))


def save() -> np.ndarray:
    """The ball lands in the goalkeeper's hands."""
    return join(mix(fall_off(noise(0.06, 0.8, 0.001, 10)),
                    soft(170, 0.08, 0.8)), silence(0.04),
                wobble(660, 0.25, 0.6, 18))


def over() -> np.ndarray:
    """Too hard: the ball flies over the goal."""
    return slide(900, 2600, 0.4, 0.45, 0.05)


def lost() -> np.ndarray:
    """The other side has the ball."""
    return join(pulse(330, 0.12, 0.5, 0.3), pulse(220, 0.2, 0.5, 0.3))


def out() -> np.ndarray:
    """The ball leaves the pitch."""
    return join(whistle(0.1), silence(0.05), lost())


def hurry() -> np.ndarray:
    return pulse(2100, 0.025, 0.5, 0.1)


def whistle(seconds: float = 0.25) -> np.ndarray:
    t = np.arange(int(RATE * seconds)) / RATE
    return soft(2500, seconds, 0.3, 0.02) * (0.7 + 0.3 * np.sign(
        np.sin(2 * np.pi * 36 * t)))


def half_time() -> np.ndarray:
    return join(whistle(0.2), silence(0.08), whistle(0.5))


def full_time() -> np.ndarray:
    return join(whistle(0.2), silence(0.08), whistle(0.2), silence(0.08),
                whistle(0.8))


# ---- the original game ---------------------------------------------------
def spot_step(row: int) -> np.ndarray:
    """A step to a place where a kick can go in."""
    return mix(step(row), join(silence(0.03), soft(1760, 0.06, 0.4)))


def open_way() -> np.ndarray:
    """Nobody is between you and the goal. Kick!"""
    return join(bell(1568, 0.05, 0.8), bell(2093, 0.09, 0.8))


def wide() -> np.ndarray:
    return slide(900, 500, 0.16, 0.45, 0.02)


# The rest are the sounds of 1978. Their notes were measured in a video.
def referee(count: int) -> np.ndarray:
    """One whistle: the ball is lost. Two: the half. Three: the game."""
    seconds = 0.85 if count == 1 else 0.6
    turn = [pulse(note, 0.012, 0.35, 0.5) for note in (2993, 4005)]
    blow = join(*(turn * round(seconds / 0.024)))
    return join(*([blow, silence(0.12)] * count))


def victory() -> np.ndarray:
    """A goal: two notes in quick turns."""
    turn = [pulse(note, 0.085, 0.4, 0.5) for note in (2648, 1990)]
    return join(*(turn * 10))


def short_beep() -> np.ndarray:
    """A blocker stops the ball."""
    return pulse(2842, 0.1, 0.45, 0.5)


def clock_tick() -> np.ndarray:
    """The pace of the defense."""
    return pulse(2700, 0.006, 0.3, 0.5)


# ---- the opening announcement --------------------------------------------
def intro_start() -> np.ndarray:
    """A crowd, the whistle, and a run up the pitch."""
    steps = [part for n in range(8) for part in (
        step(min(6, n)) * 0.8, silence(0.16))]
    return mix(crowd(3.4, 0.35), join(whistle(0.5), silence(0.4), *steps))


def intro_end() -> np.ndarray:
    return join(silence(0.2), kick(4), silence(0.05), ball(3), silence(0.04),
                ball(4), silence(0.05), goal(), silence(0.1),
                full_time() * 0.7, silence(0.2))
