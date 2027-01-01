"""Turns the Orbit Speak's keys into the PC keys that the games know."""
import pygame as pg

DOWN, UP, REPEAT, CHORD, LONG = range(5)       # the SDK's key actions
# What an Orbit Speak sends, as recorded on one: Select and the arrows tell
# DOWN and UP. Space and the dots tell only UP, after a short press. A long
# press tells LONG and then REPEAT every 0.8 seconds, and nothing at its end.
LEAVE = -1                     # Space with Z, or Space with dots 1 5
# F3 and F4 ask, and Space presses a button of Merlin. Runner.press turns these
# into a key of the game.
WHERE, NEXT, BUTTON = -2, -3, -4

# The SDK numbers a chord 3200 plus 1, 2, 4, 8, 16, 32 for dots 1 to 6. With
# the Space bar it is 3392 plus those. A dot alone is 3001 to 3006.
_CHORD, _WITH_SPACE = 3200, 3392
# While an arrow is down, another key sends one code for both: 3200, plus this
# for the arrow, plus the other key. Measured on a Speak. A dot sends it when
# it is let go (CHORD) or after a while (LONG), and Select at once (DOWN).
# Left Arrow with Select also goes to the Home screen: the Speak does that.
SELECT = 3018
_ARROWS = {3014: 512, 3015: 448, 3016: 256, 3017: 224}
_BESIDE = {**{1 << n: 3001 + n for n in range(6)},
           64: 3007, 128: 3008, 192: 3009, 96: SELECT}
AFTER = 1.0                    # seconds until a key of a pair is a new press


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
    3411: (pg.K_F1, 0),                                # Space with H
    # The Speak keeps F1 and F2 for the volume, and tells no app of them.
    3012: (pg.K_F3, 0), 3013: (pg.K_F4, 0),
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
    111: LEAVE, 4: LEAVE, 68: pg.K_BACKQUOTE, 112: pg.K_DELETE,
    92: pg.K_PAGEUP, 93: pg.K_PAGEDOWN, 55: pg.K_COMMA, 56: pg.K_PERIOD,
    69: pg.K_MINUS, 70: pg.K_EQUALS, 76: pg.K_SLASH, 59: pg.K_LSHIFT,
    60: pg.K_RSHIFT, 113: pg.K_LCTRL, 114: pg.K_RCTRL,
    154: pg.K_SLASH, 156: pg.K_KP_MINUS, 157: pg.K_KP_PLUS,
    158: pg.K_KP_PERIOD, 161: pg.K_KP_EQUALS,
    **{144 + n: getattr(pg, f"K_KP{n}") for n in range(10)},
    **{29 + n: ord("a") + n for n in range(26)},
    **{7 + n: ord("0") + n for n in range(10)},
    **{131 + n: pg.K_F1 + n for n in range(12)}}


def _keys(**dots) -> dict:
    """_keys(d25="t"): dot 2 alone and dot 5 alone are both T."""
    return {3000 + int(dot): (ord(letter), 0)
            for name, letter in dots.items() for dot in name[1:]}


# The games where two people face each other use a dot for each action.
_DUEL = {3003: (pg.K_z, 0), 3006: (pg.K_x, 0), 3004: (pg.K_c, 0)}
# The dots at the corners of the cell are steps to the corners.
_CORNERS = {3001: (pg.K_HOME, 0), 3004: (pg.K_PAGEUP, 0),
            3003: (pg.K_END, 0), 3006: (pg.K_PAGEDOWN, 0)}
# The same with Space, where a dot alone is a letter.
_JUMPS = {_WITH_SPACE + _dots(dot): _CORNERS[3000 + int(dot)]
          for dot in "1346"}
# In the games with a team, a middle finger passes, and so does Select while
# you have the ball (see MOMENTS). Dot 8 is the next team-mate.
_PASS = {**_CORNERS, **_keys(d25="t")}
_MATE = {3008: (pg.K_TAB, 0)}
_FLIPPERS = {**{3000 + n: (pg.K_LEFT, 0) for n in (1, 2, 3)},
             **{3000 + n: (pg.K_RIGHT, 0) for n in (4, 5, 6)}}
