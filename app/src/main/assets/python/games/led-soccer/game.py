"""Rules of LED Soccer. No sound, picture or keys here.

The pitch has 11 columns and 7 rows. Places are (column, row). Columns are
counted from the attacking side's own goal, whichever end that is, and rows
from the bottom. The goal is just past column 10, in rows 2, 3 and 4.

One side attacks at a time: a player with the ball, against defenders and a
goalkeeper. No outcome of a kick is a matter of luck. It follows from where
everyone is when the ball gets there. See ARCHITECTURE.md for the order.
"""
import random
from dataclasses import dataclass

from engine import TICK, Engine, ran_out

COLUMNS, ROWS = 11, 7
GOAL = COLUMNS                           # the goal line's column
SPOTS = (2, 3, 4)                        # the rows of the goal
MIDDLE = 3
CENTER, OWN_HALF, PENALTY = (5, 3), 3, (8, 3)
TEAMS = ("Home", "Visitor")
AHEAD, BACK, UP, DOWN = (1, 0), (-1, 0), (0, 1), (0, -1)

# ---- the states ----------------------------------------------------------
READY = "ready"              # waiting for the player to start
LIVE = "live"                # the attacker has the ball
METER = "meter"              # drawing back the foot
FLIGHT = "flight"            # a shot is on its way
LOOSE = "loose"              # the ball rolls or lies free
SHOW = "show"                # a short pause after a result
OVER = "over"
MOVING = (LIVE, METER, FLIGHT, LOOSE)    # the clocks run

# ---- times, in seconds ---------------------------------------------------
STEP, FREE_STEP = 0.24, 0.17             # with the ball, and without it
METER_STEP = 0.09            # each light of the power meter
TAP = 2                      # let go by this light: a push, not a shot
ROLL = 0.12                  # a rolling ball needs this for one square
STRETCH = 0.4                # after reaching for a ball too far away
OFF_BALANCE = 0.8            # a defender who missed you
KEEPER_CLAIMS = 0.5          # you are near the goalkeeper
COMES_OUT = 2                # rows and columns that count as near
PENALTY_REACT = 1.35         # a penalty takes a goalkeeper longer to read
YOUR_KEEPER = 0.2            # between the steps of a keeper who is you
ATTACK = 30.0                # an attack may last this long
PAUSE = 1.2

# ---- kicks ---------------------------------------------------------------
LEVELS = 10                  # lights of the meter
BEST = 8                     # the hardest shot that stays under the bar
PUSH = 3                     # squares
KICKS = 5                    # each side, in a shootout


def ball_speed(power: int) -> float:
    """Squares in a second."""
    return 3.0 + 0.7 * power


def ball_range(power: int) -> int:
    """How many squares a shot goes before it stops."""
    return int(power * 1.4)


@dataclass(frozen=True)
class Level:
    """A difficulty. It changes the opponents, never what you can hear."""
    beat: float                          # seconds between defender steps
    tackle: float                        # the warning before a tackle
    sight: int                           # how far off they chase you
    react: float                         # the keeper, once the ball is hit
    dive: float                          # between the keeper's steps then
    sway: float                          # between the keeper's steps before
    powers: tuple[int, ...]              # how the computer shoots


LEVELS_OF_PLAY = {
    "easy": Level(0.8, 0.65, 3, 0.45, 0.32, 0.8, (3, 3, 4)),
    "standard": Level(0.6, 0.5, 5, 0.36, 0.25, 0.6, (4, 4, 5)),
    "challenging": Level(0.45, 0.38, 7, 0.26, 0.2, 0.45, (5, 6, 7))}


@dataclass(frozen=True)
class Rules:
    level: str = "standard"
    defenders: int = 2
    half_seconds: float = 180.0          # 0: only a shootout
    shootout: bool = True                # after a tie
    solo: bool = False                   # the computer plays Visitor
    keep: bool = True                    # and you are the keeper then
    drill: str = ""      # empty, one defender, defenders, penalties, keeper


@dataclass
class Defender:
    place: tuple[int, int]
    wait: float                          # until the next step
    reach: float = 0.0                   # a tackle is coming when above 0


