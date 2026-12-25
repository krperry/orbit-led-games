"""The sounds that every duel shares, all made from arithmetic.

What matters most is the windup: it lasts exactly as long as the real one, so
the moment it ends is the moment the action can score. A quick action is one
smooth rise. A slow one is a rise in beats. A feint starts like a quick one
and then drops. The zones have sounds of their own, not only other notes.
"""
import numpy as np

from waves import (RATE, bell, envelope, fall_off, join, mix, noise, pulse,
                   silence, slide, soft)

ROW_NOTES = (262, 311, 370, 440, 523, 622, 740)
LOWS, HIGHS = ("low", "lower"), ("high", "upper")


# ---- windups -------------------------------------------------------------
def rise(start: float, end: float, seconds: float, zone: str,
         beats: int = 0) -> np.ndarray:
    """A tone that climbs to the moment of the strike."""
    count = int(RATE * seconds)
    t = np.arange(count) / RATE
    pitch = np.geomspace(start, end, count)
    if zone in LOWS:
        pitch = pitch / 2
    phase = 2 * np.pi * np.cumsum(pitch) / RATE
    wave = np.sin(phase)
    if zone in LOWS:                         # a growl
        wave = np.tanh(3 * wave + 1.5 * np.sin(phase / 2)) * 0.9
    elif zone in HIGHS:                      # a thin, trembling whistle
        wave = (np.sin(2 * phase) * 0.7 + wave * 0.2) * (
            0.65 + 0.35 * np.sign(np.sin(2 * np.pi * 32 * t)))
    else:
        wave = wave + 0.35 * np.sin(2 * phase)
    if beats:
        wave = wave * (np.modf(t / seconds * beats)[0] < 0.62)
    return wave * envelope(count, 0.006) * np.linspace(0.45, 0.8, count)


def windup(name: str, seconds: float, zone: str = "") -> np.ndarray:
    """The rival is about to act. The end of the sound is the strike."""
    if name in ("quick", "fast"):
        return rise(420, 1100, seconds, zone)
    if name == "feint":
        return join(rise(420, 760, seconds * 0.55, zone),
                    rise(500, 260, seconds * 0.45, zone))
    return rise(250, 760, seconds, zone, beats=4)


def my_windup(name: str) -> np.ndarray:
    """Your own action begins. Short, so it hides nothing."""
    if name in ("quick", "fast"):
        return soft(330, 0.05, 0.45)
    if name == "feint":
        return join(soft(330, 0.03, 0.4), soft(247, 0.05, 0.4))
    return join(soft(220, 0.05, 0.5), silence(0.03), soft(220, 0.05, 0.5))


# ---- results -------------------------------------------------------------
def scored(points: int) -> np.ndarray:
    """Your touch counts: bright bells, one for each point and one more."""
    notes = (784, 1047, 1319, 1568)[:points + 1]
    return join(*(bell(note, 0.09, 0.9) for note in notes),
                bell(notes[-1], 0.16, 0.6))


def struck(points: int) -> np.ndarray:
    """The rival's touch counts: a thud, then low notes that fall."""
    thud = mix(fall_off(noise(0.08, 0.9, 0.001, 16)), soft(90, 0.09, 0.9))
    notes = (247, 208, 175, 147)[:points + 1]
    return join(thud, *(pulse(note, 0.07, 0.5, 0.35) for note in notes))


def parry() -> np.ndarray:
    """Your guard stopped it: two clacks of wood."""
    clack = mix(fall_off(noise(0.03, 0.9, 0.001, 3)), bell(740, 0.05, 0.9))
    return join(clack, silence(0.03), clack)


def stopped() -> np.ndarray:
    """The rival's guard stopped you: one dull clank."""
    return mix(fall_off(noise(0.07, 0.7, 0.001, 8)), bell(210, 0.18, 0.9))


def my_miss() -> np.ndarray:
    """You touched only air."""
    return noise(0.14, 0.4, 0.05, 6)


def rival_miss() -> np.ndarray:
    """The rival touched only air."""
    return mix(noise(0.12, 0.3, 0.04, 2), slide(900, 500, 0.12, 0.3))


