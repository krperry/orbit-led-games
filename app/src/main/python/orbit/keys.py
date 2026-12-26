"""Turns the Orbit Speak's keys into the PC keys that the games know."""
import pygame as pg

DOWN, UP, REPEAT, CHORD, LONG = range(5)       # the SDK's key actions
LEAVE = -1                     # Space with Z, or Space with dots 1 5

# The SDK numbers a chord 3200 plus 1, 2, 4, 8, 16, 32 for dots 1 to 6. With
# the Space bar it is 3392 plus those. A dot alone is 3001 to 3006.
_CHORD, _WITH_SPACE = 3200, 3392


def _dots(text: str) -> int:
    return sum(1 << int(dot) - 1 for dot in text)


LETTERS = {_dots(dots): ord(letter) for letter, dots in zip(
    "abcdefghijklmnopqrstuvwxyz",
    "1 12 14 145 15 124 1245 125 24 245 13 123 134 1345 135 1234 12345 1235 "
    "234 2345 136 1236 2456 1346 13456 1356".split())}
# Computer braille numbers, low in the cell.
DIGITS = {_dots(dots): ord(digit) for digit, dots in zip(
    "1234567890", "2 23 25 256 26 235 2356 236 35 356".split())}
DOT = {3000 + n: str(n) for n in range(1, 7)}
SHIFT, CTRL = pg.KMOD_SHIFT, pg.KMOD_CTRL

SPECIAL = {
    3014: (pg.K_LEFT, 0), 3015: (pg.K_RIGHT, 0),
    3016: (pg.K_UP, 0), 3017: (pg.K_DOWN, 0),
    3396: (pg.K_LEFT, 0), 3424: (pg.K_RIGHT, 0),       # Space with 3 or 6
    3393: (pg.K_UP, 0), 3400: (pg.K_DOWN, 0),          # Space with 1 or 4
    3018: (pg.K_RETURN, 0), 3008: (pg.K_RETURN, 0),    # Select, dot 8
    3009: (pg.K_SPACE, 0), 3007: (pg.K_BACKSPACE, 0),  # dot 7
    3010: (pg.K_F1, 0), 3411: (pg.K_F1, 0),            # Space with H
    3011: (pg.K_F2, 0), 3013: (pg.K_F4, 0),
    3395: (pg.K_UP, 0), 3416: (pg.K_DOWN, 0),          # Space with 12 or 45
    3397: (pg.K_HOME, 0), 3399: (pg.K_HOME, 0),
    3432: (pg.K_END, 0), 3448: (pg.K_END, 0),
    3409: (LEAVE, 0), 3445: (LEAVE, 0),
    3003: (pg.K_LEFT, SHIFT), 3006: (pg.K_RIGHT, SHIFT)}

# Android's codes, for a USB or Bluetooth keyboard.
KEYBOARD = {
    19: pg.K_UP, 20: pg.K_DOWN, 21: pg.K_LEFT, 22: pg.K_RIGHT,
    23: pg.K_RETURN, 66: pg.K_RETURN, 160: pg.K_RETURN, 62: pg.K_SPACE,
    67: pg.K_BACKSPACE, 61: pg.K_TAB, 122: pg.K_HOME, 123: pg.K_END,
    111: LEAVE, 4: LEAVE,
    **{29 + n: ord("a") + n for n in range(26)},
    **{7 + n: ord("0") + n for n in range(10)},
    **{131 + n: pg.K_F1 + n for n in range(12)}}

# The games where two people face each other use a dot for each action.
_DUEL = {3003: (pg.K_z, 0), 3006: (pg.K_x, 0), 3004: (pg.K_c, 0)}
# In play, some keys fit the braille keyboard better than the PC's.
IN_PLAY = {
    "led-boxing": {**_DUEL, 3001: (pg.K_v, 0)},
    "led-fencing": {**_DUEL, 3002: (pg.K_q, 0), 3005: (pg.K_w, 0)},
    "led-hockey": {3001: (pg.K_q, 0), 3003: (pg.K_x, 0), 3006: (pg.K_p, 0)},
    "led-karate": {**_DUEL, 3001: (pg.K_v, 0), 3002: (pg.K_q, 0),
                   3005: (pg.K_e, 0)},
    "led-soccer": {3003: (pg.K_x, 0), 3006: (pg.K_p, 0)},
    "led-street-fighting": _DUEL, "led-wrestling": _DUEL,
    "led-football": {3001: (pg.K_UP, SHIFT), 3004: (pg.K_DOWN, SHIFT),
                     3018: (pg.K_s, 0), 3008: (pg.K_s, 0),
                     _CHORD + _dots("12"): (pg.K_F2, 0)},
    "led-gravity": {3002: (pg.K_a, 0), 3001: (pg.K_s, 0),
                    3004: (pg.K_d, 0), 3005: (pg.K_f, 0)},
    "led-tank-battle": {3003: (pg.K_z, 0), 3006: (pg.K_x, 0)},
    "led-word-arcade": {_WITH_SPACE + _dots("124"): (pg.K_F3, 0)},
    "led-golf": {_CHORD + _dots("2345"): (pg.K_TAB, 0)}}

# Keys that are held. If the device cannot tell when such a key is let go,
# the first press holds it and the next one lets go.
HOLDS = {
    "led-auto-race": (pg.K_UP, pg.K_DOWN), "led-baseball": (pg.K_RIGHT,),
    "led-basketball": (pg.K_SPACE,), "led-bowling": (pg.K_SPACE,),
    "led-golf": (pg.K_SPACE,), "led-sub-chase": (pg.K_SPACE,),
    "led-hockey": (pg.K_SPACE,), "led-soccer": (pg.K_SPACE,),
    "led-ski-slalom": (pg.K_UP, pg.K_DOWN)}
