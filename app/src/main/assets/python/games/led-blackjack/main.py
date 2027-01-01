"""LED Blackjack, for blind and sighted players. Run: uv run main.py"""
import shell
import tables
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import PlayJackpot
from picture import Board
from players import PACE, PACE_OPTION, PlayApp, pages, topics
from shell import VOLUMES


class App(PlayApp):
    NAME = "LED Blackjack"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayJackpot, {}),
        "Standard table": (tables.PlayTable, {}),
        "Casino table": (tables.PlayTable, {"kind": "casino"}),
        "Custom table": (tables.PlayTable, {"kind": "custom"}),
        "Open table": (tables.PlayTable, {"kind": "practice"}),
        "Count the hand": (tables.PlayCounting, {})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,),
             EXTENDED: ("Standard table", "Casino table", "Custom table")}
    GAME_OPTIONS = {ORIGINAL: [PACE],
                    EXTENDED: [PACE, *tables.OPTIONS, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **PACE_OPTION, **tables.OPTIONS,
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Open table", "Count the hand"))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like the blackjack "
                  "of Entex's Jackpot of 1980, made again from its manual, "
                  "and has fuller tables too. No real money is ever "
                  "involved. It is fan-made and is not connected with its "
                  "makers. The source code is at "
                  "github.com/krperry/led-blackjack."]}
    RECORDS = {
        "jackpot": "The original: {} won",
        "tokens": "Standard table: {} tokens",
        "casino": "Casino table: {} tokens",
        "custom": "Custom table: {} tokens"}
    TRIES = ("Standard table", "Count the hand", THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
