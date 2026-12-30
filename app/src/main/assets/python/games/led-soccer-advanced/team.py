"""Rules that the new games with teams share: team-mates, passes, steals.

This file is the same in all games that have it. game.py adds the court, the
shots and the score. The attack always goes toward self.goal, and the picture
turns it round. There is no sound, picture or key here.
"""
import random

from engine import TICK, Engine, ran_out

READY, LIVE, PASS, METER = "ready", "live", "pass", "meter"
SHOT, LOOSE, OVER = "shot", "loose", "over"
MOVING = (LIVE, PASS, METER, SHOT, LOOSE)
STEP, MATE_STEP = 0.24, 0.42             # a held arrow, a team-mate
BEATS = (0.62, 0.5, 0.4)                 # the defense: easy, regular, hard
REACH = (0.75, 0.6, 0.48)                # its warning before a steal
STEAL = (0.4, 0.55, 0.7)                 # and how often that works
OFF_BALANCE = 0.9
BALL_STEP = 0.07                         # for each square of a pass
METER_STEP, LIGHTS = 0.1, 10
THINK = 3.4
WAYS = tuple((x, y) for x in (-1, 0, 1) for y in (-1, 0, 1)
             if (x, y) != (0, 0))


def far(a: tuple, b: tuple) -> int:
    """Steps from a to b, diagonal ones too."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def toward(a: tuple, b: tuple) -> tuple[int, int]:
    return ((b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1]))


def path(a: tuple, b: tuple) -> list[tuple]:
    """The squares between a and b, without the ends."""
    n = far(a, b)
    return [(round(a[0] + (b[0] - a[0]) * i / n),
             round(a[1] + (b[1] - a[1]) * i / n)) for i in range(1, n)]


class Team(Engine):
    COLUMNS, ROWS = 9, 7
    goal = (4, 7)                        # just outside the field
    TRIES = 10

    def __init__(self, level=1, robots=(), seed=0) -> None:
        super().__init__()
        self.rng = random.Random(seed)
        self.level, self.robots = level, robots
        self.scores = [0, 0]
        self.good = self.tried = 0
        self.ways = {0: (0, 0), 1: (0, 0)}
        self.team = 0
        self.practice = False
        self.chasers = 1                 # how many go for the ball
        self.steals_on = True

    # ---- each game fills these in ----------------------------------------
    def places(self) -> tuple[list, list]:
        """The attack, and the defense, at the start of a possession."""
        raise NotImplementedError

    def guard(self, i: int) -> tuple:
        """Where defender i wants to be when it does not chase."""
        raise NotImplementedError

    def shoot(self, light: int) -> None:
        raise NotImplementedError

    def fly_shot(self) -> None:
        raise NotImplementedError

    def lost_ball(self, why: str) -> None:
        raise NotImplementedError

    def clocks(self) -> None: ...
    def liking(self, place: tuple) -> float: return 0.0
    def caught(self) -> None: ...
    def robot_shoots(self) -> bool: return False
    def pass_allowed(self, i: int) -> bool: return True

    # ---- where things are ------------------------------------------------
    @property
    def moving(self) -> bool:
        return self.state in MOVING

    @property
    def at(self) -> tuple:
        return self.attack[self.holder]

    @property
    def mates(self) -> list[int]:
        return [i for i in range(len(self.attack)) if i != self.holder]

    @property
    def you_defend(self) -> bool:
        return 1 - self.team not in self.robots and bool(self.defense)

    def inside(self, place: tuple) -> bool:
        return 0 <= place[0] < self.COLUMNS and 0 <= place[1] < self.ROWS

    def lane_open(self, i: int) -> bool:
        """Is no defender under a pass to this team-mate?"""
        spots = path(self.at, self.attack[i])
        return not any(s in self.defense for s in spots)

    def pressure(self, place: tuple) -> int:
        return sum(far(d, place) == 1 for d in self.defense)

    # ---- a possession ----------------------------------------------------
    def set_up(self, team: int) -> None:
        self.team = team
        self.attack, self.defense = self.places()
        self.holder, self.chosen = 0, 1 if len(self.attack) > 1 else 0
        self.you = 0                     # the defender that a person moves
        self.step_waits = {0: 0.0, 1: 0.0}
        self.mate_wait = MATE_STEP
        beat = BEATS[self.level]
        self.waits = [beat * (1 + i / 4) for i in range(len(self.defense))]
        self.reach = [0.0] * len(self.defense)
        self.ball: tuple | None = None
        self.light, self.screen = 0, 0.0
        self.patience = self.rng.uniform(1.2, 3.5)
        self.robot_wait = THINK
        self.state = READY
        self.choose_you()

    def choose_you(self) -> None:
        """A person gets the defender nearest to the ball."""
        if self.defense:
            self.you = min(range(len(self.defense)), key=lambda i: far(
                self.defense[i], self.at))

    def switch(self) -> None:
        """The person on defense takes the next defender."""
        if len(self.defense) > 1:
            self.you = (self.you + 1) % len(self.defense)
            self.tell("switched", self.you)

    def start(self) -> None:
        if self.state == READY:
            self.state = LIVE
            self.tell("start")

    # ---- the players -----------------------------------------------------
    def hold(self, team: int, way: tuple[int, int]) -> None:
        fresh = way != (0, 0) and way != self.ways[team]
        self.ways[team] = way
        if fresh and self.state in (LIVE, LOOSE, PASS, SHOT):
            self.walk(team)

    def walk(self, team: int) -> None:
        way = self.ways[team]
        if way == (0, 0) or self.step_waits[team] > 0:
            return
        if team == self.team:
            if self.state in (LIVE, LOOSE):
                self.step_waits[team] = STEP
                self.carry(way)
        elif self.you_defend:
            self.step_waits[team] = STEP
            self.move_defender(self.you, way)

    def carry(self, way: tuple[int, int]) -> None:
        x, y = self.at
        place = x + way[0], y + way[1]
        if not self.inside(place):
            self.tell("edge")
        elif place in self.defense or place in self.attack:
            self.tell("bump")
        else:
            self.attack[self.holder] = place
            self.tell("step", *place)

    def move_defender(self, i: int, way: tuple[int, int]) -> None:
        x, y = self.defense[i]
        mine = i == self.you and self.you_defend
        # In somebody's way: try to go round.
        for turn in (way, (way[0], 0), (0, way[1])):
            place = x + turn[0], y + turn[1]
            if turn == (0, 0) or not self.may_stand(i, place):
                continue
            if place not in self.defense and place not in self.attack:
                self.defense[i] = place
                self.tell("defender step" if mine else "defender", i)
                return
        if mine:
            self.tell("bump")

    def may_stand(self, i: int, place: tuple) -> bool:
        return self.inside(place)

    def choose(self) -> None:
        """Another team-mate for the next pass."""
        mates = self.mates
        if mates:
            later = [i for i in mates if i > self.chosen]
            self.chosen = later[0] if later else mates[0]
            self.tell("chosen", self.chosen)

    def throw(self, i: int | None = None) -> None:
        if self.state != LIVE or not self.mates:
            return
        if i is None:
            i = self.chosen if self.chosen != self.holder else self.mates[0]
        if not self.pass_allowed(i):
            return
        self.chosen = i
        self.flight = path(self.at, self.attack[i])
        self.state, self.ball, self.fly = PASS, self.at, BALL_STEP
        self.flown = 0
        self.tell("throw", i)

    def fly_pass(self) -> None:
        self.fly = BALL_STEP
        self.flown += 1
        if not self.flight:
            self.holder, self.state, self.ball = self.chosen, LIVE, None
            self.chosen = self.mates[0]
            self.patience = min(self.patience, self.rng.uniform(0.8, 2.5))
            self.reach = [0.0] * len(self.defense)
            self.tell("caught", *self.at)
            self.caught()
            return
        self.ball = self.flight.pop(0)
        if self.ball in self.defense and (self.flown > 1):
            self.tell("stolen")
            self.lost_ball("intercepted")
        else:
            self.tell("ball", *self.ball)

    def try_steal(self, i: int) -> None:
        """A person on defense reaches for the ball."""
        if (self.state not in (LIVE, METER) or not self.defense
                or self.waits[i] > 0):
            return
        if far(self.defense[i], self.at) > 1:
            self.waits[i] = OFF_BALANCE / 2
            self.tell("slip", i)
        else:
            self.steal(i, 0.5)

    def steal(self, i: int, chance: float) -> None:
        self.reach[i] = 0.0
        if self.rng.random() < chance:
            self.tell("stolen")
            self.lost_ball("stolen")
        else:
            self.waits[i] = OFF_BALANCE
            self.tell("slip", i)

    def call_screen(self) -> None:
        """Ask a team-mate to stand in the way of the nearest defender."""
        if self.state == LIVE and self.mates and self.defense:
            self.screen = 2.2
            self.tell("screen")

    # ---- shots and loose balls -------------------------------------------
    def press_shot(self) -> None:
        if self.state == LIVE:
            self.state, self.light, self.meter = METER, 1, METER_STEP
            self.tell("meter", 1)

    def release(self) -> None:
        if self.state == METER:
            light, self.light = self.light, 0
            self.shoot(light)

    def set_loose(self, place: tuple, wait: float = 0.4) -> None:
        self.state, self.ball = LOOSE, place
        self.loose_wait, self.loose_time = wait, 0.0
        self.tell("loose", *place)

    def grab(self) -> None:
        """The first one at a loose ball has it."""
        if self.loose_wait > 0:
            return
        near = [i for i, place in enumerate(self.attack)
                if far(place, self.ball) <= (1 if i == self.holder else 0)]
        if any(d == self.ball for d in self.defense):
            self.tell("stolen")
            self.lost_ball("rebound")
        elif near:
            self.holder = near[0]
            self.chosen = self.mates[0] if self.mates else 0
            self.ball, self.state = None, LIVE
            self.patience = self.rng.uniform(0.4, 1.5)
            self.tell("rebound", *self.at)

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        if self.moving:
            self.clocks()
        if self.moving:
            self.play_on()
        if self.team in self.robots and self.state in (READY, LIVE, METER,
                                                       LOOSE):
            self.robot_wait -= TICK
            if ran_out(self.robot_wait):
                self.robot()

    def play_on(self) -> None:
        for team in (0, 1):
            self.step_waits[team] = max(0.0, self.step_waits[team] - TICK)
        if self.state == METER:
            self.meter -= TICK
            if ran_out(self.meter):
                self.meter, self.light = METER_STEP, self.light + 1
                if self.light > LIGHTS:
                    self.light = LIGHTS
                    self.release()
                    return
                self.tell("meter", self.light)
        elif self.state == PASS:
            self.fly -= TICK
            if ran_out(self.fly):
                self.fly_pass()
        elif self.state == SHOT:
            self.fly_shot()
        elif self.state == LOOSE:
            self.loose_wait -= TICK
            self.loose_time += TICK
            self.grab()
        for team in (self.team, 1 - self.team):
            if self.state in (LIVE, LOOSE, PASS):
                self.walk(team)
        if self.state in (LIVE, PASS, LOOSE):
            self.screen = max(0.0, self.screen - TICK)
            self.mate_wait -= TICK
            if ran_out(self.mate_wait):
                self.mate_wait = MATE_STEP
                self.move_mates()
        self.defend()

    def move_mates(self) -> None:
        for i in self.mates:
            if self.state == PASS and i == self.chosen:
                continue                 # he waits for the ball
            if self.state == LOOSE:
                goal = self.ball
            elif self.screen > 0 and i == self.mates[0]:
                goal = min(self.defense, key=lambda d: far(d, self.at))
            else:
                goal = self.best_place(i)
            place = tuple(a + w for a, w in zip(
                self.attack[i], toward(self.attack[i], goal)))
            if (self.inside(place) and place not in self.attack
                    and place not in self.defense):
                self.attack[i] = place
                self.tell("mate", i)

    def best_place(self, i: int) -> tuple:
        """A step to where a pass can come, away from the others."""
        x, y = self.attack[i]

        def worth(place):
            value = self.liking(place) + self.rng.uniform(0, 0.8)
            value -= 1.2 * self.pressure(place)
            if any(s in self.defense for s in path(self.at, place)):
                value -= 1.6
            for j, other in enumerate(self.attack):
                if j != i:
                    value -= {0: 9, 1: 3, 2: 1.2}.get(far(place, other), 0)
            return value
        spots = [(x + dx, y + dy) for dx, dy in (*WAYS, (0, 0))]
        return max((s for s in spots if self.inside(s) and (
            s == (x, y) or s not in self.defense and s not in self.attack)),
            key=worth)

    def defend(self) -> None:
        if self.state not in (LIVE, PASS, METER, LOOSE):
            return
        order = sorted(range(len(self.defense)), key=lambda i: far(
            self.defense[i], self.ball or self.at))
        for i in range(len(self.defense)):
            self.waits[i] = max(0.0, self.waits[i] - TICK)
            if self.state not in (LIVE, PASS, METER, LOOSE):
                return
            if i == self.you and self.you_defend:
                continue
            if self.reach[i] > 0:        # it warned, and now it reaches
                self.reach[i] -= TICK
                if far(self.defense[i], self.at) > 1:
                    self.reach[i] = 0.0
                    self.waits[i] = OFF_BALANCE / 2
                elif ran_out(self.reach[i]):
                    self.steal(i, STEAL[self.level])
                continue
            if not ran_out(self.waits[i]):
                continue
            self.waits[i] = BEATS[self.level] * self.rng.uniform(0.9, 1.1)
            self.think(i, order.index(i) < self.chasers)

    def think(self, i: int, chase: bool) -> None:
        me, ball = self.defense[i], self.ball or self.at
        if self.state == LOOSE:
            goal = ball
        elif chase:
            if (far(me, self.at) <= 1 and self.state in (LIVE, METER)
                    and self.steals_on):
                self.reach[i] = REACH[self.level]
                self.tell("reach", i)
                return
            goal = ball
        else:
            goal = self.guard(i)
        way = toward(me, goal)
        if way != (0, 0):
            self.move_defender(i, way)

    # ---- the computer on the attack --------------------------------------
    def robot(self) -> None:
        self.robot_wait = STEP + self.rng.uniform(0.05, 0.15)
        if self.state == READY:
            self.start()
        elif self.state == METER:
            self.release()
        elif self.state == LOOSE:
            way = toward(self.at, self.ball)
            if way != (0, 0):
                self.carry(way)
        elif self.state == LIVE:
            self.patience -= self.robot_wait
            if self.robot_shoots():
                self.press_shot()
                self.robot_wait = self.robot_meter()
                return
            open_mates = [i for i in self.mates if self.lane_open(i)
                          and not self.pressure(self.attack[i])]
            if open_mates and (self.pressure(self.at)
                               or self.rng.random() < 0.08):
                self.throw(max(open_mates, key=lambda i: self.liking(
                    self.attack[i])))
            else:
                self.robot_moves()

    def robot_meter(self) -> float:
        """How long the computer holds the shot."""
        return METER_STEP * 5

    def robot_moves(self) -> None:
        x, y = self.at

        def worth(way):
            place = x + way[0], y + way[1]
            return (self.liking(place) * 1.3 - self.pressure(place) * 1.5
                    + self.rng.uniform(0, 1.5))
        ways = [w for w in WAYS if self.inside((x + w[0], y + w[1]))
                and (x + w[0], y + w[1]) not in self.defense
                and (x + w[0], y + w[1]) not in self.attack]
        if ways:
            self.carry(max(ways, key=worth))
