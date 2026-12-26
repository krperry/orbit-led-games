"""The sounds of LED Hockey, all made from arithmetic.

A higher note always means higher up in the picture: each of the seven rows
has a note. Left and right are the two ends of the rink. You are a scrape of
skates, the puck a glassy hiss, the goalie a double knock on the pads, and
the defenders are three different buzzes.
"""
import numpy as np

from waves import (RATE, bell, fall_off, join, mix, noise, pulse, silence,
                   slide, soft)

ROW_NOTES = (220, 262, 330, 392, 494, 587, 740)


# ---- the skater ----------------------------------------------------------
def step(row: int) -> np.ndarray:
    """A stride with the puck: skates scrape, and the note of the row."""
    return mix(noise(0.07, 0.3, 0.02, 2), soft(ROW_NOTES[row], 0.08, 0.55))


def glide(row: int) -> np.ndarray:
    """The same, quieter, while you stand still."""
    return step(row) * 0.45


def skate(row: int) -> np.ndarray:
    """A stride without the puck: more scrape and a short note."""
    return mix(noise(0.08, 0.4, 0.02, 1), soft(ROW_NOTES[row], 0.03, 0.4))


def edge() -> np.ndarray:
    """You skate into the boards."""
    return mix(fall_off(noise(0.08, 0.5, 0.002, 20)), soft(85, 0.1, 0.8))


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


def check() -> np.ndarray:
    """A defender hits you, and the puck comes loose."""
    return mix(fall_off(noise(0.22, 0.9, 0.002, 18)), soft(70, 0.2, 0.9))


def goalie(row: int) -> np.ndarray:
    """Where the goalie stands: two knocks with the note of the row."""
    note = ROW_NOTES[row]
    knock = mix(bell(note, 0.075, 0.95), fall_off(noise(0.02, 0.5, 0.001,
                                                        12)))
    return join(knock, silence(0.015), knock)


def comes_out() -> np.ndarray:
    """The goalie comes for the puck. Shoot, or get away!"""
    part = slide(800, 1600, 0.05, 0.6)
    return join(part, silence(0.02), part, silence(0.02), part,
                silence(0.02), part)


def poke() -> np.ndarray:
    """The goalie's stick knocks the puck away."""
    return join(bell(900, 0.05, 0.9), bell(620, 0.12, 0.9))


# ---- the puck ------------------------------------------------------------
def meter(level: int, right: bool) -> np.ndarray:
    """The meter climbs. The hardest safe shot rings with a bell."""
    note = 300 * 2 ** (level / 6)
    wave = soft(note, 0.065, 0.5)
    return mix(wave, bell(note * 3, 0.078, 0.8)) if right else wave


def aim(row: int) -> np.ndarray:
    """The part of the net you aim at: two clear bells."""
    note = ROW_NOTES[row]
    return join(bell(note * 2, 0.07, 0.7), bell(note * 2, 0.12, 0.7))


def bank(way: int) -> np.ndarray:
    """How the shot will go: up to a board, down to one, or straight."""
    if way == 0:
        return soft(600, 0.16, 0.5)
    ends = (400, 1000) if way > 0 else (400, 160)
    return join(slide(*ends, 0.11, 0.6), boards() * 0.7)


def push() -> np.ndarray:
    return mix(noise(0.03, 0.5, 0.003, 4), soft(210, 0.05, 0.6))


def shot(row: int | None) -> np.ndarray:
    """The crack of the stick, then the note of the row it goes to.

    A shot off the board has no note yet.
    """
    crack = mix(fall_off(noise(0.05, 0.9, 0.001, 3)), bell(1300, 0.05, 0.6))
    return crack if row is None else join(crack, bell(
        ROW_NOTES[row] * 2, 0.16, 0.9))


def banked(row: int) -> np.ndarray:
    """It is off the board. Now you hear where it goes."""
    return join(boards(), bell(ROW_NOTES[row] * 2, 0.16, 0.9))


def puck(row: int) -> np.ndarray:
    """The shot flies past this row."""
    return soft(ROW_NOTES[row] * 2, 0.04, 0.45, 0.008)


def glassy(row: int) -> np.ndarray:
    """The puck slides over the ice."""
    return mix(noise(0.08, 0.2, 0.02, 1),
               soft(ROW_NOTES[row] * 4, 0.08, 0.4, 0.02))


def loose(row: int) -> np.ndarray:
    """The puck lies free: the hiss repeats."""
    return join(glassy(row), silence(0.02), glassy(row) * 0.5)


def boards() -> np.ndarray:
    """The puck hits the boards."""
    return mix(fall_off(noise(0.07, 0.8, 0.001, 16)), soft(150, 0.07, 0.8))


def glass() -> np.ndarray:
    """Too hard: over the net and against the glass."""
    return join(slide(900, 2200, 0.12, 0.4), mix(
        bell(2600, 0.3, 0.6), fall_off(noise(0.1, 0.6, 0.001, 2))))


def post() -> np.ndarray:
    """The clang of the goal post."""
    return mix(bell(1480, 0.5, 0.8), bell(2217, 0.4, 0.4))


def pads() -> np.ndarray:
    """The goalie stops it, but the puck jumps back."""
    return join(mix(fall_off(noise(0.07, 0.8, 0.001, 14)),
                    soft(190, 0.07, 0.8)), slide(300, 700, 0.08, 0.5))


def recover() -> np.ndarray:
    return join(soft(392, 0.06, 0.5), soft(587, 0.1, 0.5))


