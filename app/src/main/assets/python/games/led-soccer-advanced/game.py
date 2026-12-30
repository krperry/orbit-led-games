"""Rules of the extended games: passes, aimed shots and a goalkeeper.

The field is 13 columns and 9 rows. Here the attack always goes to the right;
the picture turns it round for the other side. The goal is behind rows 4 to 6.
There is no sound, picture or key here; see also team.py.
"""
from engine import TICK, ran_out
from team import (LIGHTS, METER, METER_STEP, OVER, READY, SHOT, Team, far,
                  path)

PARTS = (3, 4, 5)                        # the rows of the goal
MIDDLE, LINE = 4, 12                     # the goalkeeper's column
REACT = (0.36, 0.3, 0.25)                # before the goalkeeper moves
KEEPER_STEP = 0.15                       # from one part to the next
SAFE = 8                                 # a harder shot goes over
REACH_EACH = 1.7                         # squares for each light
EXTRA, PENALTIES, GOALS = 60.0, 5, 3
MOST = 15                                # penalties each; then it is a tie
WINDUP = 0.7                             # before the computer's penalty
KICKOFF = ((6, 4), (5, 7), (5, 1), (3, 4))
FROM_BACK = ((3, 4), (5, 7), (5, 1), (1, 4))
DEFENSE = ((8, 4), (9, 6), (9, 2), (10, 4))
SPOT = (9, 4)                            # for penalties


