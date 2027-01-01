"""LED Chess, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import FILES, PLAIN, STRENGTH, WORDS, PlayOriginal
from picture import Board
from players import PACE, PACE_OPTION, PlayApp, pages, topics
from shell import VOLUMES

NEW, END = tables.PlayModern, tables.PlayEnding
PUZZLE = tables.PlayPuzzle
PRACTICE = ("Mate in one", "Mate in two", "Mate with a queen",
            "Mate with a rook", "Mate with two rooks", "Light or dark")


class App(PlayApp):
    NAME = "LED Chess"
    VERSION = "1.3.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayOriginal, {}),
        "Chess": (NEW, {}),
        "Two players": (NEW, {"people": 2}),
        "Mate in one": (PUZZLE, {"moves": 1}),
        "Mate in two": (PUZZLE, {"moves": 2}),
        "Mate with a queen": (END, {"kind": "queen"}),
        "Mate with a rook": (END, {"kind": "rook"}),
        "Mate with two rooks": (END, {"kind": "two rooks"}),
        "Light or dark": (tables.PlayColors, {})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,), EXTENDED: ("Chess", "Two players")}
    GAME_OPTIONS = {ORIGINAL: [STRENGTH, FILES, PACE],
                    EXTENDED: [*tables.OPTIONS, FILES, PACE, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **PACE_OPTION, **tables.OPTIONS,
        STRENGTH: (tuple("123"), "1"), FILES: ((PLAIN, WORDS), PLAIN),
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, PRACTICE)
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Fidelity's "
                  "Chess Challenger of 1977, made again from its patent, "
                  "and has more levels, clocks, puzzles and endings too. It "
                  "is fan-made and is not connected with its makers. The "
                  "source code is at github.com/krperry/led-chess."]}
    RECORDS = {"original": "The original: won at level {}",
               "modern": "Chess: won at level {}"}
    TRIES = ("Chess", "Mate in one", THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
