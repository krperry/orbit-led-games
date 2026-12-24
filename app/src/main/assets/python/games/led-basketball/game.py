"""Rules of LED Basketball. No sound, picture or keys here.

One player with the ball faces two or three computer defenders on half a
court of 7 columns and 5 rows. The hoop is just past the last row.

After each call the program reads `events`, which says what just happened,
and the state of the game. Every time, distance and chance is listed below.
See ARCHITECTURE.md for the order in which things are settled.
"""
import random
from dataclasses import dataclass, field

from engine import TICK, Engine, ran_out

COLUMNS, ROWS = 7, 5
MIDDLE = 3                               # the hoop's column
HOOP = (MIDDLE, ROWS)                    # one step past the last row
START = (MIDDLE, 0)
TEAMS = ("Home", "Visitor")
UP, DOWN, LEFT, RIGHT = (0, 1), (0, -1), (-1, 0), (1, 0)

# ---- the states ----------------------------------------------------------
READY = "ready"              # waiting for the player to start a possession
LIVE = "live"                # dribbling
METER = "meter"              # holding the shot
FLIGHT = "flight"            # the ball is in the air
LOOSE = "loose"              # a miss: the race for the rebound
SHOW = "show"                # a short pause after a result
OVER = "over"
MOVING = (LIVE, METER, FLIGHT, LOOSE)    # the clocks run

# ---- times, in seconds ---------------------------------------------------
STEP = 0.25                  # between the player's steps
METER_STEP = 0.1             # each light of the power meter
LEVELS = 10                  # the ball goes by itself after the last one
FLIGHT_BASE, FLIGHT_EACH = 0.45, 0.09    # flight time, plus each step away
BOUNCE = 0.5                 # after a miss, nobody can take the ball yet
JUMP = 0.45                  # a rebound tried too soon or too far away
REACH = 0.5                  # a defender's warning before a steal
OFF_BALANCE = 0.9            # after a steal that failed
SHOT_CLOCK = 24.0
PAUSE = 1.2

# ---- chances -------------------------------------------------------------
# A clean shot, by steps from the hoop. Nothing is ever certain.
BASE = {1: 0.95, 2: 0.88, 3: 0.78, 4: 0.68, 5: 0.56, 6: 0.44, 7: 0.34,
        8: 0.25}
AIM = {0: 1.0, 1: 0.72, 2: 0.35}         # lights away from the right power
WILD = 0.08                              # any worse than that
GUARDED = 0.68                           # for each defender next to you
THREE_POINT = 5                          # steps away for three points


@dataclass(frozen=True)
class Level:
    """A difficulty. It changes the defenders, never what you can hear."""
    beat: float                          # seconds between defender steps
    steal: float                         # chance once the warning is over
    sight: int                           # how far off they notice you


LEVELS_OF_PLAY = {"easy": Level(0.75, 0.45, 2),
                  "standard": Level(0.58, 0.6, 3),
                  "challenging": Level(0.42, 0.75, 4)}


@dataclass(frozen=True)
class Rules:
    level: str = "standard"
    defenders: int = 2
    quarters: int = 4
    quarter_seconds: float = 90.0
    three_points: bool = False
    overtime: bool = True
    solo: bool = False                   # the computer plays Visitor
    still: bool = False                  # practice: defenders never move
    endless: bool = False                # practice: no clocks, no score
    spots: bool = False                  # practice: a new place each time


@dataclass
class Defender:
    place: tuple[int, int]
    wait: float                          # until the next step
    chasing: bool = False
    beats: int = 0                       # steps left in this mood
    reach: float = 0.0                   # a steal is coming when above 0


@dataclass
class Tally:
    shots: int = 0
    made: int = 0
    rebounds: int = 0
    steals: int = 0                      # lost to a steal


def distance(a: tuple, b: tuple) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def right_power(place: tuple) -> int:
    """Which light of the meter suits a shot from here, from 1 to 10."""
    return min(LEVELS - 1, distance(place, HOOP) + 1)


@dataclass
class Shot:
    start: tuple
    steps: int
    good: bool
    points: int
    lands: tuple
    error: int                           # below 0 is short, above is long
    seconds: float
    beats: int = 0


