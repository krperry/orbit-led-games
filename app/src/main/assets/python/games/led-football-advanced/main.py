"""LED Football Advanced, for blind and sighted players.

Run: uv run main.py
"""
import shell
from classic import SPEEDS
from fields import PEOPLE, PEOPLE_OPTION
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import ALL_LANES, HEAR, MY_LANE, SPEED, PlayOriginal
from picture import Board
from players import LEVEL, PlayApp, pages, topics
from plays import LENGTH, OPTIONS, PlayAdvanced
from shell import VOLUMES


class App(PlayApp):
    NAME = "LED Football Advanced"
    VERSION = "1.0.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "clock": "Game volume",
                "me": "Your volume", "guide": "Guide volume"}
    ALWAYS = ("arcade", "clock")
    VOLUME_LINES = ("Game volume", "Your volume", "Guide volume")
    PLAYS = {
        THE_ORIGINAL: (PlayOriginal, {}),
        "Full game": (PlayAdvanced, {"kind": "game"}),
        "Two-minute drill": (PlayAdvanced, {"kind": "drill"}),
        "Overtime": (PlayAdvanced, {"kind": "overtime"}),
        "Open receivers": (PlayAdvanced, {"kind": "open"}),
        "Passing practice": (PlayAdvanced, {"kind": "passing"}),
        "Pass defense": (PlayAdvanced, {"kind": "defending"})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,),
             EXTENDED: ("Full game", "Two-minute drill", "Overtime")}
    GAME_OPTIONS = {ORIGINAL: [PEOPLE, SPEED, HEAR],
                    EXTENDED: [PEOPLE, LEVEL, LENGTH, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **PEOPLE_OPTION, **OPTIONS,
        SPEED: (tuple(SPEEDS), "level 1, PRO 1"),
        HEAR: ((ALL_LANES, MY_LANE), ALL_LANES),
        "Game volume": (VOLUMES, "80"), "Your volume": (VOLUMES, "80"),
        "Guide volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Open receivers", "Passing practice",
                          "Pass defense"))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Mattel's "
                  "Football 2 of 1978, made again from its manual and from "
                  "videos of it, and has new games with plays and two "
                  "receivers. It is fan-made and is not connected with "
                  "its makers. The source code is at "
                  "github.com/krperry/led-football-advanced."]}
    RECORDS = {"original": "The original: won by {} points",
               "game": "Full game: won by {} points",
               "drill": "Two-minute drill: {} seconds left"}
    TRIES = (THE_ORIGINAL, "Overtime", "Full game")


if __name__ == "__main__":
    shell.main(App)
