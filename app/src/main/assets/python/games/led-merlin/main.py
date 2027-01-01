"""LED Merlin, for blind and sighted players. Run with: uv run main.py"""
import datetime

import extended
import handheld as old
import shell
from gamemenu import DRILLS, EXTENDED, ORIGINAL, choices
from picture import Board
from players import (LEVEL, LEVEL_OPTION, PACE, PACE_OPTION, PlayApp, pages,
                     topics)
from shell import VOLUMES

DAILY = "Daily puzzle"


class App(PlayApp):
    NAME = "LED Merlin"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        "Tic-Tac-Toe": (old.PlayTicTacToe, {}),
        "Music Machine": (old.PlayMusic, {}),
        "Echo": (old.PlayEcho, {}),
        "Blackjack 13": (old.PlayBlackjack, {}),
        "Magic Square": (old.PlayMagicSquare, {}),
        "Mindbender": (old.PlayMindbender, {}),
        "Four in a line": (extended.PlayLine, {}),
        "Four in a line, two players": (extended.PlayLine, {"two": True}),
        "Signal recall": (extended.PlayRecall, {}),
        "Signal recall, backward": (extended.PlayRecall, {"backward": True}),
        "Light switch": (extended.PlayLights, {}),
        "Number target": (extended.PlayTarget, {}),
        "Signal paths": (extended.PlayPaths, {}),
        "Sum grid": (extended.PlaySums, {}),
        "Big sum grid": (extended.PlaySums, {"size": 4}),
        "Tone pad": (extended.PlayTones, {}),
        "Magic square, free": (old.PlayMagicSquare, {"free": True}),
        "Slow recall": (extended.PlayRecall, {"slow": True}),
        "Small light switch": (extended.PlayLights, {"size": 3})}
    GAMES = {ORIGINAL: old.NUMBERS,
             EXTENDED: ("Four in a line", "Four in a line, two players",
                        "Signal recall", "Signal recall, backward",
                        "Light switch", "Number target", "Signal paths",
                        "Sum grid", "Big sum grid", "Tone pad", DAILY)}
    GAME_OPTIONS = {
        ORIGINAL: [old.SPEED],
        EXTENDED: [LEVEL, PACE, extended.LINE_SIZE, extended.SIZE,
                   extended.SPEED, extended.TEMPO, DRILLS]}
    OPTIONS = {
        **choices(GAMES), **LEVEL_OPTION, **PACE_OPTION,
        old.SPEED: (tuple(old.SPEEDS), "regular"),
        extended.LINE_SIZE: (("5", "4"), "5"),
        extended.SIZE: (("4", "5", "6"), "4"),
        extended.SPEED: (tuple(extended.SIGNAL_SPEEDS), "regular"),
        extended.TEMPO: (tuple(extended.TEMPOS), "regular"),
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PRACTICE = ("Magic square, free", "Slow recall", "Small light switch")
    PAGES = pages(PLAYS, PRACTICE)
    PAGES["Help"].insert(2, old.LESSON)
    TEXTS = {
        old.LESSON: old.MACHINE, **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Parker "
                  "Brothers' Merlin of 1978, made again from its manual, and "
                  "has newer puzzles too. It is fan-made and is not connected "
                  "with its makers. The source code is at "
                  "github.com/krperry/led-merlin."]}
    RECORDS = {
        "echo": "Echo: {} notes without an error",
        "magic": "Magic Square: {} presses",
        "mind": "Mindbender, 3 digits or more: {} guesses",
        "line": "Four in a line: {} wins",
        "recall": "Signal recall: {} signals",
        "backward": "Signal recall, backward: {} signals",
        "lights": "Light switch, 4 by 4: {} moves",
        "target": "Number target: {} points"}
    TRIES = ("Mindbender", "Number target", "Signal recall")

    def actions(self):
        return {**super().actions(), DAILY: self.start_daily}

    def start_daily(self):
        """The same puzzle for everyone on that day. It needs no network."""
        today = datetime.date.today()
        day = today.toordinal()
        maker = (extended.PlayLights, extended.PlayPaths,
                 extended.PlaySums)[day % 3]
        size = 4
        self.PLAYS = {**type(self).PLAYS, DAILY: (maker, {
            "size": size, "name": f"Daily puzzle for {today:%B} {today.day}. "
            f"{maker.TOPIC}"})}
        self.start_play(DAILY, day)


if __name__ == "__main__":
    shell.main(App)
