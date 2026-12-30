"""Stands in for waves.py. A Wave names a sound that was made on a PC."""
import json
import math
from pathlib import Path

from pygame import Sound

RATE = 48000
SIDE_WORDS = {0: "straight ahead", 1: "near", 2: "farther", 3: "far"}
# Sounds with too many variants to make each one: a row of another sound, and
# the silence after each. War plays the cards of a battle like this.
ROWS = {"battle": ("rank", 0.05)}
made: dict = {}                # name: {details: (start, length, channels)}
wanted: set | None = None      # tools/update_games.py collects names here


def open_sounds(path: Path) -> None:
    made.clear()
    if path.is_file():
        for name, details, *place in json.loads(path.read_text("utf-8")):
            made.setdefault(name, {})[freeze(details)] = tuple(place)


def freeze(details) -> tuple:
    """The same details always give the same key, and 2.0 is 2."""
    return tuple(freeze(d) if isinstance(d, (list, tuple))
                 else round(float(d), 4) if isinstance(d, (int, float))
                 else d for d in details)


def nearest(name: str, details: tuple) -> tuple:
    """The sound made for these details, or for the closest numbers."""
    choices = made[name]
    if details in choices:
        return choices[details]

    def apart(other):
        """The first details count most: which lane, before how fast."""
        if len(other) != len(details):
            return [math.inf]
        return [abs(a - b) if isinstance(a, float) and isinstance(b, float)
                else float(a != b) for a, b in zip(details, other)]
    return choices[min(choices, key=apart)]


class Wave:
    def __init__(self, name, details=(), before=0, after=0, mono=False):
        self.name, self.details = name, details
        self.before, self.after, self.mono = before, after, mono
        self.row = []
        if name in ROWS:
            each, gap = ROWS[name]
            self.row = [part for detail in (details or ((7, 9),))[0]
                        for part in (Wave(each, freeze((detail,))),
                                     Wave("silence", freeze((gap,))))]
            self.place = (0, 0, 1)
        elif wanted is not None:
            wanted.add((name, details))
            self.place = (0, 0, 1)
        else:
            self.place = nearest(name, details)
        self.ndim = 1 if mono else self.place[2]

    def mean(self, axis):
        return Wave(self.name, self.details, self.before, self.after, True)

    def pieces(self) -> str:
        """start:length:kind for each part. Kind 3 is stereo made mono."""
        start, length, channels = self.place
        kind = 3 if channels == 2 and self.mono else channels
        parts = [part.pieces() for part in self.row] or [
            f"{start}:{length}:{kind}"]
        if self.before:
            parts = [Wave("tick_low").pieces()] * self.before + parts
        if self.after:
            parts += [Wave("tick_gap").pieces()]
            parts += [Wave("tick_high").pieces()] * self.after
        return ",".join(parts)


def zone(side: float, reach: int = 3) -> int:
    """How far to one side, in three steps. 0 is straight ahead."""
    if not side:
        return 0
    steps = min(3, max(1, math.ceil(abs(side) * 3 / reach - 1e-9)))
    return steps if side > 0 else -steps


def with_ticks(wave: Wave, side: float, reach: int = 3) -> Wave:
    """Low ticks before a sound mean left. High ticks after it mean right."""
    steps = zone(side, reach)
    return Wave(wave.name, wave.details, max(0, -steps), max(0, steps),
                wave.mono)


def to_pcm(wave: Wave, pan: float = 0.0) -> Sound:
    if wave.ndim == 2:
        return Sound(pieces=wave.pieces())
    angle = (pan + 1) * math.pi / 4
    return Sound(pieces=wave.pieces(), left=math.cos(angle),
                 right=math.sin(angle))


def __getattr__(name):
    """Any other name is a function that makes a sound."""
    if name.startswith("__"):
        raise AttributeError(name)
    return lambda *details: Wave(name, freeze(details))
