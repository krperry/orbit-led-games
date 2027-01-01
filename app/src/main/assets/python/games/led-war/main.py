"""LED War, for blind and sighted players. Run: uv run main.py"""
import shell
from gamemenu import DRILLS, EXTENDED, choices
from picture import Board
from players import (LEVEL, LEVEL_OPTION, PACE, PACE_OPTION, PlayApp, pages,
                     topics)
from shell import VOLUMES
from tables import (DECK, DOWN, LIMIT, OPTIONS, PLAYERS, PlayEar, PlayWar,
                    PlayWits)

CLASSIC = "classic"


class App(PlayApp):
    NAME = "LED War"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        "War": (PlayWar, {}),
        "War by your rules": (PlayWar, {}),
        "War of Wits": (PlayWits, {}),
        "Which card is higher?": (PlayEar, {})}
    GAMES = {CLASSIC: ("War",),
             EXTENDED: ("War by your rules", "War of Wits")}
    GAME_OPTIONS = {CLASSIC: [PACE, DRILLS],
                    EXTENDED: [LEVEL, PACE, PLAYERS, DOWN, DECK, LIMIT,
                               DRILLS]}
    OPTIONS = {
        **choices(GAMES), **LEVEL_OPTION, **PACE_OPTION, **OPTIONS,
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Which card is higher?",))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It is the card game War with "
                  "cards of light, as an old handheld could have had it. "
                  "The source code is at github.com/krperry/led-war."]}
    RECORDS = {"war": "War: won after {} battles",
               "wits": "War of Wits: won with {} points"}
    TRIES = ("Which card is higher?", "War of Wits", "War")


if __name__ == "__main__":
    shell.main(App)