class Game(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__()
        self.rules, self.seed = rules, seed
        self.level = LEVELS_OF_PLAY[rules.level]
        self.scores = [0, 0]
        self.tally = [Tally(), Tally()]
        self.quarter = 1
        self.clock = rules.quarter_seconds
        self.team = 0
        self.possessions = [0, 0]
        self.state = READY
        self.held: tuple | None = None   # the direction being held
        self.tapped: tuple | None = None     # a tap that came too soon
        self.pilot: ComputerPlayer | None = None
        self.set_up()

    # ---- possessions -----------------------------------------------------
    def set_up(self) -> None:
        """Put everyone in place for the next possession.

        Both teams' n-th possessions use the same dice, so the defense in a
        two-player game treats both alike.
        """
        number = self.possessions[self.team]
        self.possessions[self.team] += 1
        self.dice = random.Random(f"{self.seed}/{number}")
        self.place = START
        if self.rules.spots:
            self.place = (self.dice.randrange(COLUMNS),
                          self.dice.randrange(ROWS))
        spots = [(MIDDLE, 3), (MIDDLE - 2, 2), (MIDDLE + 2, 2)]
        if self.rules.defenders == 2:
            spots = [(MIDDLE, 3), (MIDDLE - 1, 2)]
        self.defenders = [
            Defender(spot, self.level.beat * (1 + i / 3), chasing=i > 0)
            for i, spot in enumerate(spots[:self.rules.defenders])]
        self.shot_clock = SHOT_CLOCK
        self.step_wait = self.jump_wait = 0.0
        self.meter = 0.0
        self.shot: Shot | None = None
        self.ball: tuple | None = None   # where a loose ball is
        self.held = self.tapped = None
        self.timer = 0.0
        self.state = READY

    @property
    def computer_has_ball(self) -> bool:
        return self.rules.solo and self.team == 1

    def begin(self) -> None:
        """The player is ready: play starts."""
        if self.state == READY:
            self.state = LIVE
            self.tell("start")

    # ---- the player ------------------------------------------------------
    def hold(self, way: tuple | None) -> None:
        """Hold a direction, or None to stand still."""
        self.held = way
        if way and self.state in (LIVE, LOOSE):
            self.tapped = way            # a quick tap waits for its turn
            self.move_player()

    def move_player(self) -> None:
        way = self.tapped or self.held
        if way and ran_out(self.step_wait) and ran_out(self.jump_wait):
            self.tapped = None
            self.step(way)

    def step(self, way: tuple) -> None:
        place = self.place[0] + way[0], self.place[1] + way[1]
        self.step_wait = STEP
        if not (0 <= place[0] < COLUMNS and 0 <= place[1] < ROWS):
            self.tell("edge")
        elif any(d.place == place for d in self.defenders):
            self.tell("bump")
        else:
            self.place = place
            self.tell("step", place)

    def press_shot(self) -> None:
        if self.state == LIVE:
            self.state, self.meter = METER, METER_STEP
            self.tapped = None
            self.tell("meter", 1)

    @property
    def power(self) -> int:
        """How many lights of the meter are on."""
        return min(LEVELS, int(self.meter / METER_STEP + 1e-6))

    def release(self, delay: float = 0.0) -> None:
        """Let the ball go. delay makes up for slow headphones."""
        if self.state != METER:
            return
        heard = max(METER_STEP, self.meter - delay)
        self.shoot(min(LEVELS, int(heard / METER_STEP + 1e-6)))

    def pressure(self) -> int:
        """How many defenders are next to the player."""
        return sum(distance(d.place, self.place) == 1
                   for d in self.defenders)

    def chance(self, power: int) -> float:
        steps = distance(self.place, HOOP)
        aim = AIM.get(abs(power - right_power(self.place)), WILD)
        return BASE[steps] * aim * GUARDED ** self.pressure()

    def shoot(self, power: int) -> None:
        """Everything about a shot is settled when it leaves the hand."""
        steps = distance(self.place, HOOP)
        good = self.dice.random() < self.chance(power)
        error = power - right_power(self.place)
        deep = steps >= THREE_POINT and self.rules.three_points
        # A short shot drops near the hoop. A long one bounces farther out.
        row = ROWS - 1 - min(3, max(0, error) + self.dice.randrange(2))
        side = self.dice.choice((-2, -1, 1, 2))
        self.shot = Shot(self.place, steps, good, 3 if deep else 2,
                         (MIDDLE + side, row), error,
                         FLIGHT_BASE + FLIGHT_EACH * steps)
        self.tally[self.team].shots += 1
        for defender in self.defenders:
            defender.reach = 0.0
        self.state, self.timer = FLIGHT, self.shot.seconds
        self.tell("shot", steps, power)

    def rebound(self) -> None:
        """Jump for a loose ball. It must be here or one step away."""
        if self.state != LOOSE or not ran_out(self.jump_wait):
            return
        if not ran_out(self.timer) or distance(self.place, self.ball) > 1:
            self.jump_wait = JUMP
            self.tell("jump")
            return
        self.place = self.ball
        self.ball, self.state = None, LIVE
        self.shot_clock = SHOT_CLOCK
        self.tally[self.team].rebounds += 1
        self.tell("rebound", self.place)

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        """One step. The order settles ties: the player and defenders move,
        then the ball, then the quarter's clock, then the shot clock."""
        if self.pilot and self.computer_has_ball:
            self.pilot.tick()
        if self.state == SHOW:
            self.timer -= TICK
            if ran_out(self.timer):
                self.next_possession()
            return
        if self.state not in MOVING:
            return
        self.step_wait = max(0.0, self.step_wait - TICK)
        self.jump_wait = max(0.0, self.jump_wait - TICK)
        if self.state in (LIVE, LOOSE):
            self.move_player()
        if self.state == METER:
            before = self.power
            self.meter += TICK
            if self.power > before:
                self.tell("meter", self.power)
            if self.meter >= METER_STEP * (LEVELS + 1) - 1e-6:
                self.shoot(LEVELS)
        self.move_defenders()
        if self.state == FLIGHT:
            self.fly()
        elif self.state == LOOSE:
            self.timer = max(0.0, self.timer - TICK)
            self.take_loose_ball()
        self.run_clocks()

    def run_clocks(self) -> None:
        if self.rules.endless or self.state not in MOVING:
            return
        self.clock = max(0.0, self.clock - TICK)
        # A shot in the air may still go in after the horn.
        if ran_out(self.clock) and self.state != FLIGHT:
            self.finish("horn")
            return
        if self.state in (FLIGHT, LOOSE):
            return
        before = int(self.shot_clock - 1e-6)
        self.shot_clock = max(0.0, self.shot_clock - TICK)
        if ran_out(self.shot_clock):
            self.finish("shot clock")
        elif int(self.shot_clock - 1e-6) < before and before <= 5:
            self.tell("hurry", before)

    # ---- the ball --------------------------------------------------------
    def fly(self) -> None:
        shot = self.shot
        beat = shot.seconds / (shot.steps + 1)
        self.timer -= TICK
        beats = int((shot.seconds - self.timer) / beat + 1e-6)
        if beats > shot.beats and beats <= shot.steps:
            shot.beats = beats
            self.tell("ball", beats, shot.steps)
        if not ran_out(self.timer):
            return
        if shot.good:
            self.scores[self.team] += shot.points
            self.tally[self.team].made += 1
            self.finish("score", shot.points)
        else:
            self.state, self.timer = LOOSE, BOUNCE
            self.ball, self.jump_wait = shot.lands, 0.0
            self.tell("miss", shot.error, shot.lands)

    def take_loose_ball(self) -> None:
        """Defenders take it by standing on it. R takes it from beside it."""
        if ran_out(self.timer) and any(
                d.place == self.ball for d in self.defenders):
            self.finish("lost rebound")

    def finish(self, how: str, *details) -> None:
        """The possession is over."""
        if how == "steal":
            self.tally[self.team].steals += 1
        self.state, self.timer = SHOW, PAUSE
        self.held = self.tapped = None
        self.tell(how, *details)

    def next_possession(self) -> None:
        if self.rules.endless:
            self.set_up()
            self.tell("next")
            return
        ended = ran_out(self.clock)
        if ended:
            tied = self.scores[0] == self.scores[1]
            last = self.quarter >= self.rules.quarters
            if last and not (tied and self.rules.overtime):
                self.state = OVER
                self.tell("game over")
                return
            self.quarter += 1
            self.clock = self.rules.quarter_seconds
            self.tell("quarter", self.quarter)
        # The other team's turn. That also shares out who starts a quarter.
        self.team = 1 - self.team
        self.set_up()
        self.tell("next")

    # ---- the defenders ---------------------------------------------------
    def move_defenders(self) -> None:
        if self.rules.still or self.state == FLIGHT:
            return
        for number, defender in enumerate(self.defenders):
            if defender.reach > 0:
                defender.reach -= TICK
                if distance(defender.place, self.place) != 1:
                    defender.reach = 0.0
                    defender.wait = self.level.beat
                    self.tell("lost you", number)
                elif ran_out(defender.reach):
                    defender.reach = 0.0
                    if self.dice.random() < self.level.steal:
                        self.finish("steal", number)
                        return
                    defender.wait = OFF_BALANCE
                    self.tell("slip", number)
                continue
            defender.wait -= TICK
            if ran_out(defender.wait):
                defender.wait = self.level.beat
                self.defend(number, defender)

    def sees(self, defender: Defender) -> bool:
        """A clear line along a row or column, or simply close by."""
        (x, y), (px, py) = defender.place, self.place
        if distance(defender.place, self.place) <= self.level.sight:
            return True
        if x != px and y != py:
            return False
        between = [d.place for d in self.defenders if d is not defender]
        low, high = sorted(((x, y), (px, py)))
        return not any(low < spot < high and (
            spot[0] == x == px or spot[1] == y == py) for spot in between)

    def defend(self, number: int, defender: Defender) -> None:
        """One step: toward the ball, the player, or a place to guard."""
        if self.state == LOOSE:
            self.walk(number, defender, self.ball)
            return
        if distance(defender.place, self.place) == 1:
            defender.reach = REACH
            self.tell("reach", number)
            return
        defender.beats -= 1
        if defender.beats <= 0:
            defender.chasing = not defender.chasing
            defender.beats = self.dice.randrange(3, 7)
        if defender.chasing and self.sees(defender):
            self.walk(number, defender, self.place)
        else:
            self.walk(number, defender, self.guard_spot(number))

    def guard_spot(self, number: int) -> tuple:
        """Between the player and the hoop, each defender in its own lane."""
        x, y = self.place
        lane = (-1, 1, 0)[number] if len(self.defenders) > 1 else 0
        row = min(ROWS - 1, max(y + 1, 4 - number % 2))
        column = x + (MIDDLE - x) * (row - y) // max(1, ROWS - y)
        return max(0, min(COLUMNS - 1, column + lane)), row

    def walk(self, number: int, defender: Defender, goal: tuple) -> None:
        (x, y), (gx, gy) = defender.place, goal
        ways = []
        if gx != x:
            ways.append((1 if gx > x else -1, 0))
        if gy != y:
            ways.append((0, 1 if gy > y else -1))
        if len(ways) == 2 and self.dice.random() < 0.5:
            ways.reverse()
        taken = [d.place for d in self.defenders] + [self.place]
        for dx, dy in ways:
            if (x + dx, y + dy) not in taken:
                defender.place = (x + dx, y + dy)
                self.tell("defender", number)
                return


@dataclass
class ComputerPlayer:
    """Plays Visitor in a solo game, under the same rules as the player.

    It only presses the player's own controls.
    """
    game: Game
    seed: int = 0
    wait: float = 0.0
    aim: int = 0
    level_errors: dict = field(default_factory=lambda: {
        "easy": (-3, -2, -1, 0, 1, 2), "standard": (-2, -1, 0, 0, 1, 2),
        "challenging": (-1, 0, 0, 0, 1)})

    def __post_init__(self) -> None:
        self.dice = random.Random(f"{self.seed}/computer")

    def tick(self) -> None:
        g = self.game
        self.wait -= TICK
        if g.state == METER:
            if g.power >= self.aim:
                g.release()
            return
        if self.wait > 0:
            return
        self.wait = self.dice.choice((0.3, 0.35, 0.45))
        if g.state == READY:
            g.begin()
        elif g.state == LOOSE:
            if distance(g.place, g.ball) <= 1:
                g.rebound()
            else:
                self.toward(g.ball)
        elif g.state == LIVE:
            steps = distance(g.place, HOOP)
            if (steps <= 2 or g.shot_clock < 9 or g.clock < 2
                    or (steps <= 4 and not g.pressure()
                        and self.dice.random() < 0.15)):
                errors = self.level_errors[g.rules.level]
                self.aim = max(1, right_power(g.place)
                               + self.dice.choice(errors))
                g.press_shot()
            else:
                self.toward(HOOP)

    def toward(self, goal: tuple) -> None:
        """The step that gets closest without ending next to a defender."""
        g = self.game
        best, choice = 99.0, None
        for way in (UP, LEFT, RIGHT, DOWN):
            spot = g.place[0] + way[0], g.place[1] + way[1]
            if not (0 <= spot[0] < COLUMNS and 0 <= spot[1] < ROWS):
                continue
            near = [distance(d.place, spot) for d in g.defenders]
            if 0 in near:
                continue
            cost = distance(spot, goal) + 1.5 * near.count(1) \
                + self.dice.random() * 0.4
            if cost < best:
                best, choice = cost, way
        if choice:
            g.hold(choice)
            g.hold(None)
