"""LED Maze, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from gamemenu import DRILLS, EXTENDED, ORIGINAL, choices
from handheld import (COMPUTER, LIMIT, LONG, NEVER, NOTES, PERSON, RIVAL,
                      TEN, PlayHidden)
from picture import Board
from players import PACE, PACE_OPTION, PlayApp, pages, topics
from shell import VOLUMES

MAZE = tables.PlayMaze
PROGRAMS = ("Hidden path, two players", "Blind alleys, two players",
            "Back to start, two players",
            "Blind alleys and back to start, two players",
            "Hidden path alone", "Back to start alone",
            "Opposite start, two players",
            "Opposite and back to start, two players")


class App(PlayApp):
    NAME = "LED Maze"
    VERSION = "1.0.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        **{name: (PlayHidden, {"program": number})
           for number, name in enumerate(PROGRAMS, 1)},
        "Explore a maze": (MAZE, {}),
        "Keys and doors": (MAZE, {"doors": 3}),
        "Treasure hunt": (MAZE, {"treasures": 6}),
        "Map first": (MAZE, {"study": True}),
        "Race": (MAZE, {"race": True}),
        "Maze of the day": (MAZE, {"daily": True}),
        "Small maze for practice": (MAZE, {"practice": True})}
    GAMES = {ORIGINAL: PROGRAMS,
             EXTENDED: ("Explore a maze", "Keys and doors", "Treasure hunt",
                        "Map first", "Race", "Maze of the day")}
    GAME_OPTIONS = {ORIGINAL: [LIMIT, RIVAL, NOTES],
                    EXTENDED: [*tables.OPTIONS, PACE, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **tables.OPTIONS, **PACE_OPTION,
        LIMIT: ((TEN, LONG, NEVER), TEN),
        RIVAL: ((PERSON, COMPUTER), PERSON), NOTES: (("off", "on"), "off"),
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Small maze for practice",))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Coleco's "
                  "Amaze-A-Tron of 1978, made again from its manual, and "
                  "has new mazes with walls. It is fan-made and is not "
                  "connected with its makers. The source code is at "
                  "github.com/krperry/led-maze."]}
    RECORDS = {
        "solitaire": "Hidden path alone: {} mistakes",
        "back": "Back to start alone: {} mistakes",
        "explore": "Explore a maze: {} moves and bumps",
        "doors": "Keys and doors: {} moves and bumps",
        "treasure": "Treasure hunt: worth {}",
        "map": "Map first: {} moves and bumps"}
    TRIES = ("Explore a maze", "Keys and doors", "Race",
             "Hidden path alone")


if __name__ == "__main__":
    shell.main(App)