@dataclass
class Tally:
    shots: int = 0
    goals: int = 0
    saved: int = 0
    lost: int = 0                        # tackled, or passed to a defender


@dataclass
class Shot:
    start: tuple[int, int]
    aim: int                             # a row of the goal
    power: int
    squares: int = 0                     # how far it has come
    wait: float = 0.0

    def at(self, squares: int) -> tuple[int, int]:
        """Where the ball is after so many squares."""
        column, row = self.start
        way = GOAL - column
        return column + squares, int(row + (self.aim - row) * squares / way
                                     + 0.5)

    @property
    def way(self) -> int:
        return GOAL - self.start[0]


def distance(a: tuple, b: tuple) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def on_pitch(place: tuple) -> bool:
    return 0 <= place[0] < COLUMNS and 0 <= place[1] < ROWS


class Game(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__()
        self.rules, self.seed = rules, seed
        self.level = LEVELS_OF_PLAY[rules.level]
        self.scores = [0, 0]
        self.tally = [Tally(), Tally()]
        self.half = 1
        self.clock = rules.half_seconds
        self.team = 1 if rules.drill == "keeper" else 0
        self.attacks = [0, 0]
        self.shootout = not rules.half_seconds   # or after a tie
        self.kicks, self.kick_goals = [0, 0], [0, 0]
        self.held: tuple | None = None       # the direction being held
        self.tapped: tuple | None = None     # a tap that came too soon
        self.keeper_way = 0                  # for a keeper who is you
        self.pilot: ComputerPlayer | None = (
            ComputerPlayer(self, seed) if self.solo else None)
        self.ended = ""                      # how the last attack ended
        self.set_up(CENTER)

    # ---- what is known ---------------------------------------------------
    @property
    def solo(self) -> bool:
        return self.rules.solo or self.rules.drill == "keeper"

    @property
    def practice(self) -> bool:
        return bool(self.rules.drill)

    @property
    def penalty(self) -> bool:
        """One shot from the spot, with nobody but the goalkeeper."""
        return self.shootout or self.rules.drill in ("penalties", "keeper")

    @property
    def computer_has_ball(self) -> bool:
        return self.solo and self.team == 1

    @property
    def you_keep(self) -> bool:
        return self.computer_has_ball and self.rules.keep

    @property
    def way(self) -> int:
        """1 if this attack goes to the right in the picture, else -1."""
        if self.practice:
            return -1 if self.rules.drill == "keeper" else 1
        return 1 if (self.team == 0) == (self.half == 1) else -1

    @property
    def power(self) -> int:
        """How many lights of the meter are on."""
        return min(LEVELS, int(self.meter / METER_STEP + 1e-6))

    # ---- attacks ---------------------------------------------------------
    def set_up(self, place: tuple) -> None:
        """Put everyone in place for the next attack.

        Both sides' n-th attacks use the same dice, so the defense in a
        two-player game treats both alike.
        """
        number = self.attacks[self.team]
        self.attacks[self.team] += 1
        self.dice = random.Random(f"{self.seed}/{number}/{self.shootout}")
        count = 0 if self.penalty else {
            "empty": 0, "one defender": 1}.get(self.rules.drill,
                                               self.rules.defenders)
        side = self.dice.choice((-1, 1))
        spots = [(8, MIDDLE), (7, MIDDLE + 2 * side), (9, MIDDLE - side)]
        self.defenders = [Defender(spot, self.level.beat * (1 + i / 3))
                          for i, spot in enumerate(spots[:count])]
        self.keeper = MIDDLE
        self.keeper_wait = 0.0 if self.you_keep else self.level.sway
        self.keeper_claim = 0.0
        self.attack_clock = ATTACK
        self.aim = MIDDLE
        self.give_ball(PENALTY if self.penalty else place)

    def give_ball(self, place: tuple) -> None:
        """The attacker waits here with the ball."""
        self.place, self.ball = place, None
        self.facing = AHEAD
        self.step_wait = self.stretch = self.meter = self.timer = 0.0
        self.shot: Shot | None = None
        self.roll, self.roll_way = 0, AHEAD
        self.blocked = False                 # by a defender, just now
        self.held = self.tapped = None
        self.keeper_way = 0
        self.state = READY

    def begin(self) -> None:
        """The player is ready: play starts."""
        if self.state == READY:
            self.state = LIVE
            self.tell("start")

    # ---- the attacker ----------------------------------------------------
    def hold(self, way: tuple | None) -> None:
        """Hold a direction, or None to stand still."""
        self.held = way
        if way and self.state in (LIVE, LOOSE):
            self.tapped = way                # a quick tap waits its turn
            self.move_player()

    def move_player(self) -> None:
        way = self.tapped or self.held
        if way and ran_out(self.step_wait) and ran_out(self.stretch):
            self.tapped = None
            self.step(way)

    def step(self, way: tuple) -> None:
        if self.penalty:                     # up and down choose the aim
            self.turn_aim(way[1])
            self.step_wait = STEP
            return
        place = self.place[0] + way[0], self.place[1] + way[1]
        self.facing = way
        self.step_wait = STEP if self.state == LIVE else FREE_STEP
        if not on_pitch(place):
            self.tell("edge")
        elif any(d.place == place for d in self.defenders):
            self.tell("bump")
        else:
            self.place = place
            self.tell("step", place)
            if self.state == LOOSE and place == self.ball:
                self.recover()

    def turn_aim(self, change: int) -> None:
        """Aim one row higher or lower in the goal."""
        aim = self.aim + change
        if change and self.state in (READY, LIVE, METER, LOOSE):
            if aim in SPOTS:
                self.aim = aim
            self.tell("aim", self.aim)

    def next_aim(self) -> None:
        """One key goes through all three."""
        if self.state in (READY, LIVE, METER, LOOSE):
            self.aim = SPOTS[(SPOTS.index(self.aim) + 1) % len(SPOTS)]
            self.tell("aim", self.aim)

    def press_kick(self) -> None:
        if self.state == LIVE:
            self.state, self.meter = METER, METER_STEP
            self.tapped = None
            self.tell("meter", 1)

    def release(self, delay: float = 0.0) -> None:
        """Kick. delay makes up for slow headphones."""
        if self.state != METER:
            return
        if self.power <= TAP and not self.penalty:
            self.push()
            return
        heard = max(METER_STEP, self.meter - delay)
        self.kick(min(LEVELS, int(heard / METER_STEP + 1e-6)))

    def push(self) -> None:
        """Tap the ball ahead, the way you face, and run after it."""
        self.state, self.ball = LOOSE, self.place
        self.roll, self.roll_way, self.timer = PUSH, self.facing, ROLL
        self.end_reaches()
        self.tell("push")

    def kick(self, power: int) -> None:
        self.shot = Shot(self.place, self.aim, power,
                         wait=1 / ball_speed(power))
        self.ball, self.state = self.place, FLIGHT
        if not self.you_keep:                # your own ears decide that
            self.keeper_wait = self.level.react * (
                PENALTY_REACT if self.penalty else 1.0)
        self.keeper_claim = 0.0
        self.end_reaches()
        self.tally[self.team].shots += 1
        self.tell("shot", self.aim, power)

    def end_reaches(self) -> None:
        self.keeper_claim = 0.0
        for defender in self.defenders:
            if defender.reach > 0:
                defender.reach, defender.wait = 0.0, self.level.beat

    def reach_ball(self) -> None:
        """Take a loose ball that is here or one step away."""
        if self.state != LOOSE or not ran_out(self.stretch):
            return
        if distance(self.place, self.ball) > 1 or any(
                d.place == self.ball for d in self.defenders):
            self.stretch = STRETCH
            self.tell("stretch")
            return
        self.place = self.ball
        self.recover()

    def recover(self) -> None:
        self.ball, self.state, self.roll = None, LIVE, 0
        self.blocked = False
        self.step_wait = STEP
        self.tell("recover", self.place)

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        """One step. The order settles ties: the attacker, the ball, the
        defenders, the goalkeeper, then the clocks."""
        if self.pilot and self.computer_has_ball:
            self.pilot.tick()
        if self.state == SHOW:
            self.timer -= TICK
            if ran_out(self.timer):
                self.next_attack()
            return
        if self.state not in MOVING:
            return
        self.step_wait = max(0.0, self.step_wait - TICK)
        self.stretch = max(0.0, self.stretch - TICK)
        if self.state in (LIVE, LOOSE):
            self.move_player()
        if self.state == METER:
            self.draw_back()
        elif self.state == LOOSE:
            self.roll_ball()
        elif self.state == FLIGHT:
            self.fly()
        if self.state in MOVING:
            self.move_defenders()
        if self.state in MOVING:
            self.move_keeper()
        self.run_clocks()

    def draw_back(self) -> None:
        before = self.power
        self.meter += TICK
        if self.power > before:
            self.tell("meter", self.power)
        if self.meter >= METER_STEP * (LEVELS + 1) - 1e-6:
            self.kick(LEVELS)

    def run_clocks(self) -> None:
        if self.practice or self.state not in MOVING:
            return
        if not self.shootout:
            self.clock = max(0.0, self.clock - TICK)
            # A shot on its way may still go in after the whistle.
            if ran_out(self.clock) and self.state != FLIGHT:
                self.finish("whistle")
                return
        if self.state == FLIGHT:
            return
        before = int(self.attack_clock - 1e-6)
        self.attack_clock = max(0.0, self.attack_clock - TICK)
        if ran_out(self.attack_clock):
            self.finish("too slow")
        elif int(self.attack_clock - 1e-6) < before and before <= 5:
            self.tell("hurry", before)

    # ---- the ball --------------------------------------------------------
    def fly(self) -> None:
        shot = self.shot
        shot.wait -= TICK
        if not ran_out(shot.wait):
            return
        shot.wait += 1 / ball_speed(shot.power)
        shot.squares += 1
        self.ball = shot.at(shot.squares)
        if shot.squares == shot.way:
            self.at_the_goal(shot)
            return
        self.tell("ball", self.ball)
        if any(d.place == self.ball for d in self.defenders):
            self.block()
        elif shot.squares >= ball_range(shot.power):
            self.state, self.roll, self.shot = LOOSE, 0, None
            self.tell("weak")

    def at_the_goal(self, shot: Shot) -> None:
        tally = self.tally[self.team]
        if shot.power > BEST:
            self.finish("over")
        elif self.keeper == shot.aim:
            tally.saved += 1
            self.finish("save")
        else:
            tally.goals += 1
            if self.shootout:
                self.kick_goals[self.team] += 1
            else:
                self.scores[self.team] += 1
            self.finish("goal")

    def block(self) -> None:
        """A shot that hits a defender flies off to the nearer side."""
        row = self.ball[1]
        up = row > MIDDLE or (row == MIDDLE and self.shot.aim >= MIDDLE)
        self.state, self.shot = LOOSE, None
        self.roll, self.roll_way = PUSH, UP if up else DOWN
        self.timer, self.blocked = ROLL, True
        self.tell("block")

    def roll_ball(self) -> None:
        if not self.roll:
            return
        self.timer -= TICK
        if not ran_out(self.timer):
            return
        self.timer = ROLL
        self.roll -= 1
        place = (self.ball[0] + self.roll_way[0],
                 self.ball[1] + self.roll_way[1])
        if not on_pitch(place):
            self.ball_out()
            return
        self.ball = place
        self.tell("roll", place)
        if place == self.place:
            self.recover()
        elif any(d.place == place for d in self.defenders):
            self.lose("cut off")

    def ball_out(self) -> None:
        """Off a defender it is your kick-in. Off you, the ball is lost."""
        if not self.blocked:
            self.lose("out")
            return
        column = min(COLUMNS - 1, self.ball[0] + 2)
        for number, defender in enumerate(self.defenders):
            defender.place = column, MIDDLE + (0, 1, -1)[number]
            defender.wait = self.level.beat
        self.give_ball(self.ball)
        self.tell("kick in")

    def finish(self, how: str, *details) -> None:
        """The attack is over."""
        self.state, self.timer = SHOW, PAUSE
        self.held = self.tapped = None
        self.keeper_way = 0
        self.ended = how
        self.tell(how, *details)

    def lose(self, how: str, *details) -> None:
        self.tally[self.team].lost += 1
        self.finish(how, *details)

    def next_attack(self) -> None:
        if self.practice:
            self.set_up(CENTER)
            self.tell("next")
            return
        place = CENTER if self.ended == "goal" else (OWN_HALF, MIDDLE)
        if self.shootout:
            self.kicks[self.team] += 1
            if self.settled():
                self.end_game()
                return
            self.team = 1 - self.team
        elif not ran_out(self.clock):
            self.team = 1 - self.team
        elif self.half == 1:
            self.half, self.clock = 2, self.rules.half_seconds
            self.team, place = 1, CENTER     # the other side kicks off
            self.tell("half")
        elif self.rules.shootout and self.scores[0] == self.scores[1]:
            self.shootout, self.team = True, 0
            self.attacks = [0, 0]
            self.tell("shootout")
        else:
            self.end_game()
            return
        self.set_up(place)
        self.tell("next")

    def settled(self) -> bool:
        """Is the shootout over? Five kicks each, then one more each."""
        (a, b), (home, visitor) = self.kick_goals, self.kicks
        if home != visitor and max(home, visitor) > KICKS:
            return False                     # the other side may still answer
        return (a > b + max(0, KICKS - visitor)
                or b > a + max(0, KICKS - home))

    def end_game(self) -> None:
        self.state = OVER
        self.tell("game over")

    @property
    def winner(self) -> int | None:
        """0, 1, or None for a tie."""
        for a, b in (self.scores, self.kick_goals):
            if a != b:
                return 0 if a > b else 1
        return None

    # ---- the defenders ---------------------------------------------------
    def move_defenders(self) -> None:
        if self.state == FLIGHT or self.rules.drill == "one defender":
            return
        for number, defender in enumerate(self.defenders):
            if defender.reach > 0:
                defender.reach -= TICK
                if distance(defender.place, self.place) != 1:
                    defender.reach, defender.wait = 0.0, OFF_BALANCE
                    self.tell("slip", number)
                elif ran_out(defender.reach):
                    self.lose("tackle", number)
                    return
                continue
            defender.wait -= TICK
            if ran_out(defender.wait):
                defender.wait = self.level.beat
                self.defend(number, defender)
                if self.state not in MOVING:
                    return

    def defend(self, number: int, defender: Defender) -> None:
        """One step: to the ball, to the attacker, or to a place to guard."""
        if self.state == LOOSE:
            self.walk(number, defender, self.ball)
            if defender.place == self.ball:
                self.lose("cut off")
            return
        away = distance(defender.place, self.place)
        if away == 1:
            defender.reach = self.level.tackle
            self.tell("reach", number)
            return
        nearest = min(range(len(self.defenders)), key=lambda n: (
            distance(self.defenders[n].place, self.place), n))
        if number == nearest and away <= self.level.sight:
            self.walk(number, defender, self.place)
        else:
            self.walk(number, defender, self.guard_spot(number))

    def guard_spot(self, number: int) -> tuple:
        """On the way from the attacker to the goal."""
        column, row = self.place
        toward = (row < MIDDLE) - (row > MIDDLE)
        return (min(COLUMNS - 1, max(6, column + 2 + number % 2)),
                row + toward * (1 + number % 2))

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
            if (x + dx, y + dy) not in taken and on_pitch((x + dx, y + dy)):
                defender.place = (x + dx, y + dy)
                self.tell("defender", number)
                return

    # ---- the goalkeeper --------------------------------------------------
    def move_keeper(self) -> None:
        self.keeper_wait -= TICK
        if self.you_keep:
            if self.keeper_way and ran_out(self.keeper_wait):
                self.keeper_wait = YOUR_KEEPER
                self.shift_keeper(self.keeper_way)
        elif ran_out(self.keeper_wait):
            if self.state == FLIGHT:
                self.keeper_wait = self.level.dive
                goal = self.shot.aim
            else:
                self.keeper_wait = self.level.sway * (
                    1.6 if self.penalty else 1.0)
                follow = max(SPOTS[0], min(SPOTS[-1], (
                    self.ball or self.place)[1]))
                goal = (follow if not self.penalty
                        and self.dice.random() < 0.65
                        else self.dice.choice(SPOTS))
            self.shift_keeper((goal > self.keeper) - (goal < self.keeper))
        self.claim()

    def dive(self, way: int) -> None:
        """You are the goalkeeper: a key for up or down went down or up."""
        self.keeper_way = way
        if self.you_keep and way and self.state in MOVING \
                and ran_out(self.keeper_wait):
            self.keeper_wait = YOUR_KEEPER
            self.shift_keeper(way)

    def shift_keeper(self, way: int) -> None:
        if way and self.keeper + way in SPOTS:
            self.keeper += way
            self.tell("keeper", self.keeper)

    def claim(self) -> None:
        """The goalkeeper takes a ball that comes too near."""
        if self.state == LOOSE:
            if (not self.roll and self.ball[0] == COLUMNS - 1
                    and self.ball[1] == self.keeper):
                self.lose("claimed")
            return
        near = (self.state in (LIVE, METER) and not self.penalty
                and GOAL - self.place[0] <= COMES_OUT
                and abs(self.place[1] - self.keeper) <= COMES_OUT)
        if not near:
            self.keeper_claim = 0.0
        elif not self.keeper_claim:
            self.keeper_claim = KEEPER_CLAIMS
            self.tell("claims")
        else:
            self.keeper_claim -= TICK
            if ran_out(self.keeper_claim):
                self.lose("claimed")


class ComputerPlayer:
    """Attacks for Visitor in a solo game, under the player's own rules.

    It only uses the player's own controls.
    """

    def __init__(self, game: Game, seed: int) -> None:
        self.game, self.wait, self.power = game, 0.8, 0
        self.dice = random.Random(f"{seed}/computer")

    def tick(self) -> None:
        g = self.game
        self.wait -= TICK
        if g.state == METER:
            if g.power >= self.power:
                g.release()
            return
        if self.wait > 0:
            return
        self.wait = self.dice.uniform(0.32, 0.5)
        if g.state == READY:
            g.begin()
            self.wait = self.dice.uniform(0.6, 1.4)
        elif g.state == LOOSE:
            if distance(g.place, g.ball) <= 1:
                g.reach_ball()
            else:
                self.toward(g.ball)
        elif g.state == LIVE:
            left = GOAL - g.place[0]
            pressed = any(distance(d.place, g.place) <= 1
                          for d in g.defenders)
            if (g.penalty or left <= 2 or (left <= 5 and (
                    pressed or self.dice.random() < 0.25))
                    or min(g.clock, g.attack_clock) < 3):
                self.shoot(left)
            else:
                self.toward((GOAL, MIDDLE))

    def shoot(self, left: int) -> None:
        g = self.game
        aims = list(SPOTS)
        if g.rules.level != "easy":          # not straight at the keeper
            aims.remove(g.keeper)
        g.aim = self.dice.choice(aims)       # nobody can tell from outside
        self.power = self.dice.choice(g.level.powers)
        while ball_range(self.power) < left:
            self.power += 1
        g.press_kick()

    def toward(self, goal: tuple) -> None:
        """The step that gets closest without ending next to a defender."""
        g = self.game
        best, choice = 99.0, None
        for way in (AHEAD, UP, DOWN, BACK):
            spot = g.place[0] + way[0], g.place[1] + way[1]
            near = [distance(d.place, spot) for d in g.defenders]
            if not on_pitch(spot) or 0 in near:
                continue
            cost = distance(spot, goal) + 1.5 * near.count(1) \
                + self.dice.random() * 0.4
            if cost < best:
                best, choice = cost, way
        if choice:
            g.hold(choice)
            g.hold(None)
