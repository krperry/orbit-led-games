"""Rules of LED Fencing. No sound, picture or keys here.

What all duels share is in duel.py: moving, windups, defense, zones and
points. Here are the piste, the numbers and the opponents. This is an arcade
game with rules of its own, and not the rules of any real sport.
"""
from dataclasses import dataclass

from duel import Action, Duel, Level, Sport, Style
from duel import Rules as DuelRules

FAST = Action("fast", 0.25, 0.10, 0.30, 1, 2, 1, 8)
LONG = Action("long", 0.40, 0.10, 0.55, 2, 3, 1, 18)


@dataclass(frozen=True)
class Rules(DuelRules):
    rounds: int = 1
    seconds: float = 90.0
    target: int = 5
    total: bool = False                  # points add up over the periods


class Game(Duel):
    SPORT = Sport(
        columns=15, rows=1, starts=((4, 0), (10, 0)),
        actions=(FAST, LONG), step=0.16, dash_wait=0.9,
        guard_time=0.35, guard_rest=0.3, guard_drain=20.0, held_guard=False,
        zones=("lower", "middle", "upper"), zone_time=0.12, resets=True,
        exits=True, double=False, must_win=True)
    LEVELS = {
        "easy": Level(2.4, 0.80, 0.48, 0.35, 0.45),
        "standard": Level(1.8, 0.55, 0.33, 0.45, 0.50),
        "challenging": Level(1.35, 0.38, 0.25, 0.65, 0.70)}
    STYLES = (
        Style("Ada Lantern", "comes and goes at an even pace", roam=0.25),
        Style("Pike Marlow", "runs at you and attacks at once",
              attack=1.5, guard=0.5, roam=0.05, heavy=0.3),
        Style("Vera Hollow", "keeps away, defends, and answers",
              attack=0.7, guard=1.5, roam=0.45, heavy=0.6),
        Style("Juno Sparrow", "changes pace all the time",
              attack=1.1, guard=1.0, roam=0.35, heavy=0.5))

    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__(rules, seed)

    def end_round(self) -> None:
        """In a long bout the points go on through all three periods."""
        a, b = self.score
        if not self.rules.total or self.extra \
                or max(a, b) >= self.rules.target:
            if self.rules.total:
                self.round = self.rules.rounds
            super().end_round()
            return
        if self.round >= self.rules.rounds:
            super().end_round()
            return
        self.stand_still()
        self.tell("period", self.round)
        self.round += 1
        self.clock = self.rules.seconds
        for fighter, place in zip(self.fighters, self.sport.starts):
            fighter.place, fighter.energy = place, 100.0
        self.state = "ready"