# There is no way to get a file from the device, so none is saved.
_NO_FILE = {_CHORD + _dots("1346"): (0, 0)}
# In play, some keys fit the braille keyboard better than the PC's.
IN_PLAY = {
    "led-boxing": {**_DUEL, 3001: (pg.K_v, 0)},
    "led-fencing": {**_DUEL, 3002: (pg.K_q, 0), 3005: (pg.K_w, 0)},
    # Shift with Space is a quick tap, which pushes the puck or the ball. Two
    # presses of Space are too slow for that.
    "led-hockey": {3001: (pg.K_q, 0), 3002: (pg.K_SPACE, SHIFT),
                   3005: (pg.K_b, 0),
                   3003: (pg.K_x, 0), 3006: (pg.K_p, 0)},
    "led-karate": {**_DUEL, 3001: (pg.K_v, 0), 3002: (pg.K_q, 0),
                   3005: (pg.K_e, 0)},
    "led-soccer": {3002: (pg.K_SPACE, SHIFT), 3003: (pg.K_x, 0),
                   3006: (pg.K_p, 0)},
    "led-street-fighting": _DUEL, "led-wrestling": _DUEL,
    "led-football": {3001: (pg.K_UP, SHIFT), 3004: (pg.K_DOWN, SHIFT),
                     3018: (pg.K_s, 0), 3008: (pg.K_s, 0),
                     3007: (pg.K_r, 0),      # the last message again
                     _CHORD + _dots("12"): (pg.K_F2, 0), **_keys(d25="k")},
    "led-gravity": {3002: (pg.K_a, 0), 3001: (pg.K_s, 0),
                    3004: (pg.K_d, 0), 3005: (pg.K_f, 0)},
    "led-tank-battle": {3003: (pg.K_z, 0), 3006: (pg.K_x, 0)},
    "led-word-arcade": {_WITH_SPACE + _dots("124"): (pg.K_F3, 0)},
    "led-golf": {_CHORD + _dots("2345"): (pg.K_TAB, 0)},
    "led-basketball-advanced": {**_PASS, **_MATE, 3012: (pg.K_c, 0)},
    "led-soccer-advanced": {**_PASS, **_MATE},
    "led-football-advanced": {**_CORNERS, **_keys(d2="g", d5="b"),
                              3012: (pg.K_k, 0)},
    "led-basketball": _keys(d25="r"), 
    "led-baseball": {**_keys(d25="t"), 3007: (pg.K_BACKQUOTE, 0)},
    "led-lantern": _keys(d25="f"), "led-sub-chase": _keys(d25="f", d36="t"),
    "led-pinball": _FLIPPERS, "led-maze": _keys(d5="m", d6="h"),
    "led-darts": _keys(d3="b", d4="s", d5="d", d6="t"),
    # These wait for the player. Dots 3 to 6 alone are no letter and no
    # number, so they are free even where the player types.
    "led-chess": {**_NO_FILE, **_keys(d3="u", d6="v")},
    "led-checkers": {**_NO_FILE, **_keys(d3="u", d6="v")},
    "led-reversi": _keys(d3="u", d6="v"),
    "led-peg-jump": {**_JUMPS, **_keys(d3="u", d6="k")},
    "led-blackjack": _keys(d3="p", d4="h", d5="s", d6="d"),
    "led-poker": _keys(d3="f", d4="c", d5="b"),
    "led-gin-rummy": _keys(d3="p", d4="d", d5="u", d6="k"),
    "led-crazy-eights": _keys(d3="p", d4="d"),
    "led-cribbage": _keys(d4="g"),
    "led-solitaire": _keys(d3="u", d4="d", d5="f", d6="w"),
    "led-backgammon": _keys(d3="p", d4="c", d6="x"),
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
    "led-codebreaker": {_CHORD + _dots("14"): (pg.K_DELETE, 0),
                        3006: (pg.K_DELETE, 0)},
    # Shift with an arrow fires that way. See Runner.press.
    "led-tank-battle": {
        3001: (pg.K_UP, SHIFT), 3004: (pg.K_DOWN, SHIFT),
        3003: (pg.K_LEFT, SHIFT), 3006: (pg.K_RIGHT, SHIFT)},
    "led-basketball-advanced": _PASS,
    "led-soccer-advanced": {**_PASS, **_MATE, 3012: (pg.K_v, 0)},
    "led-football-advanced": {**_keys(d25="t"), 3012: (pg.K_k, 0)},
    "led-peg-jump": _JUMPS, "led-pinball": _FLIPPERS,
    "led-blackjack": _keys(d3="p", d4="h", d5="s", d6="x"),
    "led-poker": _keys(d4="a", d5="b"),
    "led-gin-rummy": _keys(d3="m", d4="d", d5="c", d6="k"),
    "led-go-fish": _keys(d4="d", d6="x"), "led-cribbage": _keys(d4="g"),
    "led-backgammon": IN_PLAY["led-backgammon"],
    "led-merlin": {3009: (BUTTON, 0),
                   **_keys(d3="n", d4="m", d5="h", d6="c")},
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
    "led-basketball-advanced": {**_DEFENDER, **_MATE, 3012: (pg.K_c, 0)},
    "led-soccer-advanced": {**_DEFENDER, **_MATE},
    "led-football-advanced": {
        **{code: key for code, key in _DEFENDER.items()
           if code not in (3002, 3005)}, 3012: (pg.K_k, 0)}}
