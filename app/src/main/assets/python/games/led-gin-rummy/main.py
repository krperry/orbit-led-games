"""LED Gin Rummy, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import PlayJackpot
from picture import Board
from players import (LEVEL, LEVEL_OPTION, PACE, PACE_OPTION, PlayApp, pages,
                     topics)
from shell import VOLUMES

GIN = tables.PlayGin


class App(PlayApp):
    NAME = "LED Gin Rummy"
    VERSION = "1.0.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayJackpot, {}),
        "Gin rummy": (GIN, {}),
        "Gin rummy, two players": (GIN, {"two": True}),
        "Oklahoma gin": (GIN, {"oklahoma": True}),
        "Straight gin": (GIN, {"limit": 0}),
        "Basic rummy": (tables.PlayRummy, {}),
        "Gin with advice": (GIN, {"open_": True}),
        "Find the melds": (tables.PlayMelds, {})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,),
             EXTENDED: ("Gin rummy", "Gin rummy, two players",
                        "Oklahoma gin", "Straight gin", "Basic rummy")}
    GAME_OPTIONS = {
        ORIGINAL: [PACE],
        EXTENDED: [LEVEL, PACE, *tables.OPTIONS, tables.OPPONENTS, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **LEVEL_OPTION, **PACE_OPTION, **tables.OPTIONS,
        tables.OPPONENTS: (("1", "2", "3"), "1"),
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Gin with advice", "Find the melds"))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like the gin rummy "
                  "of Entex's Jackpot of 1980, made again from its manual, "
                  "and has full gin and basic rummy too. It is fan-made and "
                  "is not connected with its makers. The source code is at "
                  "github.com/krperry/led-gin-rummy."]}
    RECORDS = {
        "original": "The original: won by {} points",
        "gin": "Gin rummy: won by {} points",
        "rummy": "Basic rummy: {} points"}
    TRIES = ("Find the melds", "Basic rummy", "Gin rummy", THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
