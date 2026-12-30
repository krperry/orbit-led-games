"""Rules of the Soccer 2 handheld of 1979. No sound, picture or keys here.

The lights show one of nine sections of the field, 7 columns by 5 rows. Here
the attack always goes to the right: section 9 is its own goal and 1 the
other one. The picture turns this round for Home, who runs to the left. The
places and chances are those of the patent; see RESEARCH.md.
"""
import random

from engine import TICK, Engine, ran_out

COLUMNS, ROWS, SECTIONS, CENTER = 7, 5, 9, 2
READY, LIVE, FLY, LOOSE, OVER = "ready", "live", "fly", "loose", "over"
MOVING = (LIVE, FLY, LOOSE)
ROOKIE, PRO = "rookie", "pro"
KICKOFF, GOAL_KICK, CORNER = "kickoff", "goal kick", "corner kick"
THROW_IN, TURNOVER = "throw-in", "turnover"
FORMATIONS = {
    KICKOFF: ((3, 2), (3, 1), ((4, 4), (5, 3), (5, 2), (5, 1), (4, 0))),
    GOAL_KICK: ((0, 2), (2, 2), ((2, 4), (2, 3), (3, 2), (2, 1), (2, 0))),
    CORNER: ((6, 0), (6, 1), ((4, 4), (4, 3), (3, 2), (4, 1), (4, 0)))}
KEEPER = (6, 2)
MINUTE = 10.0                            # real seconds for one of the clock's
HALVES = {"45 minutes": 45, "20 minutes": 20, "10 minutes": 10}
SPEEDS = {"1": 1.0, "2": 0.5}            # seconds between moves of a defense
TAKES = {"1": 1 / 16, "2": 1 / 8}        # a touch that takes the ball
MATE_STEP = 1.0
BALL_STEP = {"low": 0.16, "high": 0.24}
THINK = 3.2


