"""Rules of the extended games: plays, receivers, routes and coverage.

One square is two yards. x counts squares from the offense's own goal line to
50, and y the 7 rows from the bottom. There is no sound, picture or key here.
"""
import random

from engine import TICK, Engine, ran_out

GOAL, ROWS, MIDDLE = 50, 7, 3
SHOWN = 14                               # columns that the picture shows
HUDDLE, SET, LIVE = "huddle", "set", "live"
PASS, METER, OVER = "pass", "meter", "over"
RUN, SHORT, LONG = "run", "short pass", "long pass"
PLAYS = (RUN, SHORT, LONG)
STEP, RUNNER_STEP = 0.25, 0.3            # a held arrow, a receiver
BEATS = (0.55, 0.47, 0.41)              # the defense: easy, regular, hard
CHASE = 0.7                              # they run faster after a catch
BALL_STEP = 0.07                         # for each square of a pass
FARTHEST = 20                            # of a pass
METER_STEP, LIGHTS = 0.11, 10
FIRST = 5                                # squares for a first down
START, OVERTIME = 13, 38                 # where possessions begin
FIELD_GOAL = 28                          # from here on a kick is at the goal
TOUCHBACK = 10
TIPPED, STOLEN = 0.3, 0.06               # each defender beside the catch
IN_THE_WAY = 0.15                        # each one under the ball
YOU = 4                                  # the safety, moved by a person
THINK, READ, SNAP = 4.0, 1.2, 1.2
TRIES, ROUNDS = 10, 10
# A route is steps; the inside is the middle of the field. Then he waits.
IN, OUT, GO = (1, "in"), (1, "out"), (1, 0)
ROUTES = {SHORT: (("slant", (GO, GO, IN, IN, IN)), ("hook", (GO,) * 4)),
          LONG: (("streak", (GO,) * 14),
                 ("post", (GO,) * 6 + (IN,) * 3 + (GO,) * 3)),
          RUN: (("block", (GO,) * 8), ("block", (GO,) * 8))}