TAP = 0.06                     # seconds that a tap lasts
# A guard ends by itself, so without a release it stays up for its full time,
# or until the next press.
GUARDS = {folder: pg.K_x for folder in (
    "led-boxing", "led-fencing", "led-karate", "led-street-fighting")}
GUARD_TAP = 1.3

# What is played: an extended game (or one with only one kind), an original,
# or an original with two boxers at one keyboard. A menu is False.
EXTENDED, ORIGINAL, TWO = "extended", "original", "two boxers"
# In an original. Most need only arrows, Space and letters.
IN_ORIGINAL = {
    "led-bowling": {3003: (pg.K_a, 0), 3006: (pg.K_d, 0)},      # tilt
    "led-boxing": {3006: (pg.K_x, 0)},
    "led-codebreaker": {_CHORD + _dots("14"): (pg.K_DELETE, 0)},
    # Shift with an arrow fires that way. See Runner.press.
    "led-tank-battle": {
        3001: (pg.K_UP, SHIFT), 3004: (pg.K_DOWN, SHIFT),
        3003: (pg.K_LEFT, SHIFT), 3006: (pg.K_RIGHT, SHIFT)},
    "led-word-arcade": IN_PLAY["led-word-arcade"]}
# Player 1 has the arrows, Select and dot 8. Player 2 has the dots. The
# letters ask, as in the game for one.
TWO_BOXERS = {
    3018: (pg.K_PERIOD, 0), 3008: (pg.K_COMMA, 0),
    3001: (pg.K_w, 0), 3004: (pg.K_s, 0), 3003: (pg.K_a, 0),
    3006: (pg.K_d, 0), 3002: (pg.K_f, 0), 3005: (pg.K_g, 0),
    **{_CHORD + _dots(dots): (ord(digit), 0) for dots, digit in zip(
        ("234", "123", "1234", "2345"), "1234")}}       # S, L, P and T
HANDS = ({pg.K_UP, pg.K_DOWN, pg.K_LEFT, pg.K_RIGHT, pg.K_PERIOD,
          pg.K_COMMA},
         {pg.K_w, pg.K_s, pg.K_a, pg.K_d, pg.K_f, pg.K_g})
HOLDS_IN_ORIGINAL = {"led-golf": (pg.K_SPACE,)}


def key_map(folder: str, playing) -> dict:
    """The keys that are special in what is played now."""
    if playing == TWO:
        return TWO_BOXERS
    if playing == ORIGINAL:
        return IN_ORIGINAL.get(folder, {})
    return IN_PLAY.get(folder, {}) if playing else {}


def guards(folder: str, playing, key: int) -> tuple:
    """The guards that a press of this key ends."""
    if playing == TWO:                   # not the other player's
        return tuple(block for block, hand in zip(
            (pg.K_COMMA, pg.K_g), HANDS) if key in hand)
    return (GUARDS[folder],) if playing and folder in GUARDS else ()


def translate(code: int, folder: str, playing) -> tuple[int, int]:
    """(the PC key, shift or control), or (0, 0) for a key without a use."""
    if code in key_map(folder, playing):
        return key_map(folder, playing)[code]
    if code in SPECIAL:
        return SPECIAL[code]
    if code in DOT:
        dots, mods = _dots(DOT[code]), 0
    elif _WITH_SPACE < code < _WITH_SPACE + 64:
        dots, mods = code - _WITH_SPACE, CTRL
    else:
        dots, mods = code - _CHORD, 0
    return LETTERS.get(dots) or DIGITS.get(dots, 0), mods


class Presses:
    """Turns the device's key events into presses and releases.

    Yields (key, mods, whether it goes down). Holding a key never presses it
    again. The SDK does not say if a braille key comes as down and up or as
    one chord, so both work.
    """

    def __init__(self, folder: str):
        self.folder = folder
        self.down: dict[int, tuple] = {}     # code: what it was pressed as
        self.has_down: set[int] = set()      # codes that tell down from up
        self.taps: list[list] = []           # [seconds left, key, mods]
        self.latched: tuple | None = None
        # Does the key that just went down start something that is held?
        self.holding = lambda: True

    def event(self, code: int, action: int, playing, mods: int = 0):
        braille = code >= 3000
        key, own = (translate(code, self.folder, playing) if braille
                    else (KEYBOARD.get(code, 0), mods))
        if action == DOWN:
            self.has_down.add(code)
            if key and code not in self.down:
                self.down[code] = key, own
                yield key, own, True
        elif action == UP and code in self.has_down:
            if code in self.down:
                yield *self.down.pop(code), False
        elif action in (UP, CHORD) and code not in self.down and key and (
                action == CHORD or code not in self.has_down):
            if action == CHORD:          # its release is not another press
                self.has_down.add(code)
            yield from self.tap(key, own, playing)

    def tap(self, key: int, mods: int, playing):
        ends = guards(self.folder, playing, key)
        for old in [tap for tap in self.taps if tap[1] in ends]:
            self.taps.remove(old)
            yield old[1], old[2], False
        before, self.latched = self.latched, None
        if before:
            yield *before, False
            if before[0] == key:
                return
        yield key, mods, True
        holds = HOLDS_IN_ORIGINAL if playing == ORIGINAL else HOLDS
        if playing and key in holds.get(self.folder, ()) and self.holding():
            self.latched = key, mods
        else:
            self.taps.append([GUARD_TAP if key in ends else TAP, key, mods])

    def update(self, seconds: float):
        for tap in list(self.taps):
            tap[0] -= seconds
            if tap[0] <= 0:
                self.taps.remove(tap)
                yield tap[1], tap[2], False

    def forget(self) -> None:
        self.down.clear()
        self.taps.clear()
        self.latched = None
