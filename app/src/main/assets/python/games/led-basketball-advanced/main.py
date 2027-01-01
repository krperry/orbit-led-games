"""LED Basketball Advanced, for blind and sighted players.

Run: uv run main.py
"""
import shell
from classic import SPEEDS
from fields import PEOPLE, PEOPLE_OPTION
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import SPEED, PlayOriginal
from picture import Board
from players import LEVEL, PlayApp, pages, topics
from plays import COUNT, LENGTH, OPTIONS, PlayAdvanced
from shell import VOLUMES


class App(PlayApp):
    NAME = "LED Basketball Advanced"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "me": "Your volume",
                "guide": "Guide volume"}
    VOLUME_LINES = ("Game volume", "Your volume", "Guide volume")
    PLAYS = {
        THE_ORIGINAL: (PlayOriginal, {}),
        "Full game": (PlayAdvanced, {"kind": "game"}),
        "First to 21": (PlayAdvanced, {"kind": "race"}),
        "Shooting practice": (PlayAdvanced, {"kind": "shooting"}),
        "Passing practice": (PlayAdvanced, {"kind": "passing"}),
        "Team play": (PlayAdvanced, {"kind": "screens"})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,),
             EXTENDED: ("Full game", "First to 21")}
    GAME_OPTIONS = {ORIGINAL: [PEOPLE, SPEED],
                    EXTENDED: [PEOPLE, LEVEL, COUNT, LENGTH, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **PEOPLE_OPTION, **OPTIONS,
        SPEED: (tuple(SPEEDS), "high school"),
        "Game volume": (VOLUMES, "80"), "Your volume": (VOLUMES, "80"),
        "Guide volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Shooting practice", "Passing practice",
                          "Team play"))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Mattel's "
                  "Basketball 2 of 1979, made again from its manual, its "
                  "patent and videos of it, and has new games with a "
                  "team-mate who runs free. It is fan-made and is not "
                  "connected with its makers. The source code is at "
                  "github.com/krperry/led-basketball-advanced."]}
    RECORDS = {"original": "The original: won by {} points",
               "game": "Full game: won by {} points",
               "race": "First to 21: won by {} points",
               "passing": "Passing practice: {} passes in a row"}
    TRIES = (THE_ORIGINAL, "Full game")


if __name__ == "__main__":
    shell.main(App)
