"""Rules of the Football 2 handheld of 1978. No sound, picture or keys here.

The lights are 10 columns and 3 lanes. Columns here count from the offense's
own side, so the picture turns them round for Visitor, who runs to the left.
RESEARCH.md tells where each rule and number comes from.
"""
import random

from engine import TICK, Engine, ran_out

COLUMNS, LANES, MIDDLE = 10, 3, 1
KICKOFF, SWEEP, CATCH = "kickoff", "sweep", "catch"
DEAD, SET, LIVE, PASS, OVER = "dead", "set", "live", "pass", "over"
LINE = 2                                 # the line of scrimmage on the lights
QB = (LINE, MIDDLE)
DEFENSE = ((3, 0), (3, 1), (3, 2), (7, 0), (9, 2))
RECEIVER = (5, MIDDLE)
CHASERS = ((5, 0), (5, 2), (7, 1), (9, 0), (9, 2))    # when a kick comes back
QUARTER = 15.0                           # minutes on the clock
MINUTE = 10.0                            # real seconds for each of them
# Seconds between two steps of the defense. The order is the original's; the
# times are estimates from video.
SPEEDS = {"level 1, PRO 1": 0.75, "level 1, PRO 2": 0.55,
          "level 2, PRO 1": 0.45, "level 2, PRO 2": 0.32}
RECEIVER_STEP, BALL_STEP, FLIGHT = 0.55, 0.09, 1.6
KICKOFF_FROM, TOUCHBACK = 35, 20
KICKOFFS, PUNTS, GOALS = (35, 70), (25, 60), (20, 60)      # yards
BEHIND_POST = 10                         # from the goal line to the posts
THINK, READ = 3.6, 1.0                   # the computer waits before a play


