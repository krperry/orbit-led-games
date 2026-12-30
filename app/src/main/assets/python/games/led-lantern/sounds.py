"""The sounds of LED Lantern, all made from arithmetic.

Bright means ahead of you, and dull and low means behind you. Louder and
faster means closer. Each kind of thing has a voice of its own.
"""
import numpy as np

from waves import (RATE, bell, envelope, fall_off, join, mix, noise, pulse,
                   silence, slide, soft)

LOUD = (0.16, 0.3, 0.5, 0.75, 1.0)   # from far to near
NEAREST = len(LOUD) - 1
HULL_NOTES = (392, 494, 587, 784)
# The notes and their strength, seconds, and how fast it dies away.
VOICES = {
    "geode": (((165, 1), (330, 0.8), (495, 0.7)), 0.12, 18),
    "shard": (((520, 1), (1040, 0.6), (1570, 0.5)), 0.07, 30),
    "moth": (((290, 1), (311, 1), (1244, 0.6)), 0.16, 8),
    "spark": (((1047, 1), (1568, 0.8), (2637, 0.4)), 0.2, 14)}


def struck(notes, seconds: float, decay: float, volume: float,
           bend: float = 0.0, hiss: float = 0.0) -> np.ndarray:
    """Notes that die away. bend moves the pitch, and hiss adds noise."""
    t = np.arange(int(RATE * seconds)) / RATE
    bent = t + bend * t * t / (2 * seconds)
    wave = sum(strength * np.sin(2 * np.pi * note * bent)
               for note, strength in notes) / sum(s for _, s in notes)
    if hiss:
        wave = wave * (1 - hiss) + hiss * noise(seconds, 0.9, 0.001,
                                                9)[:len(t)]
    return wave * np.exp(-decay * t) * envelope(len(t), 0.004) * volume


# ---- what is around you --------------------------------------------------
def voice(kind: str, behind: bool, near: int) -> np.ndarray:
    notes, seconds, decay = VOICES[kind]
    if behind:
        notes = ((notes[0][0] * 0.7, 1),)
    return struck(notes, seconds, decay, 0.8 * LOUD[near])


def on_target() -> np.ndarray:
    """A shot would hit now."""
    return struck(((2100, 1),), 0.03, 60, 0.6)


def warning(behind: bool) -> np.ndarray:
    """Something is about to hit you."""
    part = (struck(((518, 1), (550, 1)), 0.05, 6, 0.95) if behind else
            struck(((740, 1), (785, 1), (2220, 0.5)), 0.05, 6, 0.85))
    return join(part, silence(0.025), part)


def moth_comes() -> np.ndarray:
    """Its own voice three times, rising."""
    return join(*(join(struck(((note, 1), (note * 1.07, 1), (note * 4, 0.6)),
                              0.1, 6, 0.8), silence(0.03))
                  for note in (207, 244, 290)))


# ---- your ship -----------------------------------------------------------
def engine() -> np.ndarray:
    """A low rumble that goes round and round without a click."""
    t = np.arange(RATE // 2) / RATE
    wave = np.sin(2 * np.pi * 60 * t) + 0.6 * np.sin(2 * np.pi * 90 * t)
    count = len(t)
    air = np.random.default_rng(7).uniform(-1, 1, count)
    air = np.convolve(np.tile(air, 2), np.ones(12) / 12 ** 0.5,
                      "valid")[:count]
    return 0.22 * wave + 0.12 * air


def shot() -> np.ndarray:
    return struck(((900, 1), (1350, 0.4)), 0.10, 22, 0.5, -0.8)


def empty() -> np.ndarray:
    """You cannot shoot here."""
    return pulse(130, 0.03, 0.4, 0.5)


def click() -> np.ndarray:
    """You turned by one hour of a clock."""
    return struck(((1250, 1),), 0.02, 90, 0.3)


def heart() -> np.ndarray:
    return join(soft(62, 0.07, 0.95), silence(0.07), soft(55, 0.09, 0.8))


# ---- results -------------------------------------------------------------
def broken(kind: str) -> np.ndarray:
    if kind == "geode":
        return struck(((140, 1), (210, 0.6)), 0.4, 9, 1.0, -0.5, 0.6)
    if kind == "shard":
        return struck(((900, 1), (1700, 0.7)), 0.25, 14, 1.0, -0.3, 0.5)
    return struck(((420, 1), (445, 1)), 0.4, 7, 0.9, -1.0)


def caught(hull: int) -> np.ndarray:
    """A spark mends the hull: one bell for each part that is whole."""
    return join(slide(500, 1000, 0.09, 0.5),
                *(bell(note, 0.09, 0.9) for note in HULL_NOTES[:hull]))


def crash(hull: int) -> np.ndarray:
    """A thud, then one low note for each part that is still whole."""
    thud = struck(((70, 1), (110, 0.8)), 0.4, 6, 1.0, -0.4, 0.5)
    return join(thud, *(part for _ in range(hull) for part in
                        (pulse(247, 0.06, 0.5, 0.35), silence(0.05))))


def faded() -> np.ndarray:
    return slide(1047, 520, 0.2, 0.25)


def dodged() -> np.ndarray:
    return join(bell(784, 0.08, 0.8), bell(1047, 0.16, 0.8))


# ---- the game ------------------------------------------------------------
def get_set() -> np.ndarray:
    return join(soft(330, 0.08, 0.5), silence(0.1), soft(330, 0.08, 0.5))


def go() -> np.ndarray:
    return bell(1175, 0.2, 0.8)


def sector_done() -> np.ndarray:
    return join(*(bell(note, 0.1, 0.85) for note in (523, 659, 784, 988)),
                bell(1319, 0.5, 0.8))


def victory() -> np.ndarray:
    return join(*(bell(note, 0.12, 0.8) for note in
                  (523, 659, 784, 659, 784)), bell(1047, 0.8, 0.9))


def defeat() -> np.ndarray:
    return join(*(pulse(note, 0.16, 0.45, 0.4) for note in (392, 330, 294)),
                pulse(262, 0.5, 0.45, 0.4, 0.05))


# ---- the opening announcement --------------------------------------------
def intro_start() -> np.ndarray:
    drift = [part for near in range(NEAREST + 1) for part in (
        voice("geode", False, near), silence(0.26 - near * 0.04))]
    return join(*drift, on_target(), silence(0.06), on_target(),
                silence(0.06), shot(), broken("geode"),
                voice("shard", False, 4), silence(0.1),
                voice("shard", False, 3))


def intro_end() -> np.ndarray:
    return join(moth_comes(), shot(), fall_off(broken("moth"), 0.4),
                caught(4), silence(0.1), sector_done())
