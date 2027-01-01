"""LED Memory Match, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from gamemenu import DRILLS, EXTENDED, ORIGINAL, choices
from handheld import (KINDS, SKILL, TELL, TELL_OPTION, TWO,
                      PlayPairMatch)
from picture import Board
from players import (LEVEL, LEVEL_OPTION, PACE, PACE_OPTION, PlayApp, pages,
                     topics)
from shell import VOLUMES

MEMORY = tables.PlayMemory


class App(PlayApp):
    NAME = "LED Memory Match"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        **{name: (PlayPairMatch, {"kind": kind})
           for name, kind in KINDS.items()},
        "Memory": (MEMORY, {}),
        "Time challenge": (MEMORY, {"seconds": 120}),
        "Together": (MEMORY, {"together": True}),
        "Daily puzzle": (MEMORY, {"daily": True}),
        "Hear them first": (MEMORY, {"practice": True})}
    GAMES = {ORIGINAL: tuple(KINDS),
             EXTENDED: ("Memory", "Time challenge", "Together",
                        "Daily puzzle")}
    GAME_OPTIONS = {
        ORIGINAL: [TWO, SKILL, TELL],
        EXTENDED: [*tables.OPTIONS, LEVEL, PACE, TELL, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **LEVEL_OPTION, **PACE_OPTION, **tables.OPTIONS,
        TWO: (("1", "2"), "1"), SKILL: (("1", "2", "3"), "1"),
        **TELL_OPTION,
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Hear them first",))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Bandai's Pair "
                  "Match of 1984, made again from its manual, and has other "
                  "games of pairs too. It is fan-made and is not connected "
                  "with its makers. The source code is at "
                  "github.com/krperry/led-memory-match."]}
    RECORDS = {
        "original": "The original: won with {} panels",
        "moves16": "Memory, 16 panels: {} moves",
        "moves24": "Memory, 24 panels: {} moves",
        "moves36": "Memory, 36 panels: {} moves",
        "daily": "Daily puzzle: {} moves",
        "time": "Time challenge: {} seconds left"}
    TRIES = ("Hear them first", "Memory", "Time challenge", "Pair Matching")


if __name__ == "__main__":
    shell.main(App)
