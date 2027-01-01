"""LED Backgammon, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import LEVEL_LINE, PlayOriginal
from picture import Board
from players import PACE, PACE_OPTION, PlayApp, pages, topics
from shell import VOLUMES
from tables import CUBE, HELPS, TARGET

NEW = tables.PlayModern


class App(PlayApp):
    NAME = "LED Backgammon"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayOriginal, {}),
        "Classic game": (NEW, {"cube": False}),
        "Match": (NEW, {"target": True}),
        "Two players": (NEW, {"people": 2}),
        "Can he move?": (tables.PlayCan, {}),
        "Five puzzles": (tables.PlayPuzzle, {})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,),
             EXTENDED: ("Classic game", "Match", "Two players")}
    GAME_OPTIONS = {ORIGINAL: [LEVEL_LINE, PACE],
                    EXTENDED: [LEVEL_LINE, TARGET, CUBE, HELPS, PACE,
                               DRILLS]}
    OPTIONS = {
        **choices(GAMES), **PACE_OPTION, **tables.OPTIONS,
        LEVEL_LINE: (tuple("123456"), "1"),
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Can he move?", "Five puzzles"))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Mattel's "
                  "Computer Backgammon, made again from its manual, and "
                  "has matches, two players and practice too. It is "
                  "fan-made and is not connected with its makers. The "
                  "source code is at github.com/krperry/led-backgammon."]}
    RECORDS = {"original": "The original: won {} points in a game",
               "classic": "Classic game: won {} points",
               "match": "Match: won with {} points"}
    TRIES = ("Match", "Classic game", THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
