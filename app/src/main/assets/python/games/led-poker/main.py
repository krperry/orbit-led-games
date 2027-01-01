"""LED Poker, for blind and sighted players. Run with: uv run main.py"""
import shell
import tables
from game import DRAW, HOLDEM, STUD
from gamemenu import DRILLS, EXTENDED, ORIGINAL, THE_ORIGINAL, choices
from handheld import PlayDealer
from picture import Board
from players import (LEVEL, LEVEL_OPTION, PACE, PACE_OPTION, PlayApp, pages,
                     topics)
from shell import VOLUMES
from tables import OPPONENTS, TOPICS

QUIZZES = ("Which hand wins", "Name the hand")


class App(PlayApp):
    NAME = "LED Poker"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PICTURE = Board
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    PLAYS = {
        THE_ORIGINAL: (PlayDealer, {}),
        TOPICS[DRAW]: (tables.PlayDraw, {}),
        TOPICS[STUD]: (tables.PlayStud, {}),
        TOPICS[HOLDEM]: (tables.PlayHoldem, {}),
        QUIZZES[0]: (tables.PlayQuiz, {}),
        QUIZZES[1]: (tables.PlayQuiz, {"two": False})}
    GAMES = {ORIGINAL: (THE_ORIGINAL,), EXTENDED: tuple(TOPICS.values())}
    GAME_OPTIONS = {ORIGINAL: [PACE],
                    EXTENDED: [OPPONENTS, LEVEL, PACE, DRILLS]}
    OPTIONS = {
        **choices(GAMES), OPPONENTS: (("1", "2", "3"), "1"), **LEVEL_OPTION,
        **PACE_OPTION, "Game volume": (VOLUMES, "80"),
        "Key volume": (VOLUMES, "60")}
    PAGES = pages(PLAYS, QUIZZES)
    TEXTS = {
        **topics(PLAYS),
        "About": [f"{NAME}, version {VERSION}. It plays like Entex's "
                  "Electronic Poker of 1979, made again from its manual, and "
                  "has poker with full betting too. No real money is ever "
                  "involved. It is fan-made and is not connected with its "
                  "makers. The source code is at "
                  "github.com/krperry/led-poker."]}
    RECORDS = {
        "original": "The original: {} won",
        "draw": "Five-card draw: {} tokens",
        "stud": "Seven-card stud: {} tokens",
        "holdem": "Texas hold'em: {} tokens"}
    TRIES = (QUIZZES[0], *TOPICS.values(), THE_ORIGINAL)


if __name__ == "__main__":
    shell.main(App)
