"""LED Checkers, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import NAMING, NUMBERS, ROWS, STRENGTH, PlayOriginal
from picture import Board
from players import PACE, PACE_OPTION, PlayApp, pages, topics
from rules import INTERNATIONAL
from shell import VOLUMES

NEW = tables.PlayModern
PRACTICE = ("Find the shot", "Long jumps", "Long jumps in draughts",
            "Find the number")


class App(PlayApp):
    NAME = "LED Checkers"
    VERSION = "1.0.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayOriginal, {}),
        "Checkers": (NEW, {}),
        "Checkers for two": (NEW, {"people": 2}),
        "Checkers on a chess grid": (tables.PlayGrid, {}),
        "International draughts": (NEW, {"rules": INTERNATIONAL}),
        "Draughts for two": (NEW, {"people": 2, "rules": INTERNATIONAL}),
        "Find the shot": (tables.PlayShots, {}),
        "Long jumps": (tables.PlayJumps, {}),
        "Long jumps in draughts": (tables.PlayJumps,
                                   {"rules": INTERNATIONAL}),
        "Find the number": (tables.PlayNumbers, {})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,),
             EXTENDED: ("Checkers", "Checkers for two",
                        "Checkers on a chess grid",
                        "International draughts", "Draughts for two")}
    GAME_OPTIONS = {ORIGINAL: [STRENGTH, NAMING, PACE],
                    EXTENDED: [*tables.OPTIONS, NAMING, PACE, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **PACE_OPTION, **tables.OPTIONS,
        STRENGTH: (tuple("12"), "1"), NAMING: ((NUMBERS, ROWS), NUMBERS),
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, PRACTICE)
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Fidelity's "
                  "Checker Challenger of 1978, and has more levels, draughts "
                  "on 100 squares and practice too. It is fan-made and is "
                  "not connected with its makers. The source code is at "
                  "github.com/krperry/led-checkers."]}
    RECORDS = {"original": "The original: won at level {}",
               "checkers": "Checkers: won at level {}",
               "draughts": "Draughts: won at level {}"}
    TRIES = ("Checkers", "Find the shot", THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
