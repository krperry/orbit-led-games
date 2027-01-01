"""LED Brick Bounce, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import (BALLS, MOVES, ORIGINAL_OPTIONS, SKILL, TEMPO,
                      PlayBlast, PlayButton)
from picture import Board
from players import PlayApp, pages, topics
from shell import VOLUMES

NEW = tables.PlayBounce
BUTTON, GUESS = "One button", "Where will it land"


class App(PlayApp):
    NAME = "LED Brick Bounce"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayBlast, {}),
        BUTTON: (PlayButton, {}),
        "Stages": (NEW, {}),
        "Moving wall": (NEW, {"kind": "moving"}),
        "Endless": (NEW, {"kind": "endless"}),
        "Two balls": (NEW, {"kind": "two"}),
        "Catch": (NEW, {"kind": "catch"}),
        GUESS: (tables.PlayGuess, {})}
    GAMES = {ORIGINAL: (THE_ORIGINAL, BUTTON),
             EXTENDED: ("Stages", "Moving wall", "Endless", "Two balls")}
    GAME_OPTIONS = {ORIGINAL: [SKILL, BALLS, TEMPO, MOVES],
                    EXTENDED: [*tables.OPTIONS, MOVES, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **ORIGINAL_OPTIONS, **tables.OPTIONS,
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Catch", GUESS))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Blast It by "
                  "Entex of 1980 and Break Up by Tomy of 1979, and has new "
                  "walls too. It is fan-made and is not connected with "
                  "their makers. The source code is at "
                  "github.com/krperry/led-brick-bounce."]}
    RECORDS = {"original": "The original: {} points",
               "button": "One button: {} points",
               "stages": "Stages: {} points",
               "moving": "Moving wall: {} points",
               "endless": "Endless: {} points",
               "two": "Two balls: {} points"}
    TRIES = ("Stages", BUTTON, THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
