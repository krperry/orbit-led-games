"""LED Soccer Advanced, for blind and sighted players.

Run: uv run main.py
"""
import shell
from fields import PEOPLE, PEOPLE_OPTION
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import GAME, HALF, OPTIONS as OLD_OPTIONS, SPEED, PlayOriginal
from picture import Board
from players import LEVEL, PlayApp, pages, topics
from plays import LENGTH, MATES, OFFSIDE, OPTIONS, PlayAdvanced
from shell import VOLUMES


class App(PlayApp):
    NAME = "LED Soccer Advanced"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "clock": "Game volume",
                "me": "Your volume", "guide": "Guide volume"}
    ALWAYS = ("arcade", "clock")
    VOLUME_LINES = ("Game volume", "Your volume", "Guide volume")
    PLAYS = {
        THE_ORIGINAL: (PlayOriginal, {}),
        "Match": (PlayAdvanced, {"kind": "match"}),
        "First to 3 goals": (PlayAdvanced, {"kind": "race"}),
        "Penalties": (PlayAdvanced, {"kind": "penalties"}),
        "Passing triangles": (PlayAdvanced, {"kind": "triangles"}),
        "Shooting practice": (PlayAdvanced, {"kind": "shooting"}),
        "Goalkeeper practice": (PlayAdvanced, {"kind": "keeper"})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,),
             EXTENDED: ("Match", "First to 3 goals", "Penalties")}
    GAME_OPTIONS = {ORIGINAL: [PEOPLE, GAME, SPEED, HALF],
                    EXTENDED: [PEOPLE, LEVEL, MATES, OFFSIDE, LENGTH,
                               DRILLS]}
    OPTIONS = {
        **choices(GAMES), **PEOPLE_OPTION, **OLD_OPTIONS,
        **OPTIONS,
        "Game volume": (VOLUMES, "80"), "Your volume": (VOLUMES, "80"),
        "Guide volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Passing triangles", "Shooting practice",
                          "Goalkeeper practice"))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Mattel's "
                  "Soccer 2 of 1979, made again from its manual, its "
                  "patent and videos of it, and has new games with "
                  "team-mates, aimed shots and a goalkeeper. It is fan-made and is not "
                  "connected with its makers. The source code is at "
                  "github.com/krperry/led-soccer-advanced."]}
    RECORDS = {"original": "The original: won by {} goals",
               "match": "Match: won by {} goals",
               "race": "First to 3 goals: won by {} goals",
               "triangles": "Passing triangles: {} passes in a row"}
    TRIES = (THE_ORIGINAL, "Match")


if __name__ == "__main__":
    shell.main(App)
