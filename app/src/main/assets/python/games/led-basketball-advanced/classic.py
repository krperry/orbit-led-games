"""Rules of the Basketball 2 handheld of 1979. No sound, picture or keys.

The court is 7 columns and 5 rows, and the basket is over the middle of the
top row. The places, zones and chances are those of the patent of the
original; see RESEARCH.md.
"""
import random

from engine import TICK, Engine, ran_out

COLUMNS, ROWS = 7, 5
BASKET = (3, 4)
CHOOSE, READY, LIVE = "choose", "ready", "live"
PASS, SHOT, LOOSE = "pass", "shot", "loose"
FOUL, DEAD, OVER = "foul", "dead", "over"
MOVING = (LIVE, PASS, SHOT, LOOSE)
MAN, ZONE, PRESS = "man", "zone", "press"
DEFENSES = (MAN, ZONE, PRESS)
START = (3, 0)
SPOTS = ((1, 2), (5, 2), (3, 1), (2, 4), (4, 4))    # of D0 to D4
ZONES = (((0, 3), (0, 2)), ((3, 6), (0, 2)), ((2, 4), (2, 4)),
         ((0, 2), (2, 4)), ((4, 6), (2, 4)))
MAN_ZONE_2 = ((3, 3), (1, 4))            # the middle one plays man to man
RED, YELLOW, GREEN = "red", "yellow", "green"
FOULS = {GREEN: 1 / 16, YELLOW: 1 / 8, RED: 1 / 4}
POINTS = {**{(x, 4): 2 for x in range(1, 6)}, (0, 4): 3, (6, 4): 3,
          (2, 3): 2, (3, 3): 2, (4, 3): 2, (1, 2): 2, (3, 2): 2, (5, 2): 2,
          (3, 1): 2, (0, 1): 3, (6, 1): 3, (3, 0): 3}
# How the receiver runs, by the place of the ball, from row 4 to row 0.
PATTERNS = ((4, 4, 3, 3, 3, 5, 5), (4, 4, 3, 3, 3, 5, 5),
            (4, 4, 0, 0, 0, 5, 5), (1, 1, 0, 0, 0, 2, 2),
            (1, 1, 0, 0, 0, 2, 2))
