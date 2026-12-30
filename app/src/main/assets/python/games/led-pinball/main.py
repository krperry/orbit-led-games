"""LED Pinball, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from game import TABLES
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import HOLD_IT, PEOPLE, SHOOTER, SPEED, TWICE, PlayWildfire
from picture import Board
from players import PlayApp, pages, topics
from shell import VOLUMES

TABLE = tables.PlayTable


class App(PlayApp):
    NAME = "LED Pinball"
    VERSION = "1.0.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayWildfire, {}),
        **{name: (TABLE, {"table": name}) for name in TABLES},
        "Two minutes": (TABLE, {"seconds": 120}),
        "Flipper practice": (TABLE, {"practice": True})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,),
             EXTENDED: (*TABLES, "Two minutes")}
    GAME_OPTIONS = {ORIGINAL: [PEOPLE, SPEED, SHOOTER],
                    EXTENDED: [*tables.OPTIONS, SHOOTER, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **tables.OPTIONS,
        PEOPLE: (("1", "2", "3", "4"), "1"), SPEED: (("1", "2", "3"), "2"),
        SHOOTER: ((HOLD_IT, TWICE), HOLD_IT),
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Flipper practice",))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Parker "
                  "Brothers' Wildfire of 1979, made again from its manual, "
                  "and has three new tables too. It is fan-made and is not "
                  "connected with its makers. The source code is at "
                  "github.com/krperry/led-pinball."]}
    RECORDS = {
        "original": "The original: {} thousand points",
        **{name.lower(): name + ": {} points" for name in TABLES},
        "timed": "Two minutes: {} points"}
    TRIES = ("Comet", "Harbor", "Crystal", THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
