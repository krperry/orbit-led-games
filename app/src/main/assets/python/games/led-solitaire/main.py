"""LED Solitaire, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from gamemenu import DRILLS, EXTENDED, choices
from picture import Board
from players import PlayApp, pages, topics
from shell import VOLUMES
from tables import (DRAW, HINTS, PASSES, SPIDER, UNDO, PlayFreeCell,
                    PlayKlondike, PlaySpider)


class App(PlayApp):
    NAME = "LED Solitaire"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        "Klondike": (PlayKlondike, {}),
        "Klondike, deal of the day": (PlayKlondike, {"daily": True}),
        "FreeCell": (PlayFreeCell, {}),
        "Spider": (PlaySpider, {}),
        "Klondike with help": (PlayKlondike, {"help_": True}),
        "FreeCell with help": (PlayFreeCell, {"help_": True}),
        "Spider with help": (PlaySpider, {"help_": True})}
    # Only one type, so the menu has no line to choose it.
    GAMES = {EXTENDED: ("Klondike", "Klondike, deal of the day", "FreeCell",
                        "Spider")}
    GAME_OPTIONS = {EXTENDED: [DRAW, PASSES, SPIDER, UNDO, HINTS, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **tables.OPTIONS,
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Klondike with help", "FreeCell with help",
                          "Spider with help"))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It has Klondike, "
                  "FreeCell and Spider. The peg game that used to be here is "
                  "now LED Peg Jump. The source code is at "
                  "github.com/krperry/led-solitaire."]}
    RECORDS = {
        "klondike": "Klondike: won with {} moves",
        "freecell": "FreeCell: won with {} moves",
        "spider": "Spider: won with {} moves"}
    TRIES = ("FreeCell", "Spider", "Klondike")


if __name__ == "__main__":
    shell.main(App)
