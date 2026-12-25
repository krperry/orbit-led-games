"""The sounds of LED Street Fighting, all made from arithmetic.

A higher note means higher up in the picture. Challenger 1 is one rough buzz,
and challenger 2 is two thin quick ones. Tokens sparkle, and the exit hums.
"""
import numpy as np

from waves import (RATE, bell, envelope, fall_off, join, mix, noise, pulse,
                   silence, slide, soft)

ROW_NOTES = (262, 330, 392, 494, 587)


def bend(above: int) -> float:
    return 1.35 if above > 0 else 0.74 if above < 0 else 1.0


# ---- you -----------------------------------------------------------------
def step(row: int, wet: bool = False) -> np.ndarray:
    """A short chirp with the note of the row. Slow squares splash."""
    note = ROW_NOTES[row]
    chirp = slide(note, note * 1.12, 0.05, 0.5)
    return join(chirp, noise(0.12, 0.35, 0.03, 4)) if wet else chirp


def my_dash() -> np.ndarray:
    return mix(noise(0.12, 0.35, 0.03, 3), slide(300, 600, 0.12, 0.4))


def bump(why: str) -> np.ndarray:
    """What stops you, each with a sound of its own."""
    if why == "blocker":                     # a wooden stall
        return mix(fall_off(noise(0.05, 0.7, 0.001, 9)),
                   soft(180, 0.08, 0.8))
    if why == "fence":                       # a crackle of light
        return mix(pulse(1300, 0.14, 0.35, 0.1), noise(0.14, 0.3, 0.01, 1))
    if why == "exit":                        # a locked gate
        return mix(bell(311, 0.25, 0.8), bell(329, 0.25, 0.6))
    if why == "rival":
        return join(soft(110, 0.05, 0.8), soft(140, 0.06, 0.8))
    return mix(fall_off(noise(0.08, 0.5, 0.002, 20)), soft(85, 0.1, 0.8))


def ahead(why: str) -> np.ndarray:
    """The next square that way is not free. The same, but only a hint."""
    return bump(why) * 0.35


def my_windup(name: str) -> np.ndarray:
    if name == "tag":
        return soft(330, 0.05, 0.45)
    return join(soft(220, 0.05, 0.5), silence(0.03), soft(220, 0.05, 0.5))


def my_guard() -> np.ndarray:
    return join(soft(196, 0.03, 0.5), soft(294, 0.05, 0.5))


def my_guard_down() -> np.ndarray:
    return join(soft(294, 0.03, 0.35), soft(196, 0.04, 0.35))


def locked() -> np.ndarray:
    return pulse(130, 0.03, 0.4, 0.5)


def tired() -> np.ndarray:
    return join(pulse(150, 0.06, 0.45, 0.5), silence(0.03),
                pulse(110, 0.1, 0.45, 0.5))


def heart() -> np.ndarray:
    return join(soft(62, 0.07, 0.95), silence(0.07), soft(55, 0.09, 0.8))


# ---- the floor -----------------------------------------------------------
def token_here(above: int) -> np.ndarray:
    """The nearest token: a thin sparkle that bends to its row."""
    note = 1568 * 2 ** (above / 8)
    return mix(slide(note, note * bend(above), 0.13, 0.35),
               bell(note, 0.13, 0.45))


def exit_here(above: int) -> np.ndarray:
    """The open exit: a warm hum of two notes."""
    note = 220 * 2 ** (above / 8)
    return mix(slide(note, note * bend(above), 0.24, 0.6),
               slide(note * 1.5, note * 1.5 * bend(above), 0.24, 0.4))


def way_on(way: int) -> np.ndarray:
    """Nothing in sight. Rising: walk right. Falling: walk left."""
    notes = (523, 659, 784) if way > 0 else (784, 659, 523)
    return join(*(soft(note, 0.05, 0.4) for note in notes))


def fence(is_open: bool) -> np.ndarray:
    """A fence opens or closes."""
    if is_open:
        return join(slide(500, 1500, 0.12, 0.4), bell(1500, 0.1, 0.4))
    count = int(RATE * 0.25)
    buzz = pulse(1300, count / RATE, 0.35, 0.1)
    return buzz * np.linspace(0.3, 1, len(buzz))


def got_token(number: int) -> np.ndarray:
    """A token. The note rises with each one in this sector."""
    note = 880 * 2 ** (min(number, 8) * 2 / 12)
    return join(bell(note, 0.06, 0.9), bell(note * 1.5, 0.14, 0.9))


def exit_opens() -> np.ndarray:
    return join(*(bell(n, 0.09, 0.8) for n in (392, 523, 659)),
                mix(bell(784, 0.35, 0.8), soft(196, 0.35, 0.4, 0.05)))


def half_way() -> np.ndarray:
    return join(bell(587, 0.1, 0.7), bell(587, 0.2, 0.7))


# ---- challengers ---------------------------------------------------------
def voice(slot: int, note: float, turn: float, seconds: float) -> np.ndarray:
    """The two challengers: one rough buzz, or two thin quick ones."""
    if slot == 0:
        body = pulse(note, seconds, 0.35, 0.45)
        return mix(body, slide(note, note * turn, seconds, 0.45))
    part = mix(pulse(note * 2, seconds / 2 - 0.01, 0.4, 0.12),
               slide(note * 2, note * 2 * turn, seconds / 2 - 0.01, 0.35))
    return join(part, silence(0.02), part)


