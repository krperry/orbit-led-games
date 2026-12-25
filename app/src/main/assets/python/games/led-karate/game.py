"""Rules of LED Karate. No sound, picture or keys here.

What all duels share is in duel.py: moving, windups, guards, zones and
points. Here are the mat, the numbers and the opponents. This is an arcade
game with rules of its own, and not the rules of any real sport.
"""
from dataclasses import dataclass

from duel import Action, Duel, Level, Sport, Style
from duel import Rules as DuelRules

QUICK = Action("quick", 0.25, 0.10, 0.30, 1, 1, 1, 8)
LONG = Action("long", 0.45, 0.10, 0.55, 1, 2, 2, 18)
FEINT = Action("feint", 0.25, 0.0, 0.15, 1, 2, 0, 4, real=False)


@dataclass(frozen=True)
class Rules(DuelRules):
    seconds: float = 90.0
    target: int = 5


class Game(Duel):
    SPORT = Sport(
        columns=9, rows=5, starts=((2, 2), (6, 2)),
        actions=(QUICK, LONG, FEINT), step=0.24, dash_wait=0.9,
        guard_time=1.2, guard_rest=0.3, guard_drain=22.0, guard_rise=0.15,
        zones=("low", "high"), resets=True, exits=True, double=False,
        must_win=True)
    LEVELS = {
        "easy": Level(2.4, 0.95, 0.50, 0.30, 0.40),
        "standard": Level(1.8, 0.65, 0.34, 0.45, 0.55),
        "challenging": Level(1.4, 0.45, 0.26, 0.65, 0.75)}
    STYLES = (
        Style("Even Tide", "keeps a steady rhythm", roam=0.1, feint=0.05),
        Style("Swift Ember", "is quick, and comes to you",
              attack=1.4, guard=0.6, roam=0.05, heavy=0.15, feint=0.15),
        Style("Still Cedar", "guards well, and waits for a mistake",
              attack=0.7, guard=1.5, roam=0.1, heavy=0.5, feint=0.1),
        Style("Wild Comet", "never does the same thing twice",
              attack=1.1, guard=1.0, roam=0.45, heavy=0.5, feint=0.35))

    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__(rules, seed)
