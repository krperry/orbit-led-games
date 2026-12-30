"""LED Crazy Eights, for blind and sighted players. Run: uv run main.py"""
import shell
from gamemenu import DRILLS, EXTENDED, choices
from picture import Board
from players import (LEVEL, LEVEL_OPTION, PACE, PACE_OPTION, PlayApp, pages,
                     topics)
from shell import VOLUMES
from tables import (DRAWING, MANY, OPPONENTS, OPTIONS, TARGET, PlayActions,
                    PlayEights, PlayFits)

CLASSIC = "classic"


class App(PlayApp):
    NAME = "LED Crazy Eights"
    VERSION = "1.0.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        "Crazy Eights": (PlayEights, {}),
        "Eights by your rules": (PlayEights, {}),
        "Eights, two players": (PlayEights, {"two": True}),
        "Busy Eights": (PlayActions, {}),
        "Which cards fit": (PlayFits, {})}
    GAMES = {CLASSIC: ("Crazy Eights",),
             EXTENDED: ("Eights by your rules", "Eights, two players",
                        "Busy Eights")}
    GAME_OPTIONS = {CLASSIC: [LEVEL, PACE, OPPONENTS, DRILLS],
                    EXTENDED: [LEVEL, PACE, MANY, TARGET, DRAWING, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **LEVEL_OPTION, **PACE_OPTION, **OPTIONS,
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Which cards fit",))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It is the card game Crazy "
                  "Eights with cards of light, as an old handheld could have "
                  "had it. The source code is at "
                  "github.com/krperry/led-crazy-eights."]}
    RECORDS = {"eights": "Crazy Eights: won with {} points"}
    TRIES = ("Which cards fit", "Busy Eights", "Crazy Eights")


if __name__ == "__main__":
    shell.main(App)
