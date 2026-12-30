"""Rules of the extended games: two against two or three, and drills.

Half a court of 9 columns and 7 rows. The basket is over the middle of the
top row. There is no sound, picture or key here; see also team.py.
"""
from engine import TICK, ran_out
from team import LIGHTS, LOOSE, METER_STEP, OVER, SHOT, Team, far

HOOP = (4, 6)
SHOT_CLOCK, HURRY = 24.0, 5
OVERTIME = 45.0
FLIGHT_BASE, FLIGHT_EACH = 0.4, 0.08
# How often a clean shot goes in, by steps from the basket.
BASE = {0: 0.95, 1: 0.92, 2: 0.84, 3: 0.75, 4: 0.64, 5: 0.52, 6: 0.38}
AIM = {0: 1.0, 1: 0.72, 2: 0.35}         # lights away from the right one
WILD = 0.06
GUARDED = 0.68                           # for each defender beside you
THREES = 4                               # steps for three points
START = (4, 1)
TARGET = 21


class HalfCourt(Team):
    COLUMNS, ROWS, goal = 9, 7, HOOP

    def __init__(self, kind="game", quarter=60.0, defenders=2, level=1,
                 robots=(), seed=0) -> None:
        super().__init__(level, robots, seed)
        self.kind = kind                 # game, race, shooting, passing,
        self.practice = kind not in ("game", "race")        # or screens
        self.count = {"shooting": 0}.get(kind, defenders)
        self.quarter, self.length = 1, quarter
        self.clock = quarter
        self.passes = 0
        self.set_up(0)

    def places(self):
        self.shot_clock = SHOT_CLOCK
        self.result: tuple | None = None
        attack = [START, (7, 3)]
        if self.kind == "shooting":
            attack = [(self.rng.randrange(1, 8), self.rng.randrange(6))]
        return attack, [(4, 3), (6, 4), (2, 4)][:self.count]

    def pts(self, place: tuple) -> int:
        return 3 if far(place, HOOP) >= THREES else 2

    def right_light(self, place: tuple | None = None) -> int:
        """The light of the meter that suits this distance."""
        return min(LIGHTS - 1, far(place or self.at, HOOP) + 2)

    # ---- shots -------------------------------------------------------------
    def chance(self, light: int) -> float:
        away = abs(light - self.right_light())
        return (BASE.get(far(self.at, HOOP), 0.3) * AIM.get(away, WILD)
                * GUARDED ** self.pressure(self.at))

    def press_shot(self) -> None:
        if self.kind != "passing":
            super().press_shot()

    def shoot(self, light: int) -> None:
        error = light - self.right_light()
        good = self.rng.random() < self.chance(light)
        steps = far(self.at, HOOP)
        self.result = good, error, self.pts(self.at), self.pressure(self.at)
        self.fly = FLIGHT_BASE + FLIGHT_EACH * steps
        self.beats, self.ball, self.state = 0, self.at, SHOT
        self.tell("shot", steps, error)

    def fly_shot(self) -> None:
        self.fly -= TICK
        if not ran_out(self.fly):
            return
        good, error, points, guarded = self.result
        if good:
            if self.practice:
                self.try_done(True, "basket")
                return
            self.scores[self.team] += points
            self.tell("basket", self.team, points)
            if self.kind == "race" and self.scores[self.team] >= TARGET:
                self.end()
            else:
                self.next_ball(1 - self.team)
            return
        self.tell("missed", error, guarded)
        if self.practice:
            self.try_done(False, "missed")
            return
        self.shot_clock = SHOT_CLOCK
        spots = [(x, y) for x in range(2, 7) for y in range(3, 7)
                 if (x, y) not in (*self.attack, *self.defense, HOOP)]
        self.set_loose(self.rng.choice(spots), 0.5)

    # ---- the ball changes hands --------------------------------------------
    def lost_ball(self, why: str) -> None:
        if self.practice:
            self.try_done(False, why)
            return
        self.tell("turnover", why)
        self.next_ball(1 - self.team)

    def caught(self) -> None:
        self.passes += 1
        if self.kind == "passing":
            self.good += 1
            self.tell("good pass", self.good)
            if self.good >= 20:
                self.state = OVER
                self.tell("practice over")

    def try_done(self, good: bool, why: str) -> None:
        self.tried += 1
        if self.kind == "passing":       # the first steal ends it
            self.state = OVER
            self.tell("practice over")
            return
        self.good += good
        self.tell("try", good, why)
        if self.tried >= self.TRIES:
            self.state = OVER
            self.tell("practice over")
        else:
            self.set_up(0)

    def next_ball(self, team: int) -> None:
        if self.kind == "game" and self.clock <= 0:
            self.quarter_over(team)
        else:
            self.set_up(team)

    def quarter_over(self, team: int) -> None:
        a, b = self.scores
        if self.quarter >= 4 and a != b:
            self.end()
            return
        self.tell("quarter over", self.quarter)
        self.quarter += 1
        self.clock = self.length if self.quarter <= 4 else OVERTIME
        self.set_up(1 - self.quarter % 2)

    def end(self) -> None:
        self.state = OVER
        self.tell("game over")

    # ---- time ----------------------------------------------------------------
    def clocks(self) -> None:
        if self.practice:
            return
        if self.kind == "game" and self.clock > 0:
            self.clock = max(0.0, self.clock - TICK)
            if ran_out(self.clock):
                self.clock = 0.0
                self.tell("buzzer")
                if self.state != SHOT:   # a shot in the air still counts
                    self.quarter_over(1 - self.team)
                    return
        if self.state in (SHOT, LOOSE):
            if self.clock <= 0 and self.kind == "game" \
                    and self.state == LOOSE:
                self.quarter_over(1 - self.team)
            return
        before = self.shot_clock
        self.shot_clock -= TICK
        if ran_out(self.shot_clock):
            self.lost_ball("24 seconds")
        elif self.shot_clock < HURRY and int(before) != int(
                self.shot_clock):
            self.tell("hurry")

    # ---- how the computer plays ------------------------------------------------
    def liking(self, place: tuple) -> float:
        steps = far(place, HOOP)
        return -abs(steps - 2) * 0.5 - (0.6 if steps == 0 else 0)

    def guard(self, i: int) -> tuple:
        """One stays with your team-mate, a third one helps in the middle."""
        def between(place, share):
            return tuple(round(p + (h - p) * share)
                         for p, h in zip(place, HOOP))
        rest = sorted(range(len(self.defense)),
                      key=lambda j: far(self.defense[j], self.at))[1:]
        mate = self.attack[self.mates[0]] if self.mates else self.at
        near = min(rest, key=lambda j: far(self.defense[j], mate), default=i)
        return between(mate, 1 / 3) if i == near else between(self.at, 0.5)

    def robot_shoots(self) -> bool:
        chance = self.chance(self.right_light())
        return self.kind != "passing" and (chance > 0.72 - 0.15 * (self.patience < 0) \
            or self.shot_clock < 3)

    def robot_meter(self) -> float:
        error = self.rng.choice((-1, 0, 0, 0, 1))
        return METER_STEP * (max(0, self.right_light() + error - 1) + 0.5)
