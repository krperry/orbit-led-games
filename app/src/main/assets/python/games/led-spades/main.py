"""LED Spades, for blind and sighted players. Run: uv run main.py"""
import shell
from gamemenu import DRILLS, EXTENDED, choices
from picture import Board
from players import (LEVEL, LEVEL_OPTION, PACE, PACE_OPTION, PlayApp, pages,
                     topics)
from shell import VOLUMES
from tables import BAGS, BLIND_NIL, OPTIONS, TARGET, PlaySpades

CLASSIC = "classic"


class App(PlayApp):
    NAME = "LED Spades"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        "Spades": (PlaySpades, {}),
        "Spades by your rules": (PlaySpades, {}),
        "Spades, two players": (PlaySpades, {"two": True}),
        "Practice nil": (PlaySpades, {"nil": True}),
        "Spades with advice": (PlaySpades, {"advice": True})}
    GAMES = {CLASSIC: ("Spades",),
             EXTENDED: ("Spades by your rules", "Spades, two players")}
    GAME_OPTIONS = {CLASSIC: [LEVEL, PACE, DRILLS],
                    EXTENDED: [LEVEL, PACE, TARGET, BLIND_NIL, BAGS, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **LEVEL_OPTION, **PACE_OPTION, **OPTIONS,
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Practice nil", "Spades with advice"))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It is the card game Spades "
                  "with cards of light, as an old handheld could have had "
                  "it. The source code is at github.com/krperry/led-spades."
                  ]}
    RECORDS = {"spades": "Spades: won by {} points"}
    TRIES = ("Practice nil", "Spades")


if __name__ == "__main__":
    shell.main(App)
