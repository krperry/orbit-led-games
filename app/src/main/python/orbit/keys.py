"""Turns the Orbit Speak's keys into the PC keys that the games know."""
import pygame as pg

DOWN, UP, REPEAT, CHORD, LONG = range(5)       # the SDK's key actions
# What an Orbit Speak sends, as recorded on one: Select and the arrows tell
# DOWN and UP. Space and the dots tell only UP, after a short press. A long
# press tells LONG and then REPEAT every 0.8 seconds, and nothing at its end.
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
# Three signs of computer braille.
SIGNS = {_dots("36"): ord("-"), _dots("46"): ord("."), _dots("34"): ord("/")}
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
    3398: (pg.K_PAGEUP, 0), 3440: (pg.K_PAGEDOWN, 0),  # Space with 23 or 56
    3417: (pg.K_DELETE, 0), 3422: (pg.K_TAB, 0),       # Space with D or T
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
# The dots at the corners of the cell are steps to the corners.
_CORNERS = {3001: (pg.K_HOME, 0), 3004: (pg.K_PAGEUP, 0),
            3003: (pg.K_END, 0), 3006: (pg.K_PAGEDOWN, 0)}
# The same with Space, where a dot alone is a letter.
_JUMPS = {_WITH_SPACE + _dots(dot): _CORNERS[3000 + int(dot)]
          for dot in "1346"}
# There is no way to get a file from the device, so none is saved.
_NO_FILE = {_CHORD + _dots("1346"): (0, 0)}
# In play, some keys fit the braille keyboard better than the PC's.
IN_PLAY = {
    "led-boxing": {**_DUEL, 3001: (pg.K_v, 0)},
    "led-fencing": {**_DUEL, 3002: (pg.K_q, 0), 3005: (pg.K_w, 0)},
    # Shift with Space is a quick tap, which pushes the puck or the ball. Two
    # presses of Space are too slow for that.
    "led-hockey": {3001: (pg.K_q, 0), 3002: (pg.K_SPACE, SHIFT),
                   3003: (pg.K_x, 0), 3006: (pg.K_p, 0)},
    "led-karate": {**_DUEL, 3001: (pg.K_v, 0), 3002: (pg.K_q, 0),
                   3005: (pg.K_e, 0)},
    "led-soccer": {3002: (pg.K_SPACE, SHIFT), 3003: (pg.K_x, 0),
                   3006: (pg.K_p, 0)},
    "led-street-fighting": _DUEL, "led-wrestling": _DUEL,
    "led-football": {3001: (pg.K_UP, SHIFT), 3004: (pg.K_DOWN, SHIFT),
                     3018: (pg.K_s, 0), 3008: (pg.K_s, 0),
                     _CHORD + _dots("12"): (pg.K_F2, 0)},
    "led-gravity": {3002: (pg.K_a, 0), 3001: (pg.K_s, 0),
                    3004: (pg.K_d, 0), 3005: (pg.K_f, 0)},
    "led-tank-battle": {3003: (pg.K_z, 0), 3006: (pg.K_x, 0)},
    "led-word-arcade": {_WITH_SPACE + _dots("124"): (pg.K_F3, 0)},
    "led-golf": {_CHORD + _dots("2345"): (pg.K_TAB, 0)},
    "led-chess": _NO_FILE, "led-checkers": _NO_FILE,
    "led-peg-jump": _JUMPS,
    "led-basketball-advanced": _CORNERS, "led-soccer-advanced": _CORNERS,
    "led-football-advanced": _CORNERS,
    # The shots are the dots that are no letter that asks.
    "led-tennis": {3003: (pg.K_z, 0), 3006: (pg.K_c, 0),
                   3004: (pg.K_x, 0), 3005: (pg.K_v, 0)}}

# Keys that a PC player holds. Space and the dots cannot tell when they are let
# go, so here the first press starts it and the next one stops it. Of the keys
# in one group, only one can be on: a press of another one ends it.
_POWER, _SPEED, _GUARD = (pg.K_SPACE,), (pg.K_UP, pg.K_DOWN), (pg.K_x,)
# The Speak has no long presses. What a PC player holds starts with one press
# here, and ends with the next. An arrow of the same group takes over at once.
_RUN = (pg.K_LEFT, pg.K_RIGHT, pg.K_UP, pg.K_DOWN,
        *(key for key, _ in _CORNERS.values()))