ROUTES = (
    ((1, 4), (2, 4), (3, 4), (4, 4), (5, 4), (4, 4), (3, 4), (2, 4)),
    ((1, 1), (2, 1)), ((4, 1), (5, 1)),
    ((1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (4, 1), (3, 1), (2, 1)),
    ((3, 4), (3, 3), (4, 3), (5, 3), (5, 4), (4, 4)),
    ((3, 4), (3, 3), (2, 3), (1, 3), (1, 4), (2, 4)))
SECOND = 0.7                             # real time for one of the clock's
MINUTE = 15 * SECOND                     # both measured in a video
QUARTER, OVERTIME, OVERTIMES = 12.0, 5.0, 10
SHOT_CLOCK, KEY_SECONDS = 24, 3
# Seconds between two moves of the defense: estimates from video.
SPEEDS = {"high school": 0.6, "college": 0.45, "all-star": 0.34,
          "professional": 0.25}
RECEIVER_STEP, BALL_STEP = 0.5, 0.12
GOOD_THROW = 0.8                         # "most of them will go in"
THINK = 3.6


def area(place: tuple) -> str:
    x, y = place
    if 2 <= x <= 4 and y >= 2:
        return RED
    return YELLOW if 1 <= x <= 5 and y >= 1 else GREEN


def line(a: tuple, b: tuple) -> tuple | None:
    """The straight or diagonal way from a to b, or None."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    if (dx, dy) == (0, 0) or not (dx == 0 or dy == 0 or abs(dx) == abs(dy)):
        return None
    return (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)


def nearest_way(a: tuple, b: tuple) -> tuple:
    """The one of the eight ways that points best from a to b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    if abs(dx) > 2 * abs(dy):
        dy = 0
    elif abs(dy) > 2 * abs(dx):
        dx = 0
    return (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)


class Basketball(Engine):
    def __init__(self, speed="college", robots=(), seed=0) -> None:
        super().__init__()
        self.rng = random.Random(seed)
        self.beat, self.robots = SPEEDS[speed], robots
        self.scores, self.quarter, self.clock = [0, 0], 1, QUARTER
        self.defense_kind = ZONE
        self.possession(1)               # Visitor starts

    # ---- where things are ------------------------------------------------
    @property
    def moving(self) -> bool:
        return self.state in MOVING

    @property
    def points(self) -> int:
        """What a shot from here is worth, or 0 if it cannot go in."""
        return POINTS.get(self.at, 0)

    def lane(self, a: tuple, b: tuple) -> list[tuple]:
        """The places between two on one line, without the ends."""
        way, spots = line(a, b), []
        if way:
            x, y = a[0] + way[0], a[1] + way[1]
            while (x, y) != b:
                spots.append((x, y))
                x, y = x + way[0], y + way[1]
        return spots

    @property
    def open_shot(self) -> bool:
        return self.state == LIVE and bool(self.points) and not any(
            spot in self.defense for spot in self.lane(self.at, BASKET)) \
            and (self.at == BASKET or BASKET not in self.defense)

    @property
    def open_pass(self) -> bool:
        """Would the receiver get the ball if he stood still?"""
        if self.state != LIVE or not line(self.at, self.mate):
            return False
        return not any(spot in self.defense for spot in
                       self.lane(self.at, self.mate)[1:])

    # ---- a possession ----------------------------------------------------
    def possession(self, team: int) -> None:
        """The other side chooses its defense, then this team starts."""
        self.team, self.state = team, CHOOSE
        self.at, self.mate = START, (0 if team else 6, 0)
        self.defense = list(SPOTS)
        self.shot_clock = float(SHOT_CLOCK)
        self.key_time = 0.0
        self.ball: tuple | None = None
        self.route: list[tuple] = []
        self.route_kind = -1
        self.wait, self.run_wait = self.beat, RECEIVER_STEP
        self.robot_wait = THINK
        self.fouled = False
        if 1 - team in self.robots:
            self.set_defense(self.rng.choice(DEFENSES))

    def set_defense(self, kind: str) -> None:
        if self.state == CHOOSE and kind in DEFENSES:
            self.defense_kind = kind
            self.state, self.robot_wait = READY, THINK
            self.tell("defense set")

    def start(self) -> None:
        if self.state == READY:
            self.state = LIVE
            self.tell("start")

    def step(self, way: tuple[int, int]) -> None:
        """One press of the arrows, also of two at once."""
        self.start()
        if self.state != LIVE:
            return
        place = self.at[0] + way[0], self.at[1] + way[1]
        if not (0 <= place[0] < COLUMNS and 0 <= place[1] < ROWS):
            self.tell("edge")
        elif place in self.defense or place == self.mate:
            self.tell("bump")
        else:
            self.at = place
            self.tell("step", *place)

    def throw(self) -> None:
        """Pass toward the receiver, in one of eight ways."""
        self.start()
        if self.state == LIVE:
            self.way = nearest_way(self.at, self.mate)
            self.state, self.ball, self.fly = PASS, self.at, BALL_STEP
            self.flown = 0
            self.tell("throw")

    def shoot(self) -> None:
        if self.state == FOUL:
            self.free_throw()
            return
        self.start()
        if self.state != LIVE:
            return
        self.worth = self.points
        self.state, self.ball, self.fly = SHOT, self.at, BALL_STEP
        self.shot_clock = float(SHOT_CLOCK)
        # A foul may come only while a shot is made.
        self.fouled = self.rng.random() < FOULS[area(self.at)]
        self.path = self.lane(self.at, BASKET) if self.worth else []
        if self.worth and self.at != BASKET:
            self.path.append(BASKET)
        self.tell("shoot", self.worth)

    # ---- what comes of it ------------------------------------------------
    def fly_pass(self) -> None:
        place = self.ball[0] + self.way[0], self.ball[1] + self.way[1]
        self.flown += 1
        if not (0 <= place[0] < COLUMNS and 0 <= place[1] < ROWS):
            self.turnover("out")
        elif place == self.mate:
            self.at, self.mate, self.ball = place, self.at, None
            self.route_kind, self.state = -1, LIVE
            self.tell("caught", *place)
        elif place in self.defense and self.flown > 1:
            self.turnover("stolen")
        else:
            self.ball = place
            self.tell("ball", *place)

    def fly_shot(self) -> None:
        if not self.worth:               # from here it never goes in
            self.after_shot(False)
        elif not self.path:
            self.after_shot(True)
        elif self.path[0] in self.defense and not self.fouled:
            self.ball = self.path[0]
            self.tell("blocked")
            self.set_loose(self.ball)
        else:
            self.ball = self.path.pop(0)
            if not self.path:
                # The last light is the basket itself.
                self.after_shot(not self.fouled or self.rng.random() < 0.5)
            else:
                self.tell("ball", *self.ball)

    def after_shot(self, good: bool) -> None:
        if good:
            self.scores[self.team] += self.worth
            self.tell("basket", self.team, self.worth)
        if self.fouled:
            self.throws = 1 if good else 2
            self.fouled = False
            self.state, self.robot_wait = FOUL, THINK
            # The formation for a free throw; the picture shows it.
            x = 6 if self.team else 0
            self.at, self.mate = (3, 1), (abs(x - 5), 2)
            self.defense = [(abs(x - c), r) for c, r in (
                (5, 4), (5, 3), (1, 4), (1, 3), (1, 2))]
            self.ball = None
            self.tell("foul", self.throws)
        elif good:
            self.end_of_play(1 - self.team)
        else:
            self.tell("missed")
            self.set_loose(BASKET)

    def free_throw(self) -> None:
        self.throws -= 1
        good = self.rng.random() < GOOD_THROW
        if good:
            self.scores[self.team] += 1
        self.tell("free throw", good, self.throws)
        self.robot_wait = 2.4
        if self.throws:
            return
        if good:
            self.end_of_play(1 - self.team)
        else:                            # it bounces back into play
            self.set_loose((3, 3))
            self.mate_reset()

    def mate_reset(self) -> None:
        self.route_kind, self.route = -1, []
        self.shot_clock, self.key_time = float(SHOT_CLOCK), 0.0

    def set_loose(self, place: tuple) -> None:
        self.state, self.ball = LOOSE, place
        self.fly = BALL_STEP * 2
        self.robot_wait = 0.3

    def fly_loose(self) -> None:
        """The first one that touches the ball has it."""
        self.fly = 0.35
        if self.ball in (self.at, self.mate):
            if self.ball == self.mate:
                self.at, self.mate = self.mate, self.at
            self.ball, self.state, self.route_kind = None, LIVE, -1
            self.robot_wait = 0.4
            self.tell("rebound", *self.at)
            return
        if self.ball in self.defense:
            self.turnover("rebound")
            return
        x, y = self.ball
        spots = [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0)
                 if (dx, dy) != (0, 0) and 0 <= x + dx < COLUMNS
                 and 0 <= y + dy]
        if spots:
            self.ball = self.rng.choice(spots)
            self.tell("loose", *self.ball)
        else:
            self.turnover("rebound")

    def run_loose(self, way: tuple) -> None:
        """Anyone may run for the ball: here the one with the arrows."""
        place = self.at[0] + way[0], self.at[1] + way[1]
        if (0 <= place[0] < COLUMNS and 0 <= place[1] < ROWS
                and place not in self.defense and place != self.mate):
            self.at = place
            self.tell("step", *place)
            if place == self.ball:
                self.fly_loose()
        else:
            self.tell("bump")

    def turnover(self, why: str) -> None:
        self.tell("turnover", why)
        self.end_of_play(1 - self.team)

    def end_of_play(self, team: int) -> None:
        self.ball = None
        self.possession(team)

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        if self.moving:
            self.run_clock()
        if self.state in MOVING:
            self.play_on()
        if self.team in self.robots and self.state in (
                READY, LIVE, FOUL, LOOSE):
            self.robot_wait -= TICK
            if ran_out(self.robot_wait):
                self.robot()

    def run_clock(self) -> None:
        self.clock -= TICK / MINUTE
        if ran_out(self.clock):
            self.clock = 0.0
            self.quarter_over()
            return
        if self.state != LIVE:
            return
        before = self.shot_clock
        self.shot_clock -= TICK / SECOND
        if ran_out(self.shot_clock):
            self.turnover("24 seconds")
            return
        if int(before) != int(self.shot_clock):
            self.tell("second", int(before))
        # The three seconds in the key, for the one with the ball.
        self.key_time = self.key_time + TICK / SECOND \
            if area(self.at) == RED else 0.0
        if self.key_time > KEY_SECONDS:
            self.turnover("3 seconds")

    def quarter_over(self) -> None:
        a, b = self.scores
        if self.quarter >= 4 and (a != b or self.quarter
                                  == 4 + OVERTIMES):
            self.state = OVER
            self.tell("game over")
            return
        self.quarter += 1
        self.clock = QUARTER if self.quarter <= 4 else OVERTIME
        self.tell("quarter over", self.quarter - 1)
        self.possession(self.quarter % 2)

    def play_on(self) -> None:
        if self.state in (PASS, SHOT, LOOSE):
            self.fly -= TICK
            if ran_out(self.fly):
                self.fly = BALL_STEP
                {PASS: self.fly_pass, SHOT: self.fly_shot,
                 LOOSE: self.fly_loose}[self.state]()
        if self.state not in (LIVE, PASS):
            return
        self.run_wait -= TICK
        if ran_out(self.run_wait):
            self.run_wait = RECEIVER_STEP
            self.move_mate()
        self.wait -= TICK
        if ran_out(self.wait):
            self.wait = self.beat * self.rng.uniform(0.9, 1.1)
            self.move_defense()

    # ---- the receiver ------------------------------------------------------
    def move_mate(self) -> None:
        if self.state == PASS and self.ball:
            goal = self.ball
        else:
            kind = PATTERNS[ROWS - 1 - self.at[1]][self.at[0]]
            # It finishes one round of a route before it takes another.
            if self.route_kind < 0 or (kind != self.route_kind
                                       and not self.route):
                self.route_kind, self.route = kind, []
            if not self.route:
                self.route = list(ROUTES[self.route_kind])
            if self.mate == self.route[0]:
                self.route.pop(0)
                if not self.route:
                    return
            goal = self.route[0]
        place = tuple(m + (g > m) - (g < m) for m, g in zip(self.mate, goal))
        if place not in self.defense and place not in (self.at, self.mate):
            self.mate = place
            self.tell("mate")
        elif self.route and self.state == LIVE:
            self.route.pop(0)            # blocked: skip this part

    # ---- the defense -------------------------------------------------------
    def middle(self, a: tuple, b: tuple) -> tuple[float, float]:
        return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2

    def move_defense(self) -> None:
        """One of the five, by chance, moves as its kind of defense says."""
        i = self.rng.randrange(5)
        me = self.defense[i]
        ball = self.ball or self.at
        zone: tuple | None = ZONES[i]
        goal = self.middle(ball, BASKET)
        if self.defense_kind == PRESS:
            zone = None
            if i == 0:
                goal = self.middle(ball, self.mate)
        elif self.defense_kind == MAN and i < 2:
            zone = None
        else:
            if self.defense_kind == MAN and i == 2:
                zone = MAN_ZONE_2
            where, luck = area(ball), self.rng.random()
            if where == RED or where == YELLOW and luck < 1 / 8:
                goal = BASKET            # to block a shot
            elif where == GREEN and luck < 1 / 4:
                goal = (me[0] + self.rng.choice((-1, 1)),
                        me[1] + self.rng.choice((-1, 0, 1)))
        place = tuple(m + (g - m > 0.4) - (g - m < -0.4)
                      for m, g in zip(me, goal))
        if zone and not all(low <= p <= high for p, (low, high)
                            in zip(place, zone)):
            return
        if (0 <= place[0] < COLUMNS and 0 <= place[1] < ROWS
                and place not in self.defense
                and place not in (self.at, self.mate)):
            self.defense[i] = place
            self.tell("defender")

    # ---- the computer as a player --------------------------------------------
    def robot(self) -> None:
        self.robot_wait = self.rng.uniform(0.6, 1.0)
        if self.state == FOUL:
            self.shoot()
        elif self.state == LOOSE:
            way = tuple((b > a) - (b < a) for a, b in zip(self.at,
                                                          self.ball))
            if way != (0, 0):
                self.run_loose(way)
        elif self.open_shot and self.rng.random() < 0.4:
            self.shoot()
        elif self.open_pass and self.rng.random() < 0.25:
            self.throw()
        else:
            self.robot_moves()

    def robot_moves(self) -> None:
        def worth(place):
            value = 0.0
            if place in POINTS:
                value += POINTS[place] * (0.5 if any(
                    s in self.defense for s in self.lane(place, BASKET))
                    else 2)
            value -= abs(place[0] - 3) * 0.2 + (4 - place[1]) * 0.3
            if self.key_time > 1.5 and area(place) == RED:
                value -= 6
            return value + self.rng.uniform(0, 2.5)
        ways = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                if (dx, dy) != (0, 0)]
        ways = [w for w in ways if 0 <= self.at[0] + w[0] < COLUMNS
                and 0 <= self.at[1] + w[1] < ROWS
                and (self.at[0] + w[0], self.at[1] + w[1])
                not in (*self.defense, self.mate)]
        if ways:
            self.step(max(ways, key=lambda w: worth(
                (self.at[0] + w[0], self.at[1] + w[1]))))