class Gridiron(Engine):
    def __init__(self, kind="game", quarter=120.0, level=1, robots=(),
                 seed=0) -> None:
        super().__init__()
        self.rng = random.Random(seed)
        self.kind, self.level, self.robots = kind, level, robots
        self.practice = kind in ("open", "passing", "defending")
        self.scores, self.quarter = [0, 0], 1
        self.length = self.clock = {"drill": 45.0}.get(kind, quarter)
        self.team = 1 if kind == "defending" else 0
        self.rounds = self.good = self.tried = 0
        self.longest = 0
        self.ways = {0: (0, 0), 1: (0, 0)}   # offense's x, for each team
        self.holder: tuple[int, int] = (0, 0)
        self.receivers: list[tuple] = []
        self.routes: list[str] = []
        self.defense: list[tuple] = []
        self.play, self.chosen, self.light = SHORT, 0, 0
        self.result = ""
        self.robot_wait = THINK
        self.possession(self.team, self.start)

    @property
    def start(self) -> int:
        return OVERTIME if self.kind == "overtime" else 20 \
            if self.practice else START

    @property
    def moving(self) -> bool:
        return self.state in (LIVE, PASS, METER)

    @property
    def you_defend(self) -> bool:
        return 1 - self.team not in self.robots

    @property
    def to_go(self) -> int | None:
        """In yards, or None for goal to go."""
        return None if self.target >= GOAL else (self.target - self.spot) * 2

    @property
    def side_and_yard(self) -> tuple[int, int]:
        yard = self.spot * 2
        return (self.team, yard) if yard <= 50 else (1 - self.team,
                                                     100 - yard)

    def possession(self, team: int, spot: int) -> None:
        self.team, self.spot, self.down = team, spot, 1
        self.target = min(GOAL, spot + FIRST)
        self.huddle()

    def huddle(self) -> None:
        self.state, self.robot_wait = HUDDLE, THINK

    # ---- before the snap -------------------------------------------------
    def call(self, play: str) -> None:
        """Choose a play, or another one before the snap."""
        if self.state not in (HUDDLE, SET) or play not in PLAYS:
            return
        self.play, self.state, self.chosen = play, SET, 0
        x = self.spot
        self.holder, self.carrier = (max(0, x - 2), MIDDLE), None
        self.passed = False
        self.receivers = [(x, 5), (x, 1)]
        routes = list(ROUTES[play])
        if self.rng.random() < 0.5:
            routes.reverse()
        self.routes = [name for name, _ in routes]
        self.paths = [[(dx, {"in": inside, "out": -inside}.get(side, 0))
                       for dx, side in path]
                      for (_, path), inside in zip(routes, (-1, 1))]
        self.defense = [] if self.kind == "open" else [
            (x + 1, 2), (x + 1, 4), (x + 3, 5), (x + 3, 1),
            (min(GOAL, x + 10), MIDDLE)]
        self.robot_wait = SNAP
        self.tell("called", play)

    def snap(self) -> None:
        if self.state != SET:
            return
        self.state = LIVE
        beat = BEATS[self.level]
        hold = 1.4 if self.play == RUN else 2.6      # the line blocks
        self.waits = [hold, hold * 1.15, beat, beat * 1.2, beat * 1.1]
        self.step_waits = {self.team: 0.0, 1 - self.team: 0.0}
        self.route_wait, self.passed = RUNNER_STEP, False
        self.fooled = 0.9                # until they see that it is a run
        self.patience = self.rng.uniform(1.0, 2.4)
        self.steps = 0
        self.tell("snap")

    # ---- a play ----------------------------------------------------------
    def hold(self, team: int, way: tuple[int, int]) -> None:
        """The arrows of one team: forward for the offense is +1."""
        fresh = way != (0, 0) and way != self.ways[team]
        self.ways[team] = way
        if self.state == LIVE and fresh:
            self.walk(team)

    def walk(self, team: int) -> None:
        way = self.ways[team]
        if way == (0, 0) or self.step_waits[team] > 0:
            return
        self.step_waits[team] = STEP
        if team == self.team:
            self.carry(way)
        elif self.defense and self.you_defend:
            self.pursue(YOU, way)

    def carry(self, way: tuple[int, int]) -> None:
        x, y = self.holder[0] + way[0], self.holder[1] + way[1]
        if not 0 <= y < ROWS or x < -1:
            self.tell("edge")
            return
        self.holder = x, y
        if (x, y) in self.defense:
            self.tackled()
            return
        self.tell("step", x, y)
        if x >= GOAL:
            self.touchdown()
        elif x == self.target and way[0] > 0:
            self.tell("first down line")

    def pursue(self, i: int, way: tuple[int, int]) -> None:
        x, y = self.defense[i][0] + way[0], self.defense[i][1] + way[1]
        if not 0 <= y < ROWS or not -1 <= x <= GOAL + 1:
            if i == YOU and self.you_defend:
                self.tell("edge")
            return
        if (x, y) in self.defense:
            return
        # On a run the receivers block.
        if (self.play == RUN and self.carrier is None
                and (x, y) in self.receivers):
            return
        self.defense[i] = x, y
        if i == YOU and self.you_defend:
            self.tell("defender step", x, y)
        if (x, y) == self.holder and self.state == LIVE:
            self.tackled()

    def choose(self, receiver: int | None = None) -> None:
        if self.state in (SET, LIVE) and not self.passed:
            self.chosen = 1 - self.chosen if receiver is None else receiver
            self.tell("chosen", self.chosen)

    @property
    def can_pass(self) -> bool:
        return (self.state == LIVE and not self.passed and self.play != RUN
                and self.holder[0] <= self.spot)

    def later(self, i: int, steps: int) -> tuple[int, int]:
        """Where a receiver will be after that many steps of his route."""
        x, y = self.receivers[i]
        for dx, dy in self.paths[i][:steps]:
            x, y = min(GOAL + 1, x + dx), max(0, min(ROWS - 1, y + dy))
        return x, y

    def aim(self, i: int) -> tuple[tuple[int, int], float]:
        """Where the ball and the receiver meet, and the time until then."""
        steps, target = 0, self.receivers[i]
        for _ in range(4):
            far = self.far(self.holder, target)
            steps = round((0.15 + far * BALL_STEP) / RUNNER_STEP)
            target = self.later(i, steps)
        return target, 0.15 + self.far(self.holder, target) * BALL_STEP

    @staticmethod
    def far(a: tuple, b: tuple) -> int:
        return max(abs(a[0] - b[0]), abs(a[1] - b[1]))

    def free(self, i: int) -> bool:
        """Is nobody beside the receiver, or under a pass to him?"""
        target, _ = self.aim(i)
        path = self.path(target)
        return (self.far(self.holder, target) <= FARTHEST
                and not any(self.far(d, self.receivers[i]) <= 1
                            or d in path for d in self.defense))

    def path(self, target: tuple) -> list[tuple]:
        (x, y), far = self.holder, self.far(self.holder, target)
        return [(round(x + (target[0] - x) * i / far),
                 round(y + (target[1] - y) * i / far))
                for i in range(1, far)] if far else []

    def throw(self, receiver: int | None = None) -> None:
        if not self.can_pass:
            if self.state == LIVE:
                self.tell("no pass")
            return
        if receiver is not None:
            self.chosen = receiver
        self.target_at, self.fly = self.aim(self.chosen)
        self.flight = self.path(self.target_at)
        self.flown = 0
        self.air = self.holder
        self.state, self.passed = PASS, True
        if self.far(self.holder, self.target_at) > FARTHEST:
            self.result = "too far"
        else:
            self.result = ""
        self.tell("throw", self.chosen)

    def fly_on(self) -> None:
        if self.flight and self.fly <= (len(self.flight)) * BALL_STEP:
            self.air = self.flight.pop(0)
            self.flown += 1
            self.tell("ball", *self.air)
            if (self.air in self.defense and self.flown > 1
                    and self.rng.random() < IN_THE_WAY):
                self.intercepted(self.air)
                return
        if ran_out(self.fly):
            self.arrive()

    def arrive(self) -> None:
        near = [d for d in self.defense if self.far(d, self.target_at) <= 1]
        self.receivers[self.chosen] = self.target_at
        for _ in near:
            luck = self.rng.random()
            if luck < STOLEN:
                self.intercepted(self.target_at)
                return
            if luck < STOLEN + TIPPED:
                self.result = "broken up"
        if self.result or self.target_at[0] > GOAL:
            self.incomplete(self.result or "out of the end zone")
            return
        self.holder, self.carrier = self.target_at, self.chosen
        self.state = LIVE
        self.tell("caught", *self.holder)
        if self.practice:
            self.finish(True, "caught")
        elif self.holder[0] >= GOAL:
            self.touchdown()
        elif self.holder in self.defense:
            self.tackled()

    # ---- how plays end ---------------------------------------------------
    def finish(self, good: bool, why: str) -> None:
        """One try of the practice."""
        self.tried += 1
        self.good += good if self.kind != "defending" else not good
        self.tell("try", why)
        if self.tried >= TRIES:
            self.state = OVER
            self.tell("practice over")
        else:
            self.possession(self.team, self.start)

    def incomplete(self, why: str) -> None:
        if self.practice:
            self.finish(False, why)
            return
        self.tell("incomplete", why, self.next_down(self.spot))
        self.play_over()

    def intercepted(self, place: tuple) -> None:
        if self.practice:
            self.finish(False, "intercepted")
            return
        spot = GOAL - min(GOAL, place[0])
        self.tell("intercepted")
        self.change(spot if spot > 0 else TOUCHBACK, "interception")
        self.play_over()

    def tackled(self) -> None:
        x, gain = self.holder[0], self.holder[0] - self.spot
        self.longest = max(self.longest, gain * 2)
        if self.practice:
            self.finish(False, "tackled")
            return
        if x <= 0:
            self.scores[1 - self.team] += 2
            self.tell("safety", 1 - self.team)
            self.change(START, "score")
        else:
            sacked = not self.passed and self.play != RUN and gain < 0
            if x >= self.target:
                self.possession(self.team, x)
                result = "first down"
            else:
                result = self.next_down(x)
            self.tell("tackled", gain * 2, result, sacked)
        self.play_over()

    def next_down(self, spot: int) -> str:
        if self.down == 4:
            self.change(max(1, GOAL - spot), "downs")
            return "turnover"
        self.down, self.spot = self.down + 1, spot
        return "down"

    def touchdown(self) -> None:
        self.longest = max(self.longest, (GOAL - self.spot) * 2)
        if self.practice:
            self.finish(True, "caught")
            return
        self.scores[self.team] += 7
        self.tell("touchdown", self.team)
        self.change(START, "score")
        self.play_over()

    def change(self, spot: int, why: str) -> None:
        """The other side gets the ball. Some games end with that."""
        self.rounds += 1
        done = self.kind == "drill" or (
            self.kind == "overtime" and self.rounds % 2 == 0
            and (self.scores[0] != self.scores[1]
                 or self.rounds >= ROUNDS * 2))
        if self.kind == "overtime":
            spot = OVERTIME
        self.possession(1 - self.team, spot)
        if done:
            self.end()

    def end(self) -> None:
        self.state = OVER
        self.tell("game over")

    def play_over(self) -> None:
        if self.state == OVER:
            return
        self.huddle()
        if self.kind == "overtime" or self.clock > 0:
            return
        if self.kind == "drill" or self.quarter == 4:
            self.end()
            return
        self.tell("quarter over", self.quarter)
        self.quarter, self.clock = self.quarter + 1, self.length
        if self.quarter == 3:            # the other side opens the half
            self.possession(1, START)

    # ---- kicks -----------------------------------------------------------
    @property
    def for_goal(self) -> bool:
        return self.spot >= FIELD_GOAL

    @property
    def needed(self) -> int:
        """Lights that a field goal needs from here."""
        return 2 + (GOAL - self.spot) * 2 // 7

    def good_light(self, light: int) -> bool:
        return (self.needed <= light < LIGHTS if self.for_goal
                else 7 <= light < LIGHTS)

    def kick(self) -> None:
        """Start the meter. The second press stops it."""
        if self.state in (HUDDLE, SET) and not self.practice:
            self.state, self.light, self.meter = METER, 1, METER_STEP
            self.tell("meter", 1)
        elif self.state == METER:
            self.boot()

    def boot(self) -> None:
        light = self.light
        self.tell("boot")
        if self.for_goal:
            if self.good_light(light):
                self.scores[self.team] += 3
                self.tell("field goal", self.team)
                self.change(START, "score")
            else:
                self.tell("missed goal", "short" if light < LIGHTS
                          else "wide")
                self.change(max(TOUCHBACK, GOAL - self.spot), "miss")
        else:
            length = 10 if light == LIGHTS else light * 3
            place = GOAL - self.spot - length
            self.tell("punt", length * 2, place <= 0)
            self.change(place if place > 0 else TOUCHBACK, "punt")
        self.play_over()

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        if self.state == METER:
            self.meter -= TICK
            if ran_out(self.meter):
                self.meter, self.light = METER_STEP, self.light + 1
                if self.light > LIGHTS:
                    self.light = LIGHTS
                    self.boot()
                    return
                self.tell("meter", self.light)
        elif self.state in (LIVE, PASS):
            self.play_on()
        if self.team in self.robots and self.state not in (PASS, OVER):
            self.robot_wait -= TICK
            if ran_out(self.robot_wait):
                self.robot()

    def play_on(self) -> None:
        if not self.practice and self.kind != "overtime":
            before, self.clock = self.clock, max(0.0, self.clock - TICK)
            if ran_out(self.clock) and before > 0:
                self.clock = 0.0
                self.tell("buzzer")
            elif self.clock < 10 and int(before) != int(self.clock):
                self.tell("tick")
        self.fooled = max(0.0, self.fooled - TICK)
        self.route_wait -= TICK
        if ran_out(self.route_wait):
            self.route_wait = RUNNER_STEP
            for i in (0, 1):
                if i != self.carrier and not (
                        self.state == PASS and i == self.chosen):
                    self.receivers[i] = self.later(i, 1)
                    self.paths[i] = self.paths[i][1:]
        for team in self.step_waits:
            self.step_waits[team] = max(0.0, self.step_waits[team] - TICK)
        state = self.state
        if state == PASS:
            self.fly -= TICK
            self.fly_on()
        for team in (self.team, 1 - self.team):
            if self.state in (LIVE, PASS) and (
                    team != self.team or self.state == LIVE):
                self.walk(team)
        for i in range(len(self.defense)):
            if self.state not in (LIVE, PASS):
                return
            if i == YOU and self.you_defend:
                continue
            self.waits[i] -= TICK
            if ran_out(self.waits[i]):
                self.waits[i] = (BEATS[self.level]
                                 * (CHASE if self.passed else 1)
                                 * self.rng.uniform(0.9, 1.1))
                self.think(i)

    def think(self, i: int) -> None:
        """One step of a computer defender."""
        me = self.defense[i]
        chase = (self.passed and self.state == LIVE
                 or self.play == RUN and ran_out(self.fooled)
                 or self.holder[0] > self.spot)
        if self.state == PASS:
            goal = self.target_at if self.far(me, self.target_at) <= 2 \
                else self.receivers[i - 2] if 2 <= i < 4 else me
        elif chase or i < 2:             # cut the runner off, if ahead
            x, y = self.holder
            lead = min(2, max(0, (me[0] - x) // 2)) if i > 1 else 0
            goal = x + lead, y
        elif i < 4:                      # it reacts late now and then
            goal = self.receivers[i - 2] if self.rng.random() < 0.75 else me
        else:                            # the safety stays behind them all
            deep = max(x for x, _ in self.receivers)
            goal = min(GOAL, max(deep + 3, self.spot + 8)), round(sum(
                y for _, y in self.receivers) / 2)
        way = ((goal[0] > me[0]) - (goal[0] < me[0]),
               (goal[1] > me[1]) - (goal[1] < me[1]))
        if way != (0, 0):
            self.pursue(i, way)

    # ---- the computer on offense -----------------------------------------
    def robot(self) -> None:
        self.robot_wait = STEP + 0.05
        if self.state == HUDDLE:
            if self.down == 4 and not self.practice and (
                    self.kind != "overtime" or self.for_goal):
                self.kick()
                self.robot_wait = METER_STEP * (min(
                    9, self.needed + 1 if self.for_goal else 8)
                    + self.rng.choice((-2, -1, -0.5, 0, 0, 0)))
            else:
                self.call(self.rng.choice(PLAYS[1:] if self.practice
                                          else PLAYS))
        elif self.state == METER:
            self.boot()
        elif self.state == SET:
            self.snap()
        elif self.can_pass:
            self.patience -= self.robot_wait
            free = [i for i in (0, 1) if self.free(i)]
            if free and self.patience < 1.4:
                self.throw(self.rng.choice(free))
            elif self.patience < -0.8 and self.practice:
                self.throw(self.rng.randrange(2))
            elif self.patience < -0.8:
                self.robot_runs()
        elif self.state == LIVE:
            self.robot_runs()

    def robot_runs(self) -> None:
        def worth(spot):
            value = spot[0] * 1.3
            for d in self.defense:
                ahead = d[0] >= spot[0]
                value -= {0: 9, 1: 3.2, 2: 1.4 if ahead else 0.4,
                          3: 0.6 if ahead else 0}.get(self.far(d, spot), 0)
            return value + self.rng.uniform(0, 0.8)
        x, y = self.holder
        ways = [(dx, dy) for dx in (0, 1) for dy in (-1, 0, 1)
                if (dx, dy) != (0, 0) and 0 <= y + dy < ROWS]
        self.carry(max(ways, key=lambda w: worth((x + w[0], y + w[1]))))