def rival_here(slot: int, above: int, reach: int) -> np.ndarray:
    """Where a challenger is. One bell: your pulse reaches. Two: your tag."""
    note = 196 * 2 ** (above / 6)
    body = voice(slot, note, bend(above), 0.11)
    ping = bell(1760, 0.04, 0.7)
    return join(body, *([ping] * reach)) if reach else body


def arrives(slot: int) -> np.ndarray:
    """A new challenger: its own sound, three times, rising."""
    return join(*(join(voice(slot, note, 1, 0.09), silence(0.03))
                  for note in (165, 196, 247)))


def windup(slot: int, name: str, seconds: float) -> np.ndarray:
    """A challenger is about to tag. The end of the sound is the tag."""
    count = int(RATE * seconds)
    t = np.arange(count) / RATE
    start, end = (420, 1100) if name == "tag" else (250, 760)
    pitch = np.geomspace(start, end, count)
    phase = 2 * np.pi * np.cumsum(pitch) / RATE
    if slot == 0:
        wave = np.sin(phase) + 0.35 * np.sin(2 * phase)
    else:                                    # thin and trembling
        wave = (np.sin(2 * phase) * 0.8 + 0.2 * np.sin(phase)) * (
            0.65 + 0.35 * np.sign(np.sin(2 * np.pi * 30 * t)))
    if name == "pulse":
        wave = wave * (np.modf(t / seconds * 4)[0] < 0.62)
    return wave * envelope(count, 0.006) * np.linspace(0.45, 0.8, count)


def rival_guard(slot: int) -> np.ndarray:
    part = pulse(560 if slot == 0 else 1100, 0.03, 0.55, 0.15)
    return join(part, silence(0.03), part)


def goes_home(slot: int) -> np.ndarray:
    """No sparks left: a cheerful slide out of the picture."""
    note = 700 if slot == 0 else 1200
    return join(slide(note, note / 4, 0.3, 0.6), bell(1047, 0.08, 0.8),
                bell(1568, 0.2, 0.8))


# ---- results -------------------------------------------------------------
def tagged(points: int) -> np.ndarray:
    """Your tag scores: one bell more than the points."""
    notes = (784, 1047, 1319, 1568)[:points + 1]
    return join(*(bell(note, 0.08, 0.9) for note in notes))


def drained(name: str) -> np.ndarray:
    """You lose charge: a thud, and falling notes."""
    thud = mix(fall_off(noise(0.08, 0.9, 0.001, 16)), soft(90, 0.09, 0.9))
    notes = (247, 196) if name == "tag" else (247, 196, 147)
    return join(thud, *(pulse(note, 0.07, 0.5, 0.35) for note in notes))


def parry() -> np.ndarray:
    clack = mix(fall_off(noise(0.03, 0.9, 0.001, 3)), bell(740, 0.05, 0.9))
    return join(clack, silence(0.03), clack)


def stopped() -> np.ndarray:
    return mix(fall_off(noise(0.07, 0.7, 0.001, 8)), bell(210, 0.18, 0.9))


def my_miss() -> np.ndarray:
    return noise(0.14, 0.4, 0.05, 6)


def rival_miss() -> np.ndarray:
    return mix(noise(0.12, 0.3, 0.04, 2), slide(900, 500, 0.12, 0.3))


# ---- the walk ------------------------------------------------------------
def get_set() -> np.ndarray:
    return join(soft(330, 0.08, 0.5), silence(0.1), soft(330, 0.08, 0.5))


def go() -> np.ndarray:
    return bell(1175, 0.2, 0.8)


def tick() -> np.ndarray:
    return pulse(2100, 0.025, 0.5, 0.1)


def sector_done() -> np.ndarray:
    return join(*(bell(note, 0.1, 0.85) for note in (523, 784, 659, 1047)),
                bell(1319, 0.5, 0.8))


def try_lost() -> np.ndarray:
    return join(slide(500, 120, 0.5, 0.6), pulse(110, 0.3, 0.45, 0.4, 0.04))


def victory() -> np.ndarray:
    return join(*(bell(note, 0.12, 0.8) for note in
                  (523, 659, 784, 659, 784)), bell(1047, 0.8, 0.9))


def defeat() -> np.ndarray:
    return join(*(pulse(note, 0.16, 0.45, 0.4) for note in (392, 330, 294)),
                pulse(262, 0.5, 0.45, 0.4, 0.05))


# ---- the opening announcement --------------------------------------------
def intro_start() -> np.ndarray:
    walk = [part for n in range(8) for part in (
        step(n % 5), silence(0.1), token_here(0) if n % 2 else silence(0.13),
        silence(0.05))]
    return join(*walk, got_token(1), silence(0.1), arrives(0))


def intro_end() -> np.ndarray:
    return join(windup(0, "tag", 0.42), parry(), silence(0.1), tagged(1),
                goes_home(0), silence(0.1), sector_done())
