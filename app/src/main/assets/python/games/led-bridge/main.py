"""LED Bridge, for blind and sighted players. Run: uv run main.py"""
import shell
from game import CALLS, DECLARE, DEFEND, RUBBER
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import PlayChallenger
from picture import Board
from players import (LEVEL, LEVEL_OPTION, PACE, PACE_OPTION, PlayApp, pages,
                     topics)
from shell import VOLUMES
from tables import (BOARDS, DEALS, OPTIONS, PARTNER, SEAT, SYSTEM,
                    PlayBridge)


class App(PlayApp):
    NAME = "LED Bridge"
    VERSION = "1.0.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayChallenger, {}),
        "Duplicate match": (PlayBridge, {}),
        "Match against a computer table": (PlayBridge, {"compare": True}),
        "Rubber bridge": (PlayBridge, {"scoring": RUBBER}),
        "Bidding practice": (PlayBridge, {"want": CALLS}),
        "Play the contract": (PlayBridge, {"want": DECLARE}),
        "Defend": (PlayBridge, {"want": DEFEND})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,),
             EXTENDED: ("Duplicate match", "Match against a computer table",
                        "Rubber bridge")}
    GAME_OPTIONS = {
        ORIGINAL: [LEVEL, PACE, SEAT, BOARDS],
        EXTENDED: [LEVEL, PACE, SEAT, BOARDS, SYSTEM, PARTNER, DEALS,
                   DRILLS]}
    OPTIONS = {
        **choices(GAMES), **LEVEL_OPTION, **PACE_OPTION, **OPTIONS,
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, ("Bidding practice", "Play the contract", "Defend"))
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays bridge like "
                  "Fidelity's Bridge Challenger of 1979, and at a table with "
                  "duplicate or rubber scores. It is fan-made and is not "
                  "connected with its makers. The source code is at "
                  "github.com/krperry/led-bridge."]}
    RECORDS = {
        "original": "The original: won by {} points",
        "match": "Duplicate match: won by {} points",
        "rubber": "Rubber bridge: won by {} points"}
    TRIES = ("Rubber bridge", "Duplicate match", THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