def clash() -> np.ndarray:
    """Both touched at once, and nothing counts."""
    return mix(bell(988, 0.3, 0.6), bell(932, 0.3, 0.6),
               fall_off(noise(0.05, 0.6, 0.001, 2)))


# ---- guards and zones ----------------------------------------------------
def my_guard() -> np.ndarray:
    return join(soft(196, 0.03, 0.5), soft(294, 0.05, 0.5))


def my_guard_down() -> np.ndarray:
    return join(soft(294, 0.03, 0.35), soft(196, 0.04, 0.35))


def rival_guard(zone: str = "") -> np.ndarray:
    """The rival's guard goes up: two hard, level knocks."""
    note = 1100 if zone in HIGHS else 280 if zone in LOWS else 560
    part = pulse(note, 0.03, 0.55, 0.15)
    return join(part, silence(0.03), part)


def rival_guard_down() -> np.ndarray:
    return pulse(400, 0.03, 0.4, 0.15)


def zone_note(zone: str) -> np.ndarray:
    """What a zone sounds like, short."""
    if zone in LOWS:
        return rise(300, 300, 0.12, zone)
    if zone in HIGHS:
        return rise(800, 800, 0.12, zone)
    return rise(520, 520, 0.12, zone)


def my_zone(zone: str) -> np.ndarray:
    """You aim and guard at another height."""
    return zone_note(zone) * 0.7


def rival_zone(zone: str) -> np.ndarray:
    """The rival changes its height: the zone, twice."""
    note = zone_note(zone)
    return join(note[:len(note) // 2], silence(0.03), note)


# ---- you -----------------------------------------------------------------
def edge() -> np.ndarray:
    """The edge of the field stops you."""
    return mix(fall_off(noise(0.08, 0.5, 0.002, 20)), soft(85, 0.1, 0.8))


def bump() -> np.ndarray:
    """The rival is in the way."""
    return join(soft(110, 0.05, 0.8), soft(140, 0.06, 0.8))


def my_dash() -> np.ndarray:
    """A quick step."""
    return mix(noise(0.12, 0.35, 0.03, 3), slide(300, 600, 0.12, 0.4))


def locked() -> np.ndarray:
    """Not yet: you are still busy with something else."""
    return pulse(130, 0.03, 0.4, 0.5)


def tired() -> np.ndarray:
    """You have too little energy for that."""
    return join(pulse(150, 0.06, 0.45, 0.5), silence(0.03),
                pulse(110, 0.1, 0.45, 0.5))


def heart() -> np.ndarray:
    """Your energy is low."""
    return join(soft(62, 0.07, 0.95), silence(0.07), soft(55, 0.09, 0.8))


# ---- the match -----------------------------------------------------------
def get_set() -> np.ndarray:
    """In a moment it goes on."""
    return join(soft(330, 0.08, 0.5), silence(0.1), soft(330, 0.08, 0.5))


def ring_bell(times: int = 1) -> np.ndarray:
    """The bell: once to go on, three times at the end of a round."""
    one = mix(bell(1050, 0.28, 0.8), bell(1580, 0.2, 0.35))
    return join(*([one] * (times - 1)), mix(bell(1050, 0.9, 0.8),
                                            bell(1580, 0.6, 0.35)))


def go() -> np.ndarray:
    """Now!"""
    return bell(1175, 0.2, 0.8)


def tick() -> np.ndarray:
    """The last seconds: ten, five, three, two, one."""
    return pulse(2100, 0.025, 0.5, 0.1)


def warning() -> np.ndarray:
    """Someone left the field."""
    count = int(RATE * 0.4)
    t = np.arange(count) / RATE
    return soft(2500, count / RATE, 0.3, 0.02) * (
        0.7 + 0.3 * np.sign(np.sin(2 * np.pi * 36 * t)))


def victory() -> np.ndarray:
    return join(*(bell(note, 0.14, 0.8) for note in (523, 659, 784)),
                bell(1047, 0.7, 0.9))


def defeat() -> np.ndarray:
    return join(*(pulse(note, 0.16, 0.45, 0.4) for note in (392, 330, 294)),
                pulse(262, 0.5, 0.45, 0.4, 0.05))