# What changes with the state of the game. "theirs" is when the computer has
# the ball. MOMENTS has the folder and the state, and sometimes also what is
# played, which counts first.
_SELECT_PASSES = {3018: (pg.K_t, 0)}
_REACH = {3002: (pg.K_RETURN, 0), 3005: (pg.K_RETURN, 0)}
_ONE_TO_THREE = _keys(d1="1", d2="2", d3="3")
_BIDDING = _keys(d3="p", d6="x")
MOMENTS = {
    ("led-basketball-advanced", "choose"): _ONE_TO_THREE,
    ("led-basketball-advanced", "live"): _SELECT_PASSES,
    # Two team-mates are all there are, so dot 8 is the same as Select.
    ("led-basketball-advanced", "live", ORIGINAL): {
        **_SELECT_PASSES, 3008: (pg.K_t, 0)},
    ("led-basketball-advanced", "theirs"): _REACH,
    ("led-soccer-advanced", "live"): _SELECT_PASSES,
    ("led-soccer-advanced", "theirs"): _REACH,
    ("led-football-advanced", "huddle"): {**_ONE_TO_THREE, **_MATE},
    ("led-football-advanced", "set", EXTENDED): {**_ONE_TO_THREE, **_MATE},
    ("led-football-advanced", "set", TWO_EXTENDED): _MATE,
    ("led-football-advanced", "live", EXTENDED): _MATE,
    ("led-football-advanced", "live", TWO_EXTENDED): _MATE,
    ("led-pinball", "ready", ORIGINAL): _ONE_TO_THREE,
    ("led-pinball", "moving"): {3018: (pg.K_f, 0)},
    ("led-ski-slalom", "ready"): _keys(d25="p"),
    ("led-bridge", "bid"): _BIDDING,
    # There D is a suit, and not a card to draw.
    ("led-crazy-eights", "name"): {3003: (0, 0), 3004: (0, 0)}}

