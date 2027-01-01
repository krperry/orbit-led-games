"""LED Peg Jump, for blind and sighted players. Run: uv run main.py"""
import extended
import shell
from boards import SHAPES
from extended import (CORNERS, HINTS, HOLE, LIMIT, RECTANGLE, SIZE, UNDO,
                      PlayBoard)
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import CLOCK, OPTIONS, PlayPegs
from picture import Board
from players import PlayApp, pages, topics
from shell import VOLUMES

BOARDS = (RECTANGLE, *SHAPES)
HELPED = ("Triangle", "Plus", RECTANGLE)     # for practice


class App(PlayApp):
    NAME = "LED Peg Jump"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayPegs, {}),
        **{name: (PlayBoard, {"shape": name}) for name in BOARDS},
        **{f"{name} with help": (PlayBoard, {"shape": name, "help_": True})
           for name in HELPED}}
    GAMES = {ORIGINAL: (THE_ORIGINAL,), EXTENDED: BOARDS}
    GAME_OPTIONS = {
        ORIGINAL: [CLOCK],
        EXTENDED: [SIZE, CORNERS, LIMIT, HOLE, UNDO, HINTS, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **OPTIONS, **extended.OPTIONS,
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, tuple(f"{name} with help" for name in HELPED))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Grandstand's "
                  "Electronic Solitaire, made again from its manual, and has "
                  "many other boards too. It is fan-made and is not "
                  "connected with its makers. The source code is at "
                  "github.com/krperry/led-peg-jump."]}
    RECORDS = {"pegs": "The original: solved in {} on the clock",
               **extended.records()}
    TRIES = ("Rectangle", "Plus", "Triangle", THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