def block() -> np.ndarray:
    """The shot hits a defender."""
    return mix(fall_off(noise(0.12, 0.7, 0.002, 14)), soft(130, 0.12, 0.7))


def winds_up() -> np.ndarray:
    """The computer is about to shoot."""
    return slide(200, 420, 0.2, 0.6, 0.03)


def posts() -> np.ndarray:
    """The net, when you ask for it: the lowest row, then the highest."""
    return join(bell(ROW_NOTES[2] * 2, 0.16, 0.7), silence(0.03),
                bell(ROW_NOTES[4] * 2, 0.3, 0.7))


# ---- the match -----------------------------------------------------------
def crowd(seconds: float, volume: float) -> np.ndarray:
    """Many people at once: a soft roar that swells."""
    count = int(RATE * seconds)
    return noise(seconds, volume, 0.05, 10) * np.sin(
        np.linspace(0.15, np.pi, count))


def horn(seconds: float = 0.8) -> np.ndarray:
    return mix(pulse(185, seconds, 0.4, 0.4, 0.03),
               pulse(233, seconds, 0.35, 0.4, 0.03),
               pulse(277, seconds, 0.3, 0.4, 0.03))


def goal() -> np.ndarray:
    """The goal horn, twice, and the crowd."""
    return mix(crowd(1.3, 0.6) * 0.8, join(horn(0.35), silence(0.08),
                                           horn(0.8)) * 0.8)


def against() -> np.ndarray:
    """The other side scores."""
    return join(*(pulse(tone, 0.13, 0.4, 0.4) for tone in (392, 330)),
                pulse(262, 0.4, 0.4, 0.4, 0.05))


def save() -> np.ndarray:
    """The goalie holds the puck."""
    return join(mix(fall_off(noise(0.06, 0.8, 0.001, 10)),
                    soft(170, 0.08, 0.8)), silence(0.04), whistle(0.25))


def lost() -> np.ndarray:
    """The other side has the puck."""
    return join(pulse(330, 0.12, 0.5, 0.3), pulse(220, 0.2, 0.5, 0.3))


def hurry() -> np.ndarray:
    return pulse(2100, 0.025, 0.5, 0.1)


def whistle(seconds: float = 0.25) -> np.ndarray:
    t = np.arange(int(RATE * seconds)) / RATE
    return soft(2500, seconds, 0.3, 0.02) * (0.7 + 0.3 * np.sign(
        np.sin(2 * np.pi * 36 * t)))


def penalty() -> np.ndarray:
    """A penalty for a defender: you have a power play."""
    return join(whistle(0.35), *(bell(tone, 0.09, 0.8)
                                 for tone in (587, 784, 988)))


def power_ends() -> np.ndarray:
    """Five seconds of the power play are left."""
    return join(bell(988, 0.09, 0.7), bell(784, 0.14, 0.7))


def full_strength() -> np.ndarray:
    """The defender is back on the ice."""
    return join(*(bell(tone, 0.09, 0.8) for tone in (988, 784, 587)))


# ---- face-offs -----------------------------------------------------------
def get_set() -> np.ndarray:
    """Both sides wait for the puck."""
    return join(soft(196, 0.12, 0.6), silence(0.05), soft(196, 0.12, 0.6))


def drop() -> np.ndarray:
    """The puck drops. Now!"""
    return mix(bell(1760, 0.18, 0.9), fall_off(noise(0.04, 0.8, 0.001, 2)))


def won() -> np.ndarray:
    return join(soft(523, 0.07, 0.6), soft(784, 0.14, 0.6))


# ---- the original game ---------------------------------------------------
# Notes and times were measured in videos of it, except the first two.
def spot_step(row: int) -> np.ndarray:
    """A step to a place where a shot can go in."""
    return mix(step(row), join(silence(0.03),
                               soft(1760, 0.06, 0.4)))


def open_way() -> np.ndarray:
    """Nobody is between you and the net. Shoot!"""
    return join(bell(1568, 0.05, 0.8), bell(2093, 0.09, 0.8))


def free_bump() -> np.ndarray:
    """The high beep of a bump."""
    return pulse(1970, 0.09, 0.45, 0.5)


def one_beep() -> np.ndarray:
    return pulse(1765, 0.12, 0.45, 0.5)


def two_beeps() -> np.ndarray:
    return join(one_beep(), silence(0.06), one_beep())


def referee(seconds: float = 0.6) -> np.ndarray:
    """A whistle."""
    turn = [pulse(note, 0.012, 0.35, 0.5) for note in (1435, 1765, 1593)]
    return join(*(turn * round(seconds / 0.036)))


def two_whistles() -> np.ndarray:
    """A penalty."""
    return join(referee(0.55), silence(0.1), referee(0.55))


def sirens(count: int) -> np.ndarray:
    """Four for a goal. Each rises and starts again."""
    return join(*([slide(950, 1520, 0.42, 0.4), silence(0.01)] * count))


def clock_tick() -> np.ndarray:
    """The pace of the defense."""
    return pulse(2627, 0.006, 0.3, 0.5)


# ---- the opening announcement --------------------------------------------
def intro_start() -> np.ndarray:
    """A crowd, a face-off, and a race up the ice."""
    strides = [part for n in range(9) for part in (
        step(min(6, n)) * 0.8, silence(0.11))]
    return mix(crowd(3.4, 0.35), join(get_set(), silence(0.5), drop(),
                                      silence(0.2), *strides))


def intro_end() -> np.ndarray:
    return join(silence(0.2), shot(4), silence(0.02), puck(3), silence(0.03),
                puck(4), silence(0.03), goal(), silence(0.2))