# What F3 and F4 ask. F3 tells where things are. F4 tells the score, and then
# the other questions, one for each press. Here are where, score and others.
# The first letter that the game knows now counts. In the order original,
# extended, and extended for two people.
_CARDS = ("h", "s", "tl")
_DUELS = (("d", "s", "tg"), ("d", "s", "get"))
ASK = {
    "led-auto-race": (("d", "s", "wg"), ("t", "s", "wvk")),
    "led-backgammon": (("g", "b", "wou"), ("g", "b", "woulv")),
    "led-baseball": (None, ("b", "s", "cgk")),
    "led-basketball": (("b", "s", "tcdwg"), ("b", "s", "tcdwgk")),
    "led-basketball-advanced": (
        ("w", "s", "cdb"), ("", "s", "gwdb"), ("", "v", "glb")),
    "led-blackjack": (("c", "t", "ua"), ("c", "t", "va")),
    "led-bowling": (("p", "s", "wfg"), ("p", "s", "fg")),
    "led-boxing": _DUELS,
    "led-brick-bounce": (("w", "s", "b"),) * 2,
    "led-bridge": (("w", "t", "mibgvl"), ("h", "s", "dtacl")),
    "led-checkers": (("w", "l", "poc"),) * 2,
    "led-chess": (("w", "l", "potk"), ("w", "l", "potki")),
    "led-codebreaker": (("a", "s", "a"), ("a", "s", "cf")),
    "led-crazy-eights": (None, _CARDS),
    "led-cribbage": (("w", "t", "oil"), ("h", "s", "tcl")),
    "led-darts": (("w", "p", "lc"), ("w", "p", "lmh")),
    "led-fencing": (None, _DUELS[1]),
    "led-football": (None, ("s", "c", "")),
    "led-football-advanced": (
        ("", "c", "sd"), ("", "s", "wfd"), ("", "c", "yf")),
    "led-gin-rummy": (("h", "t", "uv"), ("h", "s", "tvl")),
    "led-go-fish": (("h", "s", "t"), ("h", "s", "tnl")),
    "led-golf": (("d", "s", "hlbg"), ("d", "\t", "shlcwbg")),
    "led-gravity": (("w", "s", "t"), ("w", "g", "g")),
    "led-hearts": (None, ("h", "s", "tpl")),
    "led-hockey": (("b", "s", "cdwg"), ("g", "s", "tdwk")),
    "led-karate": (None, ("d", "s", "gt")),
    "led-lantern": (None, ("d", "s", "gwek")),
    "led-maze": (("w", "t", "w"), ("w", "t", "v")),
    "led-memory-match": (("w", "s", "bo"),) * 2,
    "led-merlin": (("l", "s", "l"), ("lg", "s", "ptl")),
    "led-peg-jump": (("l", "m", "ht"), ("l", "m", "ots")),
    "led-pinball": (("w", "s", "t"),) * 2,
    "led-poker": (("c", "s", "tuv"), ("h", "s", "tvl")),
    "led-reversi": (("w", "s", "pot"),) * 2,
    "led-ski-slalom": (("d", "s", "wg"), ("g", "s", "wvk")),
    "led-soccer": (("b", "s", "tcdwg"), ("g", "s", "tdwk")),
    "led-soccer-advanced": (
        ("", "s", "wcdb"), ("g", "s", "wdb"), ("g", "v", "lb")),
    "led-solitaire": (None, ("g", "s", "hl")),
    "led-space-defense": (("d", "s", "wg"), ("d", "e", "s")),
    "led-spades": (None, ("h", "s", "btl")),
    "led-street-fighting": (None, ("d", "s", "gbwet")),
    "led-sub-chase": (("b", "s", "wtg"), ("g", "s", "wead")),
    "led-tank-battle": (("e", "s", "wfg"), ("g", "s", "fdwek")),
    "led-tennis": (("w", "s", "g"),) * 2,
    "led-war": (None, ("th", "s", "tpo")),
    "led-wrestling": (None, ("g", "s", "det"))}
ASKERS = {3012: WHERE, 3013: NEXT}


def asks(folder: str, playing):
    """(the letters for F3, the letters for F4 in turn), or None."""
    if not playing:
        return None
    if playing == TWO and folder == "led-boxing":
        return "2", "134"
    kinds = ASK.get(folder, (None, None))
    found = (kinds[0] if playing in (ORIGINAL, TWO) else
             kinds[2] if playing == TWO_EXTENDED and len(kinds) > 2 else
             kinds[1])
    if not found:
        return None
    where, score, others = found
    return where, score + others.replace(score, "")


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
        return KEYS_OF_TWO.get(folder, IN_ORIGINAL.get(folder, {}))
    if playing == TWO_EXTENDED:
        return KEYS_OF_TWO_EXTENDED.get(folder, {})
    if playing == ORIGINAL:
        return IN_ORIGINAL.get(folder, {})
    return IN_PLAY.get(folder, {}) if playing else {}


