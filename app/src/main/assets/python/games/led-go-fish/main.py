"""LED Go Fish, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import PlayGoDraw
from picture import Board
from players import (LEVEL, LEVEL_OPTION, PACE, PACE_OPTION, PlayApp, pages,
                     topics)
from shell import VOLUMES

FISH = tables.PlayFish


class App(PlayApp):
    NAME = "LED Go Fish"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayGoDraw, {}),
        "Go Fish": (FISH, {}),
        "Go Fish, two players": (FISH, {"two": True}),
        "Go Fish with the notebook": (FISH, {"notebook": True}),
        "Who asked?": (tables.PlayMemory, {})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,),
             EXTENDED: ("Go Fish", "Go Fish, two players")}
    GAME_OPTIONS = {ORIGINAL: [PACE],
                    EXTENDED: [LEVEL, PACE, *tables.OPTIONS, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **LEVEL_OPTION, **PACE_OPTION, **tables.OPTIONS,
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Go Fish with the notebook", "Who asked?"))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Go Draw on "
                  "Mattel's Computer Gin of 1979, made again from its "
                  "manual, and has Go Fish for up to four players too. It "
                  "is fan-made and is not connected with its makers. The "
                  "source code is at github.com/krperry/led-go-fish."]}
    RECORDS = {
        "original": "The original: won with {} sets",
        "fish": "Go Fish: won with {} books",
        "short": "Go Fish with 28 cards: won with {} books"}
    TRIES = ("Who asked?", "Go Fish", THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
