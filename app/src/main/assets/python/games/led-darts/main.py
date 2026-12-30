"""LED Darts, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import OPTION, WHO, PlayLights
from picture import Board
from players import (LEVEL, LEVEL_OPTION, PACE, PACE_OPTION, PlayApp, pages,
                     topics)
from shell import VOLUMES

NEW = tables.PlayDarts
SAFARI = "Safari"
PRACTICE = ("Doubles", "Triples", "The bull")


class App(PlayApp):
    NAME = "LED Darts"
    VERSION = "1.0.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayLights, {}),
        SAFARI: (PlayLights, {"card": "safari"}),
        "301": (NEW, {}),
        "501": (NEW, {"kind": "501"}),
        "Cricket": (NEW, {"kind": "cricket"}),
        "Around the clock": (NEW, {"kind": "clock"}),
        "301 for two": (NEW, {"people": 2}),
        "501 for two": (NEW, {"kind": "501", "people": 2}),
        "Cricket for two": (NEW, {"kind": "cricket", "people": 2}),
        "Doubles": (NEW, {"kind": "doubles"}),
        "Triples": (NEW, {"kind": "triples"}),
        "The bull": (NEW, {"kind": "bull"})}
    GAMES = {ORIGINAL: (THE_ORIGINAL, SAFARI),
             EXTENDED: ("301", "501", "Cricket", "Around the clock",
                        "301 for two", "501 for two", "Cricket for two")}
    GAME_OPTIONS = {ORIGINAL: [WHO, PACE],
                    EXTENDED: [LEVEL, *tables.OPTIONS, PACE, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **OPTION, **LEVEL_OPTION, **PACE_OPTION,
        **tables.OPTIONS,
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, PRACTICE)
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Tiger's Safari "
                  "and Darts of about 1980, and has 301, 501, cricket and "
                  "practice on a full board too. It is fan-made and is not "
                  "connected with its makers. The source code is at "
                  "github.com/krperry/led-darts."]}
    RECORDS = {"original": "The original: {} points",
               "safari": "Safari: {} points",
               "301": "301: {} darts", "501": "501: {} darts",
               "301 any": "301, any finish: {} darts",
               "501 any": "501, any finish: {} darts",
               "cricket": "Cricket: {} darts",
               "clock": "Around the clock: {} darts"}
    TRIES = ("301", THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