HOLDS = {
    "led-auto-race": (_SPEED,), "led-baseball": ((pg.K_RIGHT,),),
    "led-basketball": (_POWER,), "led-bowling": (_POWER,),
    "led-golf": (_POWER,), "led-sub-chase": (_POWER,),
    "led-hockey": (_POWER,), "led-soccer": (_POWER,),
    "led-basketball-advanced": (_POWER, _RUN),
    "led-soccer-advanced": (_POWER, _RUN), "led-football-advanced": (_RUN,),
    "led-pinball": (_POWER,), "led-lantern": (
        _POWER, (pg.K_f,), (pg.K_LEFT, pg.K_RIGHT), (pg.K_UP, pg.K_DOWN)),
    "led-ski-slalom": (_SPEED,), "led-boxing": (_GUARD,),
    "led-fencing": (_GUARD,), "led-karate": (_GUARD,),
    "led-street-fighting": (_GUARD,)}
TAP = 0.06                     # seconds that a tap lasts

# What is played: an extended game (or one with only one kind), an original,
# or either with two people who play at the same time. A menu is False.
EXTENDED, ORIGINAL, TWO, TWO_EXTENDED = (
    "extended", "original", "two", "two extended")
# In an original. Most need only arrows, Space and letters.
IN_ORIGINAL = {
    "led-bowling": {3003: (pg.K_a, 0), 3006: (pg.K_d, 0)},      # tilt
    "led-boxing": {3006: (pg.K_x, 0)},
    "led-codebreaker": {_CHORD + _dots("14"): (pg.K_DELETE, 0)},
    # Shift with an arrow fires that way. See Runner.press.
    "led-tank-battle": {
        3001: (pg.K_UP, SHIFT), 3004: (pg.K_DOWN, SHIFT),
        3003: (pg.K_LEFT, SHIFT), 3006: (pg.K_RIGHT, SHIFT)},
    "led-basketball-advanced": _CORNERS, "led-soccer-advanced": _CORNERS,
    "led-peg-jump": _JUMPS,
    "led-word-arcade": IN_PLAY["led-word-arcade"]}
# Player 1 has the arrows, Select and dot 8. Player 2 has the dots. The
# letters ask, as in the game for one.
TWO_BOXERS = {
    3018: (pg.K_PERIOD, 0), 3008: (pg.K_COMMA, 0),
    3001: (pg.K_w, 0), 3004: (pg.K_s, 0), 3003: (pg.K_a, 0),
    3006: (pg.K_d, 0), 3002: (pg.K_f, 0), 3005: (pg.K_g, 0),
    **{_CHORD + _dots(dots): (ord(digit), 0) for dots, digit in zip(
        ("234", "123", "1234", "2345"), "1234")}}       # S, L, P and T
# Whoever defends runs with the dots at the corners, as in Tank Battle.
_DEFENDER = {3001: (pg.K_w, 0), 3004: (pg.K_s, 0), 3003: (pg.K_a, 0),
             3006: (pg.K_d, 0), 3002: (pg.K_f, 0), 3005: (pg.K_q, 0)}
FAR_ARROWS = (pg.K_w, pg.K_a, pg.K_s, pg.K_d)
# The games, besides Boxing, where two play at the same time.
TWO_AT_ONCE = ("led-tennis", "led-basketball-advanced",
               "led-soccer-advanced", "led-football-advanced")
KEYS_OF_TWO = {
    "led-boxing": TWO_BOXERS,
    # The far side has the left hand, on dots 3, 2 and 1.
    "led-tennis": {3003: (pg.K_a, 0), 3002: (pg.K_x, 0), 3001: (pg.K_d, 0)}}