class Pitch(Team):
    COLUMNS, ROWS, goal = 13, 9, (13, 4)

    def __init__(self, kind="match", half=120.0, players=3, offside=False,
                 level=1, robots=(), seed=0) -> None:
        super().__init__(level, robots, seed)
        self.kind = kind                 # match, race, penalties,
        self.practice = kind in ("triangles", "shooting", "keeper")
        self.players, self.offside_rule = players, offside
        self.half, self.length, self.clock = 1, half, half
        self.shots = [0, 0]              # penalties taken
        self.keeper = MIDDLE
        self.next_up(1 if kind == "keeper" else 0, True)

    @property
    def alone_shot(self) -> bool:
        """Only the shooter and the goalkeeper?"""
        return self.kind in ("penalties", "shooting", "keeper")

    @property
    def you_keep(self) -> bool:
        """Does a person move the goalkeeper?"""
        return self.alone_shot and 1 - self.team not in self.robots

    def places(self):
        self.aim, self.keeper, self.keeper_wait = 1, MIDDLE, 0.5
        self.result = ""
        if self.kind == "shooting":
            return [(self.rng.randrange(7, 11), self.rng.randrange(2, 7))], []
        if self.alone_shot:
            return [SPOT], []
        if self.kind == "triangles":
            return list(KICKOFF[:3]), [(8, 4), (7, 6)]
        attack = KICKOFF if self.center else FROM_BACK
        return list(attack[:self.players]), list(DEFENSE[:self.players])

    def next_up(self, team: int, center: bool = False) -> None:
        self.center = center
        self.set_up(team)

    # ---- the attack --------------------------------------------------------
    def pass_allowed(self, i: int) -> bool:
        if not self.offside_rule or not self.defense \
                or self.kind == "triangles":
            return True
        x = self.attack[i][0]
        if x > max(6, self.at[0], max(d[0] for d in self.defense)):
            self.tell("offside")
            self.lost_ball("offside")
            return False
        return True

    def press_shot(self) -> None:
        if self.kind == "triangles":
            return
        super().press_shot()

    def aim_by(self, way: int) -> None:
        """Up and down in the goal, while the meter rises."""
        if self.state in (METER, READY) or self.alone_shot:
            self.aim = max(0, min(2, self.aim + way))
            self.tell("aim", self.aim)

    def reaches(self, light: int, place: tuple | None = None) -> bool:
        """Is a shot with this light strong enough?"""
        return light * REACH_EACH >= far(place or self.at, (13, MIDDLE))

    def way_blocked(self, part: int) -> bool:
        return any(s in self.defense
                   for s in path(self.at, (13, PARTS[part])))

    def shoot(self, light: int) -> None:
        self.shots[self.team] += 1
        self.flight = path(self.at, (13, PARTS[self.aim]))
        steps = min(len(self.flight), int(light * REACH_EACH))
        self.result = "over" if light > SAFE else \
            "short" if not self.reaches(light) else ""
        self.flight = self.flight[:steps]
        self.each = 0.125 - 0.006 * min(light, SAFE)
        self.fly, self.ball, self.state = self.each, self.at, SHOT
        self.keeper_wait = REACT[self.level] * self.rng.uniform(0.8, 1.5)
        self.tell("shot", self.aim)

    def fly_shot(self) -> None:
        if not self.you_keep:
            self.dive()
        self.fly -= TICK
        if not ran_out(self.fly):
            return
        self.fly = self.each
        if self.flight:
            self.ball = self.flight.pop(0)
            if self.ball in self.defense:
                self.tell("blocked")
                if self.practice or self.alone_shot:
                    self.finish_shot(False, "blocked")
                else:
                    self.set_loose((self.ball[0] - 1, self.ball[1]))
            else:
                self.tell("ball", *self.ball)
        elif self.result == "short":
            if self.alone_shot:
                self.finish_shot(False, "short")
            else:
                self.set_loose(self.ball)
        elif self.result == "over":
            self.finish_shot(False, "over")
        elif self.keeper == PARTS[self.aim]:
            self.finish_shot(False, "saved")
        else:
            self.finish_shot(True, "goal")

    def dive(self) -> None:
        """The goalkeeper sees where the ball goes, but not at once."""
        self.keeper_wait -= TICK
        if ran_out(self.keeper_wait) and self.keeper != PARTS[self.aim]:
            self.keeper_wait = KEEPER_STEP
            self.keeper += 1 if PARTS[self.aim] > self.keeper else -1
            self.tell("keeper", self.keeper)

    def finish_shot(self, good: bool, why: str) -> None:
        if self.practice:
            saved = self.kind == "keeper"
            self.try_done(good != saved, why)
            return
        if good:
            self.scores[self.team] += 1
        self.tell("shot over", self.team, why)
        if self.kind == "penalties":
            a, b = self.scores
            done = self.shots[0] == self.shots[1] and a != b \
                and self.shots[0] >= PENALTIES or self.decided() \
                or min(self.shots) >= MOST
            if done:
                self.end()
            else:
                self.next_up(1 - self.team)
        elif good and (self.kind == "race" and max(self.scores) >= GOALS
                       or self.half == 3):
            self.end()
        else:
            self.next_up(1 - self.team, good)

    def decided(self) -> bool:
        """Can the other side not catch up any more?"""
        left = [max(0, PENALTIES - s) for s in self.shots]
        a, b = self.scores
        return a > b + left[1] or b > a + left[0]

    # ---- the ball changes hands --------------------------------------------
    def lost_ball(self, why: str) -> None:
        if self.practice:
            self.try_done(False, why)
            return
        self.tell("turnover", why)
        self.next_up(1 - self.team)

    def caught(self) -> None:
        if self.kind == "triangles":
            self.good += 1
            self.tell("good pass", self.good)
            if self.good >= 20:
                self.finish_practice()

    def finish_practice(self) -> None:
        self.state = OVER
        self.tell("practice over")

    def try_done(self, good: bool, why: str) -> None:
        self.tried += 1
        if self.kind == "triangles":
            self.finish_practice()
            return
        self.good += good
        self.tell("try", why)
        if self.tried >= self.TRIES:
            self.finish_practice()
        else:
            self.next_up(self.team)

    def end(self) -> None:
        self.state = OVER
        self.tell("game over")

    # ---- the defense -------------------------------------------------------
    def walk(self, team: int) -> None:
        """In penalties a person moves the goalkeeper instead."""
        if self.you_keep and team != self.team:
            way = self.ways[team][1]
            if way and self.step_waits[team] <= 0:
                self.step_waits[team] = KEEPER_STEP
                self.keeper = max(PARTS[0], min(PARTS[-1],
                                                self.keeper + way))
                self.tell("keeper", self.keeper)
        else:
            super().walk(team)

    def carry(self, way):
        if self.kind != "penalties":
            super().carry(way)

    def may_stand(self, i, place):
        return super().may_stand(i, place) and not (
            place[0] == LINE and place[1] in PARTS)

    def guard(self, i: int) -> tuple:
        """Each marks one of your team-mates, on the side of the goal."""
        rest = sorted(range(len(self.defense)),
                      key=lambda j: (far(self.defense[j], self.at), j))[1:]
        mates = self.mates
        if i not in rest or not mates:
            return 11, MIDDLE
        x, y = self.attack[mates[rest.index(i) % len(mates)]]
        return min(11, x + 2), y + (y < MIDDLE) - (y > MIDDLE)

    def clocks(self) -> None:
        if self.kind == "match" and self.clock > 0:
            self.clock = max(0.0, self.clock - TICK)
            if ran_out(self.clock):
                self.clock = 0.0
                self.tell("whistle")
        if self.kind == "match" and self.clock <= 0 and self.state != SHOT:
            self.half_over()             # a shot in the air still counts
            return
        if self.state != SHOT and not self.you_keep:
            self.keeper_wait -= TICK
            if ran_out(self.keeper_wait):
                self.keeper_wait = 0.5
                y = max(PARTS[0], min(PARTS[-1], (self.ball or self.at)[1]))
                if self.rng.random() < 0.7:
                    before = self.keeper
                    self.keeper += (y > before) - (y < before)
                    if self.keeper != before:
                        self.tell("keeper", self.keeper)

    def half_over(self) -> None:
        a, b = self.scores
        if self.half == 3 or self.half == 2 and a != b:
            self.end()
            return
        self.half += 1
        self.clock = self.length if self.half == 2 else EXTRA
        self.tell("half over", self.half)
        self.next_up(1 if self.half == 2 else 0, True)

    def play_on(self) -> None:
        super().play_on()
        if self.you_keep and self.state in (METER, SHOT):
            self.walk(1 - self.team)     # the goalkeeper may move now

    # ---- how the computer plays ----------------------------------------------
    def liking(self, place: tuple) -> float:
        x, y = place
        value = x * 0.45 - abs(y - MIDDLE) * 0.12
        if self.offside_rule and self.defense and x > max(
                6, max(d[0] for d in self.defense)):
            value -= 4
        return value - (1.5 if x > 11 else 0)

    def robot(self) -> None:
        if self.state == READY and self.alone_shot:
            self.start()
            self.robot_wait = WINDUP
            self.tell("windup")
            return
        super().robot()

    def robot_shoots(self) -> bool:
        if self.kind == "triangles":
            return False
        if self.alone_shot:
            self.aim = self.rng.randrange(3)
            return True
        steps = far(self.at, (13, MIDDLE))
        if steps > (4 if self.patience > 0 else 6):
            return False
        parts = [p for p in range(3) if not self.way_blocked(p)]
        if not parts:
            return False
        self.aim = max(parts, key=lambda p: (abs(PARTS[p] - self.keeper),
                                             self.rng.random()))
        return self.rng.random() < 0.4

    def robot_meter(self) -> float:
        need = next(i for i in range(1, LIGHTS) if self.reaches(i))
        light = max(need, self.rng.choice((5, 6, 7, 8, 8, 9)))
        return METER_STEP * (light - 0.5)
