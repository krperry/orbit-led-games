"""LED Tennis, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import COURT, DOUBLES, MODE, PEOPLE, SINGLES, PlayOriginal
from picture import Board
from players import PlayApp, pages, topics
from shell import VOLUMES

GAME = tables.PlayRally


class App(PlayApp):
    NAME = "LED Tennis"
    VERSION = "1.0.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayOriginal, {}),
        "Short game": (GAME, {"kind": "short"}),
        "Short set": (GAME, {"kind": "small set"}),
        "Full set": (GAME, {"kind": "set"}),
        "Table tennis": (GAME, {"kind": "table"}),
        "Return practice": (GAME, {"practice": 10})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,),
             EXTENDED: ("Short game", "Short set", "Full set",
                        "Table tennis")}
    GAME_OPTIONS = {ORIGINAL: [PEOPLE, MODE, COURT],
                    EXTENDED: [*tables.OPTIONS, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **tables.OPTIONS,
        MODE: (("AM", "PRO"), "AM"), COURT: ((SINGLES, DOUBLES), SINGLES),
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Return practice",))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Entex's "
                  "Electronic Tennis of 1980, made again from its manual, "
                  "and has new games with running. It is fan-made and is "
                  "not connected with its makers. The source code is at "
                  "github.com/krperry/led-tennis."]}
    RECORDS = {"original": "The original: won by {} games",
               "rally": "New games: a rally with {} returns"}
    TRIES = ("Short game", "Table tennis", "Full set", THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