def translate(code: int, folder: str, playing, state: str = ""
              ) -> tuple[int, int]:
    """(the PC key, shift or control), or (0, 0) for a key without a use."""
    if playing:
        here = MOMENTS.get((folder, state, playing),
                           MOMENTS.get((folder, state), {}))
        if code in here:
            return here[code]
    if code in key_map(folder, playing):
        return key_map(folder, playing)[code]
    if code in ASKERS:
        found = asks(folder, playing)
        if found:                        # Brain Baffler has its own keys
            return ASKERS[code], 0
    if code in SPECIAL:
        return SPECIAL[code]
    if code in DOT:
        dots, mods = _dots(DOT[code]), 0
    elif _WITH_SPACE < code < _WITH_SPACE + 64:
        dots, mods = code - _WITH_SPACE, CTRL
    else:
        dots, mods = code - _CHORD, 0
    return (LETTERS.get(dots) or DIGITS.get(dots) or SIGNS.get(dots, 0)), mods


def apart(code: int, held: int = 0) -> tuple[int, int]:
    """(the arrow, the other key) of a code for two keys, or (0, 0).

    held is the arrow or Select that is down. Some codes have two meanings,
    such as Left Arrow with dot 6 and Right Arrow with Select.
    """
    if code < _CHORD:
        return 0, 0
    if held in _ARROWS:
        rest = code - _CHORD - _ARROWS[held]
        if rest in _BESIDE:
            return held, _BESIDE[rest]
        return (held, _CHORD + rest) if 0 < rest < 64 else (0, 0)
    if held == SELECT and 0 < code - _CHORD - 96 < 64:
        rest = code - _CHORD - 96
        return SELECT, _BESIDE.get(rest, _CHORD + rest)
    # Both came down together. Down Arrow looks like Space with dot 6 then.
    for arrow in (3015, 3014, 3016):
        rest = code - _CHORD - _ARROWS[arrow]
        if rest == 96 or held != SELECT and 0 < rest < 64:
            return arrow, _BESIDE.get(rest, _CHORD + rest)
    if held == SELECT and code - _CHORD - _ARROWS[3017] == 96:
        return 3017, SELECT
    return 0, 0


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
        self.held = 0                        # the arrow or Select that is down
        self.pair: list = [0, 0.0]           # [what a pair pressed, seconds]
        # Is the game still doing what this key started? It may end alone.
        self.active = lambda key: True
        self.state = lambda: ""          # the state of the game

    def event(self, code: int, action: int, playing, mods: int = 0):
        """One event of the device. This takes two keys at once apart."""
        arrow, other = apart(code, self.held)
        if arrow:
            if action not in (DOWN, CHORD, LONG):
                return
            keys = [each for each in (arrow, other) if each != self.held]
            self.pair = [keys[-1], AFTER]
            for each in keys:
                yield from self.one(each, LONG, playing)
            return
        if code == SELECT or code in _ARROWS:
            if action == DOWN:
                # The Speak does not tell that the other one of a pair went up.
                if self.held not in (0, code) and self.held in self.down:
                    yield from self.one(self.held, UP, playing)
                self.held = code
                if self.pair[0] == code:     # it is still the same press
                    self.pair = [0, 0.0]
                    self.has_down.add(code)
                    self.down[code] = ()
                    return
            elif action == UP and self.held == code:
                self.held = 0
            self.pair = [0, 0.0] if action == UP else self.pair
        yield from self.one(code, action, playing, mods)

    def one(self, code: int, action: int, playing, mods: int = 0):
        braille = code >= 3000
        key, own = (translate(code, self.folder, playing, self.state())
                    if braille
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
        self.pair[1] -= seconds
        if self.pair[1] <= 0:
            self.pair = [0, 0.0]
        for tap in list(self.taps):
            tap[0] -= seconds
            if tap[0] <= 0:
                self.taps.remove(tap)
                yield tap[1], tap[2], False
        for key in [key for key in self.on if not self.active(key)]:
            yield key, self.on.pop(key), False       # the game ended it

    def forget(self) -> None:
        self.held, self.pair = 0, [0, 0.0]
        self.down.clear()
        self.taps.clear()
        self.on.clear()
