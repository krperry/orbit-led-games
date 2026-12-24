"""All the game's sounds, made from arithmetic. There are no recordings here.

The first group rebuilds the sounds of the 1978 unit from the pitch and
length of each note, measured by running its program (see RESEARCH.md). The
second group is ours: sound indicators for playing by ear.
"""
import numpy as np

from game import CATCHER, FIELDERS, PATH, PITCHES, SCORED, pitch_time

RATE = 44100
CLOCK = 70000                  # the 1978 processor's steps in a second


def envelope(count, fade):
    ramp = min(count // 2, max(1, int(RATE * fade)))
    shape = np.ones(count)
    shape[:ramp] = np.linspace(0, 1, ramp)
    shape[count - ramp:] = np.linspace(1, 0, ramp)
    return shape


def pulse(frequency, seconds, volume=0.5, duty=0.5, fade=0.001):
    """The one-bit sound of the original: on for part of each cycle.

    It is built from harmonics, so high notes stay clean.
    """
    t = np.arange(int(RATE * seconds)) / RATE
    wave = np.zeros_like(t)
    for n in range(1, 60):
        if frequency * n > 14000:
            break
        wave += np.sin(np.pi * n * duty) / n * np.cos(
            2 * np.pi * frequency * n * t)
    return wave * envelope(len(t), fade) * volume


def soft(frequency, seconds, volume=0.5, fade=0.004):
    """A rounder tone for the sound indicators, unlike the original's."""
    t = np.arange(int(RATE * seconds)) / RATE
    wave = np.sin(2 * np.pi * frequency * t) + 0.3 * np.sin(
        4 * np.pi * frequency * t)
    return wave * envelope(len(t), fade) * volume


def noise(seconds, volume, fade=0.004, smooth=1):
    """A hiss. Smoothing over more samples makes it duller."""
    count = int(RATE * seconds)
    wave = np.random.default_rng(1978).uniform(-1, 1, count + smooth)
    wave = np.convolve(wave, np.ones(smooth) / smooth ** 0.5, "valid")
    return wave[:count] * envelope(count, fade) * volume


def silence(seconds):
    return np.zeros(int(RATE * seconds))


def join(*waves):
    return np.concatenate(waves)


# ---- the 1978 unit's sounds ----------------------------------------------
def squeak():
    """A ball or a strike."""
    return pulse(2188, 0.014, 0.9, 0.09)


def plop():
    """An out: 15 short notes, each a little lower than the last."""
    return join(*(pulse(CLOCK / period, 16 * period / CLOCK, 0.55, 0.25,
                        0.0005) for period in range(87, 130, 3)))


def beep():
    """A hit. One, two or three of these for the number of bases."""
    return pulse(795, 0.078, 0.6, 0.33)


def beeps(count):
    return join(*([beep(), silence(0.255)] * count))


def tune():
    """A run scores: two rising tones, "ta ta!"."""
    return join(pulse(795, 0.18, 0.6, 0.33), pulse(1094, 0.218, 0.6, 0.45))


def horn():
    """The end of a half inning."""
    return join(pulse(1094, 0.217, 0.65, 0.45), pulse(795, 0.3, 0.65, 0.4))


def final_horn():
    """The end of the game."""
    return pulse(365, 0.653, 0.95, 0.31)


# ---- the ball, for playing by ear ----------------------------------------
# One note for each light on a pitch's path. They rise toward the plate. The
# strike zone is a clear jump up, and the catcher's glove is a low thud.
BALL_NOTES = (300, 340, 385, 440, 500, 800, 1000, 1250, 180)


def ball(index, seconds, curving=False, pitch_range=1.0):
    """The ball at one light, for as long as it stays there.

    A light beside the straight path gets two notes at once, so a curve can
    be told from a straight pitch without stereo.
    """
    note = BALL_NOTES[index] * pitch_range
    seconds = min(seconds, 0.12)
    if index == CATCHER:
        return soft(note, 0.05, 0.7) + noise(0.05, 0.25, 0.01, 6)
    wave = soft(note, seconds, 0.5, 0.003)
    if curving:
        wave = 0.7 * wave + soft(note * 1.5, seconds, 0.35, 0.003)
    return wave


def is_curving(spot):
    return spot in ("c2", "c3", "c4")


def ball_pan(spot):
    return 0.7 if is_curving(spot) else 0.0


def whole_pitch(name, pro, pitch_range=1.0, wide=True):
    """One pitch from the mound to the glove, as it sounds in a game."""
    parts = []
    for index, spot in enumerate(PITCHES[name].path):
        seconds = pitch_time(name, index, pro)
        wave = ball(index, seconds, is_curving(spot), pitch_range)
        room = np.zeros(int(RATE * seconds))
        room[:len(wave)] = wave[:len(room)]
        parts.append(stereo(room, ball_pan(spot) if wide else 0.0))
    return np.concatenate(parts)


def wind_up():
    """PITCH was pressed."""
    return soft(220, 0.03, 0.35)


def swing():
    return noise(0.09, 0.35, 0.04, 5)


def crack():
    """The bat meets the ball."""
    return noise(0.03, 0.9, 0.001) * np.linspace(1, 0.2, int(RATE * 0.03))


# ---- fielders and runners ------------------------------------------------
# From the left of the field to the right, so mono players hear it too.
FIELD_NOTES = dict(zip(FIELDERS, (196, 247, 294, 370, 440)))
FIELD_PANS = dict(zip(FIELDERS, (-0.9, -0.6, 0.0, 0.6, 0.9)))


def loose_ball(fielder):
    """Repeats for as long as the fielder's light is on.

    The beat never changes, as the light does not, so it does not tell how
    much time is left.
    """
    return join(soft(FIELD_NOTES[fielder], 0.06, 0.4, 0.01), silence(0.14))


def fielded():
    return soft(140, 0.06, 0.6)


# Home, first, second, third and home again: a rising chord.
BASE_NOTES = (262, 330, 392, 523, 659)


def runner_note(place):
    """The two lights between bases climb from one base's note to the next."""
    base, part = divmod(place, 3)
    low = BASE_NOTES[base]
    if not part:
        return low
    return low * (BASE_NOTES[base + 1] / low) ** (part / 3)


def runner(place, leader=False):
    """A runner's step: short between bases, a double note on a base."""
    note = runner_note(place)
    if place % 3:
        wave = soft(note, 0.035, 0.45)
    else:
        wave = join(soft(note, 0.05, 0.55), silence(0.02),
                    soft(note, 0.08, 0.55))
    # The leading runner comes just after the batter, an octave up and quiet.
    if leader:
        wave = join(silence(0.09), soft(note * 2, 0.05, 0.25))
    return wave


def runner_pan(place):
    """First base is on the right and third base is on the left."""
    side = {0: 0.0, 1: 0.3, 2: 0.6, 3: 0.9, 4: 0.6, 5: 0.3, 6: 0.0,
            7: -0.3, 8: -0.6, 9: -0.9, 10: -0.6, 11: -0.3, SCORED: 0.0}
    return side[place]


def trip(last, seconds, wide=True):
    """A runner going from home plate to a place, for the sound lessons."""
    parts = []
    for place in range(min(last, len(PATH)) + 1):
        room = np.zeros(int(RATE * seconds))
        wave = runner(place)[:len(room)]
        room[:len(wave)] = wave
        parts.append(stereo(room, runner_pan(place) if wide else 0.0))
    return np.concatenate(parts)


# ---- the menus -----------------------------------------------------------
def move():
    return soft(600, 0.015, 0.25)


def choose():
    return join(soft(600, 0.03, 0.3), soft(900, 0.04, 0.3))


def not_now():
    """That key does nothing at the moment."""
    return soft(75, 0.12, 0.7)


# ---- for the sound device ------------------------------------------------
def stereo(wave, pan=0.0):
    """Place a mono wave between the left ear (-1) and the right ear (1)."""
    if wave.ndim == 2:
        return wave
    angle = (pan + 1) * np.pi / 4
    return np.column_stack((wave * np.cos(angle), wave * np.sin(angle)))


def to_pcm(wave, pan=0.0):
    """The 16-bit stereo array pygame wants."""
    both = stereo(wave, pan)
    return (np.clip(both, -1, 1) * 32000).astype(np.int16).copy(order="C")
