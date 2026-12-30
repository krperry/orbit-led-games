"""LED Reversi, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import (FINISH, GROUP, ITSELF, LUCK, PRESS, SETUP, STRENGTH,
                      PlayOriginal)
from picture import Board
from players import PACE, PACE_OPTION, PlayApp, pages, topics
from shell import VOLUMES

NEW, ASK = tables.PlayModern, tables.PlayQuestions
MONITOR = "Monitor for two"
PRACTICE = ("How many turn", "The best end")


class App(PlayApp):
    NAME = "LED Reversi"
    VERSION = "1.0.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayOriginal, {}),
        MONITOR: (PlayOriginal, {"people": 2}),
        "Reversi": (NEW, {}),
        "Reversi for two": (NEW, {"people": 2}),
        "Small board": (NEW, {"size": 6}),
        "Big board": (NEW, {"size": 10}),
        "How many turn": (ASK, {"kind": "count"}),
        "The best end": (ASK, {"kind": "best"})}
    GAMES = {ORIGINAL: (THE_ORIGINAL, MONITOR),
             EXTENDED: ("Reversi", "Reversi for two", "Small board",
                        "Big board")}
    GAME_OPTIONS = {
        ORIGINAL: [GROUP, STRENGTH, SETUP, LUCK, FINISH, PACE],
        EXTENDED: [*tables.OPTIONS, LUCK, PACE, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **PACE_OPTION, **tables.OPTIONS,
        GROUP: (("novice", "expert"), "novice"),
        STRENGTH: (tuple("123456789"), "1"), SETUP: (("A", "B"), "A"),
        LUCK: (("off", "on"), "off"), FINISH: ((PRESS, ITSELF), PRESS),
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, PRACTICE)
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Fidelity's "
                  "Reversi Sensory Challenger, made again from its manual, "
                  "and has other boards, analysis and practice too. It is "
                  "fan-made and is not connected with its makers. The "
                  "source code is at github.com/krperry/led-reversi."]}
    RECORDS = {"original": "The original: won by {}",
               "size 8": "Reversi: won by {}",
               "size 6": "Small board: won by {}",
               "size 10": "Big board: won by {}"}
    TRIES = ("Reversi", "How many turn", THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
