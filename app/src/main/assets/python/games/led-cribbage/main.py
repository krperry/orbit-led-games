"""LED Cribbage, for blind and sighted players. Run: uv run main.py"""
import shell
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import PlayChallenger
from picture import Board
from players import (LEVEL, LEVEL_OPTION, PACE, PACE_OPTION, PlayApp, pages,
                     topics)
from shell import VOLUMES
from tables import (COUNTING, LENGTH, OPTIONS, PlayCribbage, PlayPegs,
                    PlayQuiz)


class App(PlayApp):
    NAME = "LED Cribbage"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayChallenger, {}),
        "Cribbage": (PlayCribbage, {}),
        "Short game to 61": (PlayCribbage, {"target": 61}),
        "Cribbage, two players": (PlayCribbage, {"two": True}),
        "Count the hand": (PlayQuiz, {}),
        "Find the best card": (PlayPegs, {})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,),
             EXTENDED: ("Cribbage", "Short game to 61",
                        "Cribbage, two players")}
    GAME_OPTIONS = {ORIGINAL: [LEVEL, PACE, COUNTING],
                    EXTENDED: [LEVEL, PACE, LENGTH, COUNTING, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **LEVEL_OPTION, **PACE_OPTION, **OPTIONS,
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Count the hand", "Find the best card"))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays six-card cribbage on "
                  "a machine that looks like Fidelity's Gin and Cribbage "
                  "Challenger, and at a table with a peg board. It is "
                  "fan-made and is not connected with its makers. The source "
                  "code is at github.com/krperry/led-cribbage."]}
    RECORDS = {
        "original": "The original: won by {} points",
        "table": "Cribbage at a table: won by {} points"}
    TRIES = ("Find the best card", "Count the hand", "Cribbage",
             "Cribbage, two players", THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
