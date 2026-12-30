"""LED Hearts, for blind and sighted players. Run: uv run main.py"""
import shell
from gamemenu import DRILLS, EXTENDED, choices
from picture import Board
from players import (LEVEL, LEVEL_OPTION, PACE, PACE_OPTION, PlayApp, pages,
                     topics)
from shell import VOLUMES
from tables import MOVES, OPTIONS, TARGET, PlayHearts

CLASSIC = "classic"


class App(PlayApp):
    NAME = "LED Hearts"
    VERSION = "1.0.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        "Hearts": (PlayHearts, {}),
        "Omnibus hearts": (PlayHearts, {"jack": True}),
        "Hearts, two players": (PlayHearts, {"two": True}),
        "Hearts with advice": (PlayHearts, {"advice": True})}
    GAMES = {CLASSIC: ("Hearts",),
             EXTENDED: ("Omnibus hearts", "Hearts, two players")}
    GAME_OPTIONS = {CLASSIC: [LEVEL, PACE, DRILLS],
                    EXTENDED: [LEVEL, PACE, TARGET, MOVES, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **LEVEL_OPTION, **PACE_OPTION, **OPTIONS,
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Hearts with advice",))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It is the card game Hearts "
                  "with cards of light, as an old handheld could have had "
                  "it. The source code is at github.com/krperry/led-hearts."
                  ]}
    RECORDS = {"hearts": "Hearts: won with {} points"}
    TRIES = ("Omnibus hearts", "Hearts")


if __name__ == "__main__":
    shell.main(App)