KEYS_OF_TWO_EXTENDED = {
    "led-tennis": {3003: (pg.K_a, 0), 3001: (pg.K_d, 0), 3002: (pg.K_f, 0),
                   3004: (pg.K_r, 0)},
    "led-basketball-advanced": _DEFENDER, "led-soccer-advanced": _DEFENDER,
    # There dot 2 is still the 1 that chooses a run.
    "led-football-advanced": {code: key for code, key in _DEFENDER.items()
                              if code not in (3002, 3005)}}
HOLDS_IN_ORIGINAL = {"led-pinball": (_POWER,), "led-golf": (_POWER,),
                     "led-boxing": (_GUARD,)}
HOLDS_OF_TWO = ((pg.K_COMMA,), (pg.K_g,))        # each boxer has a block


def hold_group(folder: str, playing, key: int) -> tuple:
    """The keys that this one takes turns with, or () if it is no hold."""
    groups = (HOLDS_OF_TWO if playing == TWO and folder == "led-boxing" else
              (*HOLDS.get(folder, ()), FAR_ARROWS)
              if playing == TWO_EXTENDED and folder != "led-tennis" else
              HOLDS_IN_ORIGINAL.get(folder, ()) if playing == ORIGINAL else
              HOLDS.get(folder, ()) if playing else ())
    return next((group for group in groups if key in group), ())


def key_map(folder: str, playing) -> dict:
    """The keys that are special in what is played now."""
    if playing == TWO:
        return KEYS_OF_TWO.get(folder, {})
    if playing == TWO_EXTENDED:
        return KEYS_OF_TWO_EXTENDED.get(folder, {})
    if playing == ORIGINAL:
        return IN_ORIGINAL.get(folder, {})
    return IN_PLAY.get(folder, {}) if playing else {}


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
    return (LETTERS.get(dots) or DIGITS.get(dots) or SIGNS.get(dots, 0)), mods


class Presses:
    """Turns the device's key events into presses and releases.

    Yields (key, mods, whether it goes down). A key that a PC player holds is
    on after one press and off after the next. A PC keyboard still holds.
    """

    def __init__(self, folder: str):
        self.folder = folder
        self.down: dict[int, tuple] = {}     # code: what it was pressed as
        self.has_down: set[int] = set()      # codes that tell down from up
        self.taps: list[list] = []           # [seconds left, key, mods]
        self.on: dict[int, int] = {}         # key: mods, of what is held
        # Is the game still doing what this key started? It may end alone.
        self.active = lambda key: True

    def event(self, code: int, action: int, playing, mods: int = 0):
        braille = code >= 3000
        key, own = (translate(code, self.folder, playing) if braille
                    else (KEYBOARD.get(code, 0), mods))
        group = () if not braille or own & SHIFT else hold_group(
            self.folder, playing, key)
        if action == DOWN:
            self.has_down.add(code)
            if key and code not in self.down:
                self.down[code] = () if group else (key, own)
                if group:
                    yield from self.toggle(key, own, group)
                else:
                    yield key, own, True
        elif action == UP and code in self.has_down:
            if self.down.get(code):
                yield *self.down[code], False
            self.down.pop(code, None)
        elif action in (UP, CHORD, LONG) and code not in self.down and key \
                and (action != UP or code not in self.has_down):
            if action == CHORD:          # its release is not another press
                self.has_down.add(code)
            if group:
                yield from self.toggle(key, own, group)
            else:
                yield key, own, True
                self.taps.append([TAP, key, own])

    def toggle(self, key: int, mods: int, group: tuple):
        """The first press starts it, and the next one stops it."""
        was_on = key in self.on and self.active(key)
        for other in [other for other in self.on if other in group]:
            yield other, self.on.pop(other), False
        if was_on:
            return
        yield key, mods, True
        if self.active(key):
            self.on[key] = mods
        else:                            # it did something else, or nothing
            self.taps.append([TAP, key, mods])

    def update(self, seconds: float):
        for tap in list(self.taps):
            tap[0] -= seconds
            if tap[0] <= 0:
                self.taps.remove(tap)
                yield tap[1], tap[2], False
        for key in [key for key in self.on if not self.active(key)]:
            yield key, self.on.pop(key), False       # the game ended it

    def forget(self) -> None:
        self.down.clear()
        self.taps.clear()
        self.on.clear()