def direction(a: tuple, b: tuple) -> tuple[int, int]:
    """The one of the eight ways that points best from a to b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    if abs(dx) > 2 * abs(dy):
        dy = 0
    elif abs(dy) > 2 * abs(dx):
        dx = 0
    return (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)


def distance(a: tuple, b: tuple) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class Soccer(Engine):
    def __init__(self, game=ROOKIE, speed="1", half=45, robots=(),
                 seed=0) -> None:
        super().__init__()
        self.rng = random.Random(seed)
        self.pro, self.speed, self.robots = game == PRO, speed, robots
        self.scores, self.half = [0, 0], 1
        self.minutes = self.clock = float(half)
        self.set_up(1, KICKOFF)          # Visitor starts

    # ---- where things are ------------------------------------------------
    @property
    def moving(self) -> bool:
        return self.state in MOVING

    @property
    def taken(self) -> tuple:
        """Where defenders stand, with the goalkeeper."""
        return (*self.defense, *((self.keeper,) if self.keeper else ()))

    def line(self, start: tuple, way: tuple) -> list[tuple]:
        """The lights that a ball passes in this section."""
        spots, (x, y) = [], start
        while way != (0, 0):
            x, y = x + way[0], y + way[1]
            if not (0 <= x < COLUMNS and 0 <= y < ROWS):
                break
            spots.append((x, y))
        return spots

    @property
    def shot_way(self) -> tuple[int, int]:
        y = self.at[1]
        return 1, (y < CENTER) - (y > CENTER)

    @property
    def shot_place(self) -> bool:
        """Does a shot from here lead into the goal?"""
        if self.section != 1:
            return False
        line = self.line(self.at, self.shot_way)
        return self.at == KEEPER or bool(line) and line[-1] == KEEPER

    @property
    def open_shot(self) -> bool:
        return self.state == LIVE and self.shot_place and not any(
            spot in self.taken for spot in self.line(self.at,
                                                     self.shot_way))

    @property
    def open_pass(self) -> bool:
        """Would a low pass get to the team-mate, if he stood still?"""
        if self.state not in (LIVE, READY):
            return False
        for spot in self.line(self.at, direction(self.at, self.mate)):
            if spot == self.mate:
                return True
            if spot in self.taken:
                return False
        return False

    # ---- how play starts -------------------------------------------------
    def set_up(self, team: int, kind: str, x: int = 3,
               top: bool = False, section: int = 5) -> None:
        self.team, self.kind = team, kind
        self.section = {KICKOFF: 5, GOAL_KICK: 9, CORNER: 1}.get(kind,
                                                                 section)
        if kind == THROW_IN:
            x = max(0, min(COLUMNS - 1, x))
            at, mate = (x, 0), (x, 1)
            middle = max(2, min(COLUMNS - 3, x))
            defense = [(middle - 1, 2), (middle, 2), (middle + 1, 2),
                       (middle - 2, 1), (middle + 2, 1)]
            defense = [d for d in defense if d != mate] + [
                (middle, 3)] * (mate in defense)
        else:
            at, mate, defense = FORMATIONS[kind]
        if top:
            at, mate = (at[0], 4 - at[1]), (mate[0], 4 - mate[1])
            defense = [(c, 4 - r) for c, r in defense]
        self.stand(at, mate, list(defense))

    def stand(self, at, mate, defense) -> None:
        self.at, self.mate, self.defense = at, mate, defense
        self.keeper = KEEPER if self.section == 1 else None
        if self.keeper in self.defense:
            self.defense[self.defense.index(KEEPER)] = (5, 2) \
                if (5, 2) not in (*defense, at, mate) else (4, 2)
        self.high = self.with_mate = False
        self.ball: tuple | None = None
        self.turns = 0                   # of the team-mate's zigzag
        self.wait, self.mate_wait = SPEEDS[self.speed], MATE_STEP
        self.state, self.robot_wait = READY, THINK
        self.tell("ready", self.kind)

    def turnover(self, taker: tuple) -> None:
        """The defender at this place goes on with the ball."""
        if taker == self.keeper:
            self.tell("lost", "keeper")
            self.set_up(1 - self.team, GOAL_KICK)
            return
        self.tell("lost", "taken")
        others = [d for d in self.defense if d != taker]
        others.sort(key=lambda d: distance(d, taker))
        mate = others.pop(0)
        old = [p for p in (self.at, self.mate) if p not in (taker, mate,
                                                            *others)]
        free = [(3, y) for y in range(ROWS) if (3, y) not in (
            taker, mate, *others, *old)]
        old += free[:5 - len(others) - len(old)]

        def turn(place):
            return COLUMNS - 1 - place[0], place[1]
        self.team, self.kind = 1 - self.team, TURNOVER
        self.section = SECTIONS + 1 - self.section
        self.stand(turn(taker), turn(mate), [turn(p) for p in (*others,
                                                               *old)])

    # ---- the keys --------------------------------------------------------
    def step(self, way: tuple[int, int]) -> None:
        if self.state == READY:
            if self.kind != TURNOVER:
                self.tell("pass first")
                return
            self.state = LIVE
        if self.state == LIVE and not self.with_mate:
            self.dribble(way)
        elif self.state == FLY and self.passing or self.state == LIVE:
            place = self.near(self.mate, way)
            if place and place != self.at:
                self.mate = place
                self.tell("mate step", *place)
        elif self.state == LOOSE:
            place = self.near(self.at, way)
            if place:
                if place == self.mate:
                    self.mate = self.at
                self.at = place
                self.tell("step", *place)
                self.touch_loose()

    def near(self, place: tuple, way: tuple) -> tuple | None:
        spot = place[0] + way[0], place[1] + way[1]
        if not (0 <= spot[0] < COLUMNS and 0 <= spot[1] < ROWS):
            self.tell("edge")
            return None
        if spot in self.taken:
            self.tell("bump")
            return None
        return spot

    def dribble(self, way: tuple[int, int]) -> None:
        x, y = self.at[0] + way[0], self.at[1] + way[1]
        if not 0 <= y < ROWS or x < 0 and self.section == SECTIONS:
            self.tell("edge")
            return
        if x >= COLUMNS and self.section == 1:
            self.tell("lost", "carried out")     # it must be kicked in
            self.set_up(1 - self.team, GOAL_KICK)
            return
        if 0 <= x < COLUMNS:
            if (x, y) in self.taken:
                self.contact((x, y))
                return
            if (x, y) == self.mate:
                self.mate = self.at
        else:                            # on to the next section
            self.scroll(1 if x > 0 else -1)
            x %= COLUMNS
            if (x, y) in self.taken:
                self.defense = [d for d in self.defense if d != (x, y)] + [
                    self.free_spot((x, y))]
            if (x, y) == self.mate:
                self.mate = self.free_spot((x, y))
        self.at = x, y
        self.tell("step", x, y)

    def scroll(self, way: int) -> None:
        self.section -= way
        self.keeper = KEEPER if self.section == 1 else None
        if self.keeper in self.defense:
            self.defense[self.defense.index(KEEPER)] = self.free_spot(KEEPER)
        if self.mate == self.keeper:
            self.mate = self.free_spot(KEEPER)
        self.tell("section", self.section)

    def free_spot(self, near: tuple) -> tuple:
        spots = [(x, y) for x in range(COLUMNS) for y in range(ROWS)
                 if (x, y) not in (*self.taken, self.at, self.mate, near,
                                   KEEPER)]
        return min(spots, key=lambda s: (distance(s, near), s))

    def change_kick(self) -> None:
        if self.state in (READY, LIVE):
            self.high = not self.high
            self.tell("kick kind", self.high)

    def change_man(self) -> None:
        """TEAMMATE: the arrows move the receiver, in the pro game."""
        if self.pro and self.state == LIVE:
            self.with_mate = not self.with_mate
            self.tell("man", self.with_mate)

    def throw(self) -> None:
        if self.state in (READY, LIVE):
            self.launch(direction(self.at, self.mate), True)

    def shoot(self) -> None:
        if self.state == READY and not self.pro \
                or self.state not in (READY, LIVE):
            return
        if not self.pro and self.section != 1:
            self.tell("no shot")
            return
        self.launch(self.shot_way, False)

    def launch(self, way: tuple, passing: bool) -> None:
        self.passing, self.way = passing, way
        self.loft = "high" if self.high else "low"
        random_length = self.pro and not (passing and self.high)
        self.left = self.rng.randint(3, 6) if random_length else COLUMNS
        self.flown, self.ball = 0, self.at
        self.state, self.fly = FLY, BALL_STEP[self.loft]
        self.tell("kick", passing, self.loft)

    # ---- the ball in the air or on the ground ------------------------------
    def fly_on(self) -> None:
        self.fly = BALL_STEP[self.loft]
        if self.left == 0:
            self.set_loose()
            return
        x, y = self.ball[0] + self.way[0], self.ball[1] + self.way[1]
        self.left -= 1
        self.flown += 1
        if not 0 <= y < ROWS:
            self.tell("lost", "out")
            self.set_up(1 - self.team, THROW_IN, COLUMNS - 1 - self.ball[0],
                        y > 0, SECTIONS + 1 - self.section)
            return
        if x >= COLUMNS and self.section == 1:
            if (self.ball[1] == CENTER and not self.passing
                    and self.loft == "low"):
                self.goal(self.team)
            elif self.ball[1] == CENTER and not self.passing \
                    and self.rng.random() < 0.5:
                self.goal(self.team)     # a high one may go over the bar
            else:
                self.tell("lost", "wide")
                self.set_up(1 - self.team, GOAL_KICK)
            return
        if x < 0 and self.section == SECTIONS:
            self.tell("lost", "behind")
            self.set_up(1 - self.team, CORNER, top=y > CENTER)
            return
        if not 0 <= x < COLUMNS:
            self.scroll(1 if x > 0 else -1)
            x %= COLUMNS
        self.ball = x, y
        touch = self.loft == "low" or self.flown == 1 or self.left == 0
        if self.ball in self.taken and touch:
            self.contact(self.ball)
        elif self.ball == self.mate and (self.loft == "low"
                                         or self.flown > 1):
            self.receive()
        else:
            self.tell("ball", x, y)

    def receive(self) -> None:
        passer = self.at if self.at not in (*self.taken, self.mate) \
            else self.free_spot(self.mate)
        self.at, self.mate, self.ball = self.mate, passer, None
        self.end_kick()
        self.tell("caught", *self.at)

    def end_kick(self) -> None:
        self.state, self.high, self.with_mate = LIVE, False, False
        self.robot_wait = 0.4

    def goal(self, team: int) -> None:
        self.scores[team] += 1
        self.tell("goal", team)
        self.set_up(1 - team, KICKOFF)

    def contact(self, place: tuple) -> None:
        """A defender touches the ball."""
        if place == self.keeper or self.rng.random() < TAKES[self.speed]:
            self.turnover(place)
        elif not self.pro:
            if self.state == FLY:        # it comes back to the passer
                self.ball = None
                self.end_kick()
                self.tell("rebound", *self.at)
            else:
                self.tell("bump")
        else:
            self.kicked_away(place)

    def kicked_away(self, place: tuple) -> None:
        """One space toward the attack's own goal; then it lies free."""
        x, y = place[0] - 1, place[1] + (self.at[1] < 2) * -1 + (
            self.at[1] > 2) * 1
        self.tell("kicked away")
        if x < 0 and self.section == SECTIONS:
            if y == CENTER:
                self.goal(1 - self.team)
            else:
                self.set_up(self.team, GOAL_KICK)
            return
        if not 0 <= y < ROWS:            # the defense touched it last
            self.set_up(self.team, THROW_IN, max(0, x), y > 0, self.section)
            return
        if x < 0:
            self.scroll(-1)
            x = COLUMNS - 1
        self.ball = x, y
        self.set_loose()

    def set_loose(self) -> None:
        self.state = LOOSE
        self.robot_wait = 0.4
        self.tell("loose", *self.ball)
        self.touch_loose()

    def touch_loose(self) -> None:
        if self.state != LOOSE:
            return
        if self.ball in self.taken:
            self.turnover(self.ball)
        elif self.ball in (self.at, self.mate):
            if self.ball == self.mate:
                self.at, self.mate = self.mate, self.at
            self.ball = None
            self.end_kick()
            self.tell("caught", *self.at)

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        if self.moving:
            before = self.clock
            self.clock -= TICK / MINUTE
            if ran_out(self.clock):
                self.clock = 0.0
                self.end_half()
                return
            if int(before * MINUTE) != int(self.clock * MINUTE):
                self.tell("second")
            self.play_on()
        if self.team in self.robots and self.state in (READY, LIVE, LOOSE):
            self.robot_wait -= TICK
            if ran_out(self.robot_wait):
                self.robot()

    def end_half(self) -> None:
        if self.half == 2:
            self.state = OVER
            self.tell("game over")
            return
        self.half, self.clock = 2, self.minutes
        self.tell("half time")
        self.set_up(0, KICKOFF)

    def play_on(self) -> None:
        if self.state == FLY:
            self.fly -= TICK
            if ran_out(self.fly):
                self.fly_on()
            if self.state == FLY and self.loft == "low":
                return                   # all stand still for a low kick
        if self.state not in MOVING:
            return
        self.mate_wait -= TICK
        if ran_out(self.mate_wait):
            self.mate_wait = MATE_STEP
            if self.state == LIVE and not self.with_mate:
                self.move_mate()
        self.wait -= TICK
        if ran_out(self.wait):
            self.wait = SPEEDS[self.speed]
            self.move_defense()

    # ---- the team-mate -------------------------------------------------------
    def move_mate(self) -> None:
        """He runs ahead of you, to the other side of the field."""
        x, y = self.at
        if y == CENTER:
            row, ahead = (4 if self.section % 2 == 0 else 0), 2
        else:
            row = 4 if y < CENTER else 0
            ahead = 4 if y in (0, 4) else 3
        goal = min(COLUMNS - 1, x + ahead), row
        way = [(g > m) - (g < m) for m, g in zip(self.mate, goal)]
        if way[0] and way[1]:            # one way at a time, by chance
            way[self.rng.randrange(2)] = 0
        if way == [0, 0]:                # he is there: he runs about
            self.turns += 1
            way = [((-1, 0), (0, -1), (1, 0), (0, 1))[self.turns % 4][i]
                   for i in (0, 1)]
        spot = self.mate[0] + way[0], self.mate[1] + way[1]
        if (0 <= spot[0] < COLUMNS and 0 <= spot[1] < ROWS
                and spot not in self.taken and spot != self.at):
            self.mate = spot
            self.tell("mate")

    # ---- the defense ---------------------------------------------------------
    def move_defense(self) -> None:
        ball = self.ball or self.at
        if self.keeper and self.rng.random() < 3 / 8:
            self.move_keeper(ball)
            return
        i = self.rng.randrange(len(self.defense))
        me = self.defense[i]
        far = distance(me, ball)
        if far <= 1:
            if self.rng.random() < 0.5:
                if self.state == LOOSE:
                    self.defense[i] = ball
                    self.touch_loose()
                elif self.state == LIVE:
                    self.contact(me)
            return
        if any(d[1] == me[1] for j, d in enumerate(self.defense) if j != i):
            rows = [r for r in range(ROWS)
                    if all(d[1] != r for d in self.defense)]
            if rows:
                row = min(rows, key=lambda r: abs(r - me[1]))
                self.put(i, (me[0], me[1] + (1 if row > me[1] else -1)))
                return
        if self.rng.random() < 1 / (far - 1):
            way = [(b > m) - (b < m) for m, b in zip(me, ball)]
            if way[0] and way[1]:
                way[self.rng.randrange(2)] = 0
            self.put(i, (me[0] + way[0], me[1] + way[1]))

    def put(self, i: int, spot: tuple) -> None:
        if spot not in (*self.taken, self.at, self.mate):
            self.defense[i] = spot
            self.tell("defender")

    def move_keeper(self, ball: tuple) -> None:
        x, y = self.keeper
        if distance(self.keeper, ball) <= 1:
            if self.state == LIVE:
                self.turnover(self.keeper)
                return
        row = CENTER if ball[1] == CENTER or y != CENTER else (
            3 if ball[1] > CENTER else 1)
        if row != y and (x, row) not in (*self.defense, self.at, self.mate):
            self.keeper = x, row
            self.tell("keeper")

    # ---- the computer as a player ----------------------------------------------
    def robot(self) -> None:
        self.robot_wait = self.rng.uniform(0.35, 0.65)
        if self.state == READY:
            if self.kind == TURNOVER:
                self.state = LIVE
            else:
                self.throw()
        elif self.state == LOOSE:
            way = tuple((b > a) - (b < a) for a, b in zip(self.at,
                                                          self.ball))
            if way != (0, 0):
                self.step(way)
        elif self.open_shot:
            if self.rng.random() < 0.6:
                self.shoot()
        elif self.open_pass and self.mate[0] >= self.at[0] \
                and self.rng.random() < 0.2:
            self.throw()
        else:
            self.robot_moves()

    def robot_moves(self) -> None:
        x, y = self.at

        def worth(way):
            spot = x + way[0], y + way[1]
            value = -1.2 * sum(distance(d, spot) == 1 for d in self.taken)
            if self.section > 1:
                value += way[0] * 1.5
            else:
                value -= distance(spot, (4, 2)) * 0.5
            return value + self.rng.uniform(0, 1.5)
        ways = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                if (dx, dy) != (0, 0) and 0 <= y + dy < ROWS
                and (x + dx, y + dy) not in (*self.taken, self.mate)
                and (x + dx < COLUMNS or self.section > 1)
                and x + dx >= 0]
        if ways:
            self.step(max(ways, key=worth))