class Football(Engine):
    def __init__(self, speed="level 1, PRO 1", robots=(), seed=0) -> None:
        super().__init__()
        self.rng = random.Random(seed)
        self.speed, self.robots = SPEEDS[speed], robots
        self.scores, self.quarter, self.clock = [0, 0], 1, QUARTER
        self.team = 0                    # who has the ball, or kicks it
        self.ball, self.down, self.target = TOUCHBACK, 1, 30
        self.next = KICKOFF              # after a play: KICKOFF or SET
        self.defense: list[tuple] = []
        self.receiver: tuple | None = None
        self.at = QB
        self.base = 0                    # the yard line of column 0
        self.buzzed = False
        self.longest = 0
        self.wait = self.run_wait = self.fly = self.timer = 0.0
        self.plan = "run"
        self.state = KICKOFF
        self.robot_wait = 2.5

    # ---- where things are ------------------------------------------------
    @property
    def moving(self) -> bool:
        return self.state in (SWEEP, LIVE, PASS)

    @property
    def yard(self) -> int:
        """The runner, in yards from the offense's own goal line."""
        return self.base + self.at[0]

    @property
    def to_go(self) -> int | None:
        return None if self.target >= 100 else self.target - self.ball

    @property
    def side_and_yard(self) -> tuple[int, int]:
        """Which team's half the ball is in, and the yard line there."""
        if self.ball <= 50:
            return self.team, self.ball
        return 1 - self.team, 100 - self.ball

    def ahead(self, lane: int) -> int | None:
        """Yards to the next defender in a lane, or None. 0 is beside."""
        first = 1 if lane == self.at[1] else 0
        for far in range(first, COLUMNS):
            if ((self.at[0] + far) % COLUMNS, lane) in self.defense:
                return far
        return None

    @property
    def can_pass(self) -> bool:
        return (self.state == LIVE and self.receiver is not None
                and self.yard <= self.ball)

    @property
    def open(self) -> bool:
        """Would a pass be caught now?"""
        return self.can_pass and self.pass_ends() == "caught"

    def pass_ends(self) -> str:
        x, lane = self.at
        for column in range(x + 1, COLUMNS):
            if (column, lane) == self.receiver:
                return "caught"
            # Defenders who have come over the line are too close to jump.
            if (column, lane) in self.defense and column > LINE:
                return "intercepted"
        return "incomplete"

    # ---- the keys --------------------------------------------------------
    def set_up(self) -> None:
        """STATUS or SCORE: everybody goes to the line."""
        if self.state != DEAD:
            return
        self.robot_wait = READ
        if self.next == KICKOFF:
            self.state = KICKOFF
            self.receiver, self.defense = None, []
            return
        self.at, self.base = QB, self.ball - LINE
        self.defense, self.receiver = list(DEFENSE), RECEIVER
        self.returning, self.passed, self.steps = False, False, 0
        self.plan = self.choose_plan()
        self.state = SET
        self.tell("set")

    def run(self, ahead: int, side: int = 0) -> None:
        """One press of a RUN key: one yard, or one lane."""
        if self.state in (SET, CATCH):
            if self.state == CATCH:
                self.defense = list(CHASERS)
            self.state = LIVE
            self.wait, self.run_wait = self.beat(), RECEIVER_STEP
        if self.state != LIVE:
            return
        x, lane = self.at[0] + ahead, self.at[1] + side
        if not 0 <= lane < LANES:
            self.tell("edge")
            return
        base = self.base
        if not 0 <= x < COLUMNS:         # the lights go on with the next yards
            base += COLUMNS if x > 0 else -COLUMNS
            x %= COLUMNS
        if (x, lane) in self.defense:
            self.tackled()
            return
        if (x, lane) == self.receiver:   # he makes room
            self.receiver = self.at
        flipped, self.base, self.at = base != self.base, base, (x, lane)
        self.tell("step", x, lane)
        if flipped:
            self.tell("flip")
        if self.yard >= 100:
            self.score(self.team, 7, "touchdown")
        elif (not self.returning and self.yard == self.target
              and ahead > 0):
            self.tell("ten yards")

    def throw(self) -> None:
        if self.can_pass:
            self.state, self.fly = PASS, BALL_STEP
            self.flight = self.at
            self.tell("throw")
        elif self.state in (LIVE, SET):
            self.tell("no pass", self.state == SET)

    def kick(self) -> None:
        """Kickoff, punt or field goal: it depends on where the kicker is."""
        if self.state == KICKOFF:
            self.kind = "kickoff"
        elif self.state == SET:
            self.kind = "punt"
        elif self.state == LIVE and not self.returning and not self.passed \
                and self.yard <= self.ball - 2:
            self.kind = "field goal"
        else:
            if self.state in (LIVE, CATCH):
                self.tell("no kick")
            return
        self.length = self.rng.randint(*{
            "kickoff": KICKOFFS, "punt": PUNTS, "field goal": GOALS}[
                self.kind])
        self.state, self.timer = SWEEP, FLIGHT
        self.receiver = None
        self.tell("kick", self.kind)

    # ---- how plays end ---------------------------------------------------
    def possession(self, team: int, ball: int) -> None:
        self.team, self.ball, self.down = team, ball, 1
        self.target = min(100, ball + 10)
        self.next = SET

    def dead(self) -> None:
        """The play is over, and maybe the quarter."""
        self.state, self.robot_wait = DEAD, THINK
        self.receiver = None
        if self.clock > 0:
            return
        if self.quarter == 4:
            self.state = OVER
            self.tell("game over")
            return
        self.tell("quarter over", self.quarter)
        self.quarter += 1
        self.clock, self.buzzed = QUARTER, False
        if self.quarter == 3:            # Visitor kicks to Home
            self.team, self.next = 1, KICKOFF

    def tackled(self) -> None:
        gain = self.yard - self.ball
        self.longest = max(self.longest, gain)
        if self.yard <= 0:
            self.score(1 - self.team, 2, "safety")
            return
        if self.returning:
            self.possession(self.team, self.yard)
            result = "return"
        elif self.yard >= self.target:
            self.possession(self.team, self.yard)
            result = "first down"
        else:
            result = self.next_down(self.yard)
        self.tell("tackled", gain, result)
        self.dead()

    def next_down(self, yard: int) -> str:
        if self.down == 4:
            self.possession(1 - self.team, 100 - yard)
            return "turnover"
        self.down += 1
        self.ball = yard
        return "down"

    def score(self, team: int, points: int, kind: str) -> None:
        self.scores[team] += points
        self.tell(kind, team)
        # The team that scored kicks off. After a safety the other one does.
        self.team = team if kind != "safety" else 1 - team
        self.next = KICKOFF
        self.dead()

    def land(self) -> None:
        """The kicked ball comes down."""
        if self.kind == "field goal":
            if self.length >= 100 - self.ball + BEHIND_POST:
                self.score(self.team, 3, "field goal")
                return
            self.tell("missed goal")
            self.possession(1 - self.team, TOUCHBACK)
            self.dead()
            return
        start = KICKOFF_FROM if self.kind == "kickoff" else self.ball
        place = 100 - start - self.length
        if place <= 0:
            self.possession(1 - self.team, TOUCHBACK)
            self.tell("touchback")
            self.dead()
            return
        self.possession(1 - self.team, place)
        self.returning, self.passed, self.steps = True, False, 0
        self.at, self.base = QB, place - LINE
        self.defense, self.state = [], CATCH
        self.plan, self.robot_wait = "run", 1.2
        self.tell("caught kick", self.length)

    def fly_on(self) -> None:
        x, lane = self.flight[0] + 1, self.flight[1]
        if x >= COLUMNS:
            result = self.next_down(self.ball)
            self.tell("incomplete", result)
            self.dead()
        elif (x, lane) == self.receiver:
            self.at, self.receiver, self.passed = (x, lane), None, True
            self.state = LIVE
            self.tell("caught", x, lane)
            if self.yard >= 100:
                self.score(self.team, 7, "touchdown")
        elif (x, lane) in self.defense and x > LINE:
            place = 100 - (self.base + x)
            self.possession(1 - self.team,
                            place if place > 0 else TOUCHBACK)
            self.tell("intercepted")
            self.dead()
        else:
            self.flight, self.fly = (x, lane), BALL_STEP
            self.tell("ball", x, lane)

    # ---- time ------------------------------------------------------------
    def beat(self) -> float:
        return self.speed * self.rng.uniform(0.9, 1.1)

    def tick(self) -> None:
        if self.state == SWEEP:
            self.timer -= TICK
            if ran_out(self.timer):
                self.land()
            return
        if self.state in (LIVE, PASS):
            before = self.clock
            self.clock = max(0.0, self.clock - TICK / MINUTE)
            if ran_out(self.clock):
                self.clock = 0.0
                if not self.buzzed:      # the play may still be finished
                    self.buzzed = True
                    self.tell("buzzer")
            elif int(before * 10 + 1e-6) != int(self.clock * 10 + 1e-6):
                self.tell("tick")
        if self.state == PASS:
            self.fly -= TICK
            if ran_out(self.fly):
                self.fly_on()
        elif self.state == LIVE:
            self.run_wait -= TICK
            if ran_out(self.run_wait):
                self.run_wait = RECEIVER_STEP
                self.move_receiver()
            self.wait -= TICK
            if ran_out(self.wait):
                self.wait = self.beat()
                self.move_defense()
        if self.team in self.robots and self.state not in (
                SWEEP, PASS, OVER):
            self.robot_wait -= TICK
            if ran_out(self.robot_wait):
                self.robot()

    def move_receiver(self) -> None:
        """He runs about downfield, away from the defenders."""
        if self.receiver is None:
            return
        x, lane = self.receiver
        free = [spot for spot in ((x + 1, lane), (x - 1, lane), (x, lane - 1),
                                  (x, lane + 1))
                if LINE + 2 <= spot[0] < COLUMNS and 0 <= spot[1] < LANES
                and spot not in self.defense and spot != self.at]
        if free:
            self.receiver = self.rng.choice(free)
            self.tell("receiver")

    def move_defense(self) -> None:
        """One of them, by chance, takes a step toward the ball."""
        i = self.rng.randrange(len(self.defense))
        x, lane = self.defense[i]
        steps = []
        if lane != self.at[1]:
            steps.append((x, lane + (1 if self.at[1] > lane else -1)))
        if x != self.at[0]:
            steps.append((x + (1 if self.at[0] > x else -1), lane))
        spot = self.rng.choice(steps)
        if spot == self.at:
            self.defense[i] = spot
            self.tackled()
        elif spot not in self.defense and spot != self.receiver:
            self.defense[i] = spot
            self.tell("defense")

    # ---- the computer as a player ------------------------------------------
    def choose_plan(self) -> str:
        if self.down == 4:
            return "goal" if 100 - self.ball <= 35 else "punt"
        return self.rng.choice(("run", "pass"))

    def robot(self) -> None:
        """It presses the same keys as a person, not faster than one."""
        self.robot_wait = self.rng.uniform(0.24, 0.42)
        if self.state == DEAD:
            self.set_up()
        elif self.state == KICKOFF or (
                self.state == SET and self.plan == "punt") or (
                self.plan == "goal" and self.yard <= self.ball - 2):
            self.kick()
        elif self.plan == "goal":
            self.run(-1)
        elif self.plan == "pass" and (self.state == SET or self.can_pass):
            self.robot_passes()
        else:
            self.robot_runs()

    def robot_passes(self) -> None:
        if self.open and self.rng.random() < 0.6:
            self.throw()
        elif self.state == SET or self.yard > self.ball - 3 > 0:
            self.run(-1)
        elif self.rng.random() < 0.15:
            self.plan = "run"
        elif self.receiver and self.receiver[1] != self.at[1]:
            side = 1 if self.receiver[1] > self.at[1] else -1
            if (self.at[0], self.at[1] + side) not in self.defense:
                self.run(0, side)

    def robot_runs(self) -> None:
        """Go where the way is long and nobody is near."""
        x, lane = self.at
        # It loses patience, and does not run back over and over.
        best, most = None, self.worth(self.at) - 0.4 - self.steps * 0.08
        self.steps += 1
        for ahead, side in ((1, 0), (0, 1), (0, -1), (-1, 0)):
            spot = (x + ahead) % COLUMNS, lane + side
            if (not 0 <= spot[1] < LANES or spot in self.defense
                    or self.yard + ahead <= 0
                    or ahead < 0 and (x == 0 or self.steps > 8)):
                continue
            worth = self.worth(spot) + ahead * (
                1.2 + self.steps * 0.08) + self.rng.uniform(0, 0.5)
            if worth > most:
                best, most = (ahead, side), worth
        if best:
            self.run(*best)

    def worth(self, spot: tuple) -> float:
        x, lane = spot
        worth = 0.0
        for column, row in self.defense:
            far = abs(column - x) + abs(row - lane)
            worth -= {0: 9, 1: 3, 2: 0.8}.get(far, 0)
            if row == lane and 0 < column - x < 5:
                worth -= (5 - (column - x)) * 0.35
        return worth
