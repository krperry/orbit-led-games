"""Rules of LED Hockey. No sound, picture or keys here.

The rink has 9 columns and 7 rows. Places are (column, row). Columns are
counted from the attacking side's own end, whichever that is, and rows from
the bottom. The net stands in column 8, in rows 2, 3 and 4. Two squares
beside it, at rows 1 and 5, lead around behind it.

One side attacks at a time: a skater with the puck, against defenders and a
goalie. No outcome of a shot is a matter of luck. It follows from where
everyone is when the puck gets there. See ARCHITECTURE.md for the order.
"""
import random
from dataclasses import dataclass
from math import hypot

from engine import TICK, Engine, ran_out

COLUMNS, ROWS = 9, 7
GOAL = 8                                 # the column of the net
SPOTS = (2, 3, 4)                        # the rows of the net
MIDDLE = 3
BEHIND = ((GOAL, 1), (GOAL, 5))          # beside the net, behind the line
CENTER, OWN_END = (4, 3), (2, 3)
TEAMS = ("Home", "Visitor")
AHEAD, BACK, UP, DOWN = (1, 0), (-1, 0), (0, 1), (0, -1)

# ---- the states ----------------------------------------------------------
READY = "ready"              # waiting for the player to start
FACE = "face"                # a face-off: wait for the puck to drop
LIVE = "live"                # the attacker has the puck
METER = "meter"              # winding up a shot
FLIGHT = "flight"            # a shot is on its way
LOOSE = "loose"              # the puck slides or lies free
SHOW = "show"                # a short pause after a result
OVER = "over"
MOVING = (LIVE, METER, FLIGHT, LOOSE)    # the clocks run

# ---- times, in seconds ---------------------------------------------------
PUSH_OFF, STRIDE = 0.27, 0.18            # the first step, and those after it
AROUND = 0.5                 # behind the net, from one side to the other
METER_STEP = 0.08            # each light of the power meter
TAP = 2                      # let go by this light: a push, not a shot
SLIDE = 0.11                 # a loose puck needs this for one square
STRETCH = 0.4                # after reaching for a puck too far away
SHAKEN = 0.45                # after a check you cannot skate
OFF_BALANCE = 0.8            # a defender who missed you
POKE = 0.45                  # you are near the goalie
YOUR_GOALIE = 0.18           # between the steps of a goalie who is you
ATTACK = 30.0                # an attack may last this long
POWER_PLAY = 20.0            # of your own attacks
PAUSE = 1.2

# ---- shots ---------------------------------------------------------------
LEVELS = 10                  # lights of the meter
BEST = 8                     # the hardest shot that stays low enough
HOLDS = 5                    # a goalie holds a shot up to this power
PUSH = 3                     # squares
SHARP = 1.5                  # rows for each column: more hits the post
COMES_OUT = 2                # rows and columns that are near the goalie


def puck_speed(power: int) -> float:
    """Squares in a second."""
    return 4.0 + 0.75 * power


def puck_range(power: int) -> float:
    """How many squares a shot goes before it stops."""
    return 1.6 * power


@dataclass(frozen=True)
class Level:
    """A difficulty. It changes the opponents, never what you can hear."""
    beat: float                          # seconds between defender steps
    check: float                         # the warning before a check
    sight: int                           # how far off they chase you
    foul: float                          # how often they check unfairly
    react: float                         # the goalie, once a shot is seen
    move: float                          # between the goalie's steps then
    sway: float                          # between the goalie's steps before
    draw: float                          # how fast it is at a face-off
    powers: tuple[int, ...]              # how the computer shoots


LEVELS_OF_PLAY = {
    "easy": Level(0.75, 0.6, 3, 0.5, 0.5, 0.34, 0.8, 0.6, (2, 3, 3)),
    "standard": Level(0.56, 0.48, 4, 0.35, 0.4, 0.28, 0.65, 0.42,
                      (3, 4, 5, 6)),
    "challenging": Level(0.42, 0.36, 6, 0.2, 0.31, 0.22, 0.5, 0.32,
                         (5, 6, 7))}


@dataclass(frozen=True)
class Rules:
    level: str = "standard"
    defenders: int = 2
    period_seconds: float = 120.0
    overtime: bool = True                # one more period after a tie
    penalties: bool = True
    behind: bool = True                  # the way behind the net is open
    solo: bool = False                   # the computer plays Visitor
    keep: bool = True                    # and you are the goalie then
    # skating, puck, shots, banks, defenders, power, draws or goalie
    drill: str = ""


@dataclass
class Defender:
    place: tuple[int, int]
    wait: float                          # until the next step
    number: int = 0
    reach: float = 0.0                   # a check is coming when above 0


@dataclass
class Tally:
    shots: int = 0
    goals: int = 0
    saved: int = 0
    lost: int = 0
    draws: int = 0                       # face-offs won


def distance(a: tuple, b: tuple) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def on_ice(place: tuple) -> bool:
    """The squares in front of the goal line."""
    return 0 <= place[0] < GOAL and 0 <= place[1] < ROWS


class Shot:
    """A shot and the whole of its path, which is straight.

    A bank shot is straight too, if you think of the rink as folded at the
    board: that is where it bounces.
    """

    def __init__(self, start: tuple, aim: int, power: int, bank: int) -> None:
        self.start, self.aim, self.power, self.bank = start, aim, power, bank
        column, row = start
        across = GOAL - column
        goal = aim if not bank else (2 * ROWS - 1 - aim if bank > 0
                                     else -1 - aim)
        rise = goal - row
        self.length = hypot(across, rise)
        count = max(across, abs(rise))
        self.path: list[tuple[int, int]] = []
        self.bounce = 0                      # the step after the board
        for number in range(1, count + 1):
            part = number / count
            high = row + rise * part
            if not -0.5 <= high <= ROWS - 0.5:
                self.bounce = self.bounce or number
                high = (2 * ROWS - 1 if high > 0 else -1) - high
            self.path.append((int(column + across * part + 0.5),
                              min(ROWS - 1, max(0, int(high + 0.5)))))
        self.path[-1] = (GOAL, aim)
        self.pace = self.length / count / puck_speed(power)
        self.steps = 0                       # how far it has come
        self.wait = self.pace

    @property
    def seen(self) -> bool:
        """Can anyone tell where it goes? Not before it hits the board."""
        return self.steps >= self.bounce


class Game(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__()
        self.rules, self.seed = rules, seed
        self.level = LEVELS_OF_PLAY[rules.level]
        self.luck = random.Random(f"{seed}/face-offs")
        self.scores = [0, 0]
        self.tally = [Tally(), Tally()]
        self.period = 1
        self.clock = rules.period_seconds
        self.team = 1 if rules.drill == "goalie" else 0
        self.attacks = [0, 0]
        self.power = [0.0, 0.0]              # what is left of a power play
        self.held: tuple | None = None       # the direction being held
        self.tapped: tuple | None = None     # a tap that came too soon
        self.goalie_way = 0                  # for a goalie who is you
        self.pilot: ComputerPlayer | None = (
            ComputerPlayer(self, seed) if self.solo else None)
        self.ended = ""                      # how the last attack ended
        self.face = self.dropped = False
        if rules.drill in ("", "draws"):
            self.set_up_face_off()
        else:
            self.set_up(CENTER)

    # ---- what is known ---------------------------------------------------
    @property
    def solo(self) -> bool:
        return self.rules.solo or self.rules.drill in ("goalie", "draws")

    @property
    def practice(self) -> bool:
        return bool(self.rules.drill)

    @property
    def standing(self) -> bool:
        """Practice in which you only shoot."""
        return self.rules.drill in ("shots", "banks")

    @property
    def only_shots(self) -> bool:
        """Practice that ends with the shot: nobody skates to a rebound."""
        return self.standing or self.rules.drill == "goalie"

    @property
    def computer_has_puck(self) -> bool:
        return self.solo and self.team == 1 and not self.face

    @property
    def you_keep(self) -> bool:
        return self.computer_has_puck and self.rules.keep

    @property
    def way(self) -> int:
        """1 if this attack goes to the right in the picture, else -1."""
        if self.practice:
            return -1 if self.rules.drill == "goalie" else 1
        return 1 if (self.team == 0) == (self.period % 2 == 1) else -1

    @property
    def meter_level(self) -> int:
        """How many lights of the meter are on."""
        return min(LEVELS, int(self.meter / METER_STEP + 1e-6))

    @property
    def power_play(self) -> float:
        """Seconds left with one defender in the penalty box."""
        return self.power[self.team]

    def can_be(self, place: tuple) -> bool:
        return on_ice(place) or (self.rules.behind and place in BEHIND)

    # ---- attacks ---------------------------------------------------------
    def set_up(self, place: tuple) -> None:
        """Put everyone in place for the next attack.

        Both sides' n-th attacks use the same dice, so the defense in a
        two-player game treats both alike.
        """
        number = self.attacks[self.team]
        self.attacks[self.team] += 1
        self.dice = random.Random(f"{self.seed}/{number}")
        drill = self.rules.drill
        if self.standing:
            place = (self.dice.choice((3, 4, 5)), self.dice.randrange(1, 6))
        elif drill == "goalie":
            place = (self.dice.choice((3, 4)), self.dice.randrange(1, 6))
        if drill == "power":
            self.power[self.team] = POWER_PLAY
        count = 0 if drill in ("skating", "puck", "shots", "goalie") else \
            self.rules.defenders
        spots = [(6, 4), (6, 2), (5, 3)]
        if drill == "banks":                 # they stand in the way
            spots, count = [(6, 3), (6, 2), (6, 4)], 3
        self.defenders = [
            Defender(spot, self.level.beat * (1 + n / 3), n)
            for n, spot in enumerate(spots[:count])]
        self.boxed: Defender | None = None
        if self.power_play > 0 and self.defenders:
            self.boxed = self.defenders.pop()
        self.goalie = MIDDLE
        self.goalie_wait = 0.0 if self.you_keep else self.level.sway
        self.goalie_poke = 0.0
        self.attack_clock = ATTACK
        self.aim, self.bank = MIDDLE, 0
        self.give_puck(place)
        if drill == "puck":                  # catch it first
            self.puck = (self.dice.randrange(2, 7), self.dice.randrange(7))
            if self.puck == self.place:
                self.puck = (6, 3)

    def give_puck(self, place: tuple) -> None:
        """The attacker waits here with the puck."""
        self.place: tuple[int, int] = place
        self.puck: tuple[int, int] | None = None
        self.facing = AHEAD
        self.moving: tuple | None = None     # the way you are gliding
        self.step_wait = self.shaken = self.meter = self.timer = 0.0
        self.shot: Shot | None = None
        self.slide, self.slide_way, self.bounced = 0, AHEAD, False
        self.held = self.tapped = None
        self.goalie_way = 0
        self.state = READY

    def begin(self) -> None:
        """The player is ready: play starts."""
        if self.state != READY:
            return
        if self.face:
            self.state, self.dropped = FACE, False
            self.timer = self.luck.uniform(0.8, 2.4)
            self.tell("face off")
            return
        self.state = LIVE
        self.tell("start")
        if self.puck:                        # practice: it slides already
            self.state, self.timer = LOOSE, SLIDE
            self.slide, self.bounced = 5, False
            self.slide_way = self.dice.choice((AHEAD, BACK, UP, DOWN))

    # ---- face-offs -------------------------------------------------------
    def set_up_face_off(self) -> None:
        """Both sides at the center. The faster one attacks."""
        self.face, self.dropped = True, False
        self.defenders, self.boxed = [], None
        self.goalie, self.goalie_poke, self.goalie_wait = MIDDLE, 0.0, 0.0
        self.attack_clock = ATTACK
        self.aim, self.bank = MIDDLE, 0
        self.give_puck(CENTER)

    def draw_puck(self, team: int) -> None:
        """A side goes for the puck. Too soon gives it to the other side."""
        if self.state != FACE:
            return
        early = not self.dropped
        winner = 1 - team if early else team
        self.tally[winner].draws += 1
        self.face = self.dropped = False
        self.tell("draw", winner, early)
        if self.rules.drill == "draws":
            self.state, self.timer = SHOW, PAUSE
            return
        self.team = winner
        self.set_up(CENTER)
        self.tell("next")

    def wait_for_drop(self) -> None:
        self.timer -= TICK
        if not ran_out(self.timer):
            return
        if not self.dropped:
            self.dropped = True
            self.timer = self.level.draw + self.luck.uniform(-0.05, 0.1)
            self.tell("drop")
        elif self.solo:
            self.draw_puck(1)

    # ---- the attacker ----------------------------------------------------
    def hold(self, way: tuple | None) -> None:
        """Hold a direction, or None to stand still."""
        self.held = way
        if way and self.state in (LIVE, LOOSE):
            self.tapped = way                # a quick tap waits its turn
            self.move_player()

    def move_player(self) -> None:
        way = self.tapped or self.held
        if not ran_out(self.step_wait) or not ran_out(self.shaken):
            return
        if way:
            self.tapped = None
            self.step(way)
        else:
            self.moving = None

    def step(self, way: tuple) -> None:
        if self.standing:                    # up and down choose the aim
            self.turn_aim(way[1])
            self.step_wait = PUSH_OFF
            return
        place = self.place[0] + way[0], self.place[1] + way[1]
        self.facing = way
        # You are faster once you glide the same way.
        self.step_wait = STRIDE if way == self.moving else PUSH_OFF
        self.moving = way
        if self.place in BEHIND and way in (UP, DOWN):
            other = BEHIND[1 - BEHIND.index(self.place)]
            if (other[1] > self.place[1]) == (way == UP):
                place, self.step_wait = other, AROUND
        if not self.can_be(place):
            self.moving = None
            self.tell("edge")
        elif any(d.place == place for d in self.defenders):
            self.moving = None
            self.tell("bump")
        else:
            self.place = place
            self.tell("step", place)
            if self.state == LOOSE and place == self.puck:
                self.recover()

    def turn_aim(self, change: int) -> None:
        """Aim one row higher or lower in the net."""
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

    def next_bank(self) -> None:
        """Straight, off the upper board, or off the lower board."""
        if self.state in (READY, LIVE, METER, LOOSE):
            self.bank = {0: 1, 1: -1, -1: 0}[self.bank]
            self.tell("bank", self.bank)

    def press_shot(self) -> None:
        if self.state != LIVE:
            return
        if self.place in BEHIND:
            self.tell("no angle")
            return
        self.state, self.meter = METER, METER_STEP
        self.tapped = self.moving = None
        self.tell("meter", 1)

    def release(self, delay: float = 0.0) -> None:
        """Shoot. delay makes up for slow headphones."""
        if self.state != METER:
            return
        if self.meter_level <= TAP and not (self.standing or
                                            self.computer_has_puck):
            self.state = LOOSE
            self.tell("push")
            self.send(self.place, self.facing, PUSH)
            return
        heard = max(METER_STEP, self.meter - delay)
        self.shoot(min(LEVELS, int(heard / METER_STEP + 1e-6)))

    def shoot(self, power: int) -> None:
        self.shot = Shot(self.place, self.aim, power, self.bank)
        self.puck, self.state = self.place, FLIGHT
        if not self.you_keep:                # your own ears decide that
            self.goalie_wait = self.level.react
        self.end_reaches()
        self.tally[self.team].shots += 1
        self.tell("shot", self.aim if not self.bank else None, power)

    def end_reaches(self) -> None:
        self.goalie_poke = 0.0
        for defender in self.defenders:
            if defender.reach > 0:
                defender.reach, defender.wait = 0.0, self.level.beat

    def reach_puck(self) -> None:
        """Take a loose puck that is here or one step away."""
        if self.state != LOOSE or not ran_out(self.shaken):
            return
        if distance(self.place, self.puck) > 1:
            self.shaken = STRETCH
            self.tell("stretch")
            return
        self.place = self.puck
        self.recover()

    def recover(self) -> None:
        self.puck, self.state, self.slide = None, LIVE, 0
        self.step_wait = STRIDE
        self.tell("recover", self.place)

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        """One step. The order settles ties: the attacker, the puck, the
        defenders, the goalie, then the clocks."""
        if self.pilot and self.computer_has_puck:
            self.pilot.tick()
        if self.state == SHOW:
            self.timer -= TICK
            if ran_out(self.timer):
                self.next_attack()
            return
        if self.state == FACE:
            self.wait_for_drop()
            return
        if self.state not in MOVING:
            return
        self.step_wait = max(0.0, self.step_wait - TICK)
        self.shaken = max(0.0, self.shaken - TICK)
        if self.state in (LIVE, LOOSE):
            self.move_player()
        if self.state == METER:
            self.wind_up()
        elif self.state == LOOSE:
            self.slide_puck()
        elif self.state == FLIGHT:
            self.fly()
        if self.state in MOVING:
            self.move_defenders()
        if self.state in MOVING:
            self.move_goalie()
        self.run_clocks()

    def wind_up(self) -> None:
        before = self.meter_level
        self.meter += TICK
        if self.meter_level > before:
            self.tell("meter", self.meter_level)
        if self.meter >= METER_STEP * (LEVELS + 1) - 1e-6:
            self.shoot(LEVELS)

    def run_clocks(self) -> None:
        if self.practice or self.state not in MOVING:
            return
        self.clock = max(0.0, self.clock - TICK)
        # A shot on its way may still go in after the horn.
        if ran_out(self.clock) and self.state != FLIGHT:
            self.finish("horn")
            return
        if self.power_play > 0:
            before = int(self.power_play - 1e-6)
            self.power[self.team] = max(0.0, self.power_play - TICK)
            if ran_out(self.power_play):
                self.back_to_full_strength()
            elif int(self.power_play - 1e-6) < before and before == 5:
                self.tell("power ends")
        if self.state == FLIGHT:
            return
        before = int(self.attack_clock - 1e-6)
        self.attack_clock = max(0.0, self.attack_clock - TICK)
        if ran_out(self.attack_clock):
            self.lose("too slow")
        elif int(self.attack_clock - 1e-6) < before and before <= 5:
            self.tell("hurry", before)

    # ---- the puck --------------------------------------------------------
    def send(self, place: tuple, way: tuple, squares: int) -> None:
        """The puck slides free from here."""
        self.puck, self.state, self.shot = place, LOOSE, None
        self.slide, self.slide_way, self.timer = squares, way, SLIDE
        self.bounced = False
        self.end_reaches()

    def spill(self, place: tuple, way: tuple) -> None:
        """The puck jumps back into play. Someone may be there already."""
        self.send(place, way, 1)
        self.tell("rebound", place)
        if self.only_shots:
            self.finish("missed")
            return
        if place == self.place:
            self.recover()
        elif any(d.place == place for d in self.defenders):
            self.lose("cut off")

    def slide_puck(self) -> None:
        if not self.slide:
            if self.puck == self.place and ran_out(self.shaken):
                self.recover()               # it stopped at your feet
            return
        self.timer -= TICK
        if not ran_out(self.timer):
            return
        self.timer = SLIDE
        self.slide -= 1
        place = (self.puck[0] + self.slide_way[0],
                 self.puck[1] + self.slide_way[1])
        if not on_ice(place):
            self.tell("boards", self.puck)
            if self.bounced:                 # it bounces only once
                self.slide = 0
                return
            self.bounced = True
            self.slide_way = -self.slide_way[0], -self.slide_way[1]
            place = (self.puck[0] + self.slide_way[0],
                     self.puck[1] + self.slide_way[1])
        self.puck = place
        self.tell("slide", place)
        if place == self.place and ran_out(self.shaken):
            self.recover()
        elif any(d.place == place for d in self.defenders):
            self.lose("cut off")

    def fly(self) -> None:
        shot = self.shot
        shot.wait -= TICK
        if not ran_out(shot.wait):
            return
        shot.wait += shot.pace
        shot.steps += 1
        self.puck = shot.path[shot.steps - 1]
        if shot.bounce and shot.steps == shot.bounce:
            self.tell("banked", shot.aim)
            if not self.you_keep:            # only now can it be read
                self.goalie_wait = self.level.react
        if shot.steps == len(shot.path):
            self.at_the_net(shot)
            return
        self.tell("puck", self.puck)
        gone = shot.steps / len(shot.path) * shot.length
        if any(d.place == self.puck for d in self.defenders):
            self.block()
        elif gone >= puck_range(shot.power):
            self.send(self.puck, AHEAD, 0)
            self.tell("weak")
            if self.only_shots:
                self.finish("missed")

    def block(self) -> None:
        """A shot that hits a defender jumps back toward the center."""
        self.tell("block")
        path = [self.shot.start, *self.shot.path]
        self.spill(path[self.shot.steps - 1], BACK)

    def at_the_net(self, shot: Shot) -> None:
        tally = self.tally[self.team]
        column, row = shot.start
        side = (shot.aim > MIDDLE) - (shot.aim < MIDDLE)
        if shot.power > BEST:                # against the glass and back
            self.tell("glass")
            self.spill((GOAL - 2, shot.aim), BACK)
        elif not shot.bank and abs(row - shot.aim) > SHARP * (GOAL - column):
            self.tell("post")
            self.spill((GOAL - 2, shot.aim + side), BACK)
        elif self.goalie != shot.aim:
            tally.goals += 1
            self.scores[self.team] += 1
            self.power[self.team] = 0.0      # a goal ends the power play
            self.finish("goal")
        elif shot.power <= HOLDS:
            tally.saved += 1
            self.finish("save")
        else:                                # too hard to hold
            tally.saved += 1
            self.tell("pads")
            self.spill((GOAL - 2, shot.aim + side), BACK)

    def finish(self, how: str, *details) -> None:
        """The attack is over."""
        self.state, self.timer = SHOW, PAUSE
        self.held = self.tapped = None
        self.goalie_way = 0
        self.ended = how
        self.tell(how, *details)

    def lose(self, how: str, *details) -> None:
        self.tally[self.team].lost += 1
        self.finish(how, *details)

    def next_attack(self) -> None:
        if self.rules.drill == "draws":
            self.set_up_face_off()
        elif self.practice:
            self.set_up(CENTER)
        elif self.ended == "goal" and self.period > 3:
            self.end_game()                  # the first goal in overtime wins
            return
        elif ran_out(self.clock):
            tied = self.scores[0] == self.scores[1]
            if self.period > 3 or self.period == 3 and not (
                    tied and self.rules.overtime):
                self.end_game()
                return
            self.period += 1
            self.clock = self.rules.period_seconds
            self.tell("period", self.period)
            self.set_up_face_off()
        elif self.ended == "goal":
            self.set_up_face_off()
        else:
            self.team = 1 - self.team
            self.set_up(OWN_END)
        self.tell("next")

    def end_game(self) -> None:
        self.state = OVER
        self.tell("game over")

    @property
    def winner(self) -> int | None:
        """0, 1, or None for a tie."""
        home, visitor = self.scores
        return None if home == visitor else 0 if home > visitor else 1

    # ---- the defenders ---------------------------------------------------
    def move_defenders(self) -> None:
        if self.state == FLIGHT or self.rules.drill == "banks":
            return
        for defender in list(self.defenders):
            if defender.reach > 0:
                defender.reach -= TICK
                if distance(defender.place, self.place) != 1:
                    defender.reach, defender.wait = 0.0, OFF_BALANCE
                    self.tell("slip", defender.number)
                elif ran_out(defender.reach):
                    self.check(defender)
                    return
                continue
            defender.wait -= TICK
            if ran_out(defender.wait):
                defender.wait = self.level.beat
                self.defend(defender)
                if self.state not in MOVING:
                    return

    def is_foul(self, defender: Defender) -> bool:
        """A defender may check you only from the front."""
        return (self.rules.penalties and not self.power_play
                and defender.place[0] <= self.place[0])

    def check(self, defender: Defender) -> None:
        """The defender hits you. From the side or behind is a penalty."""
        defender.reach, defender.wait = 0.0, self.level.beat
        if self.is_foul(defender):
            self.power[self.team] = POWER_PLAY
            self.defenders.remove(defender)
            self.boxed = defender
            clock, place = self.attack_clock, self.place
            for other in self.defenders:     # give the skater some room
                if distance(other.place, place) < 2:
                    other.place = self.free_square(other)
            self.give_puck(place)
            self.attack_clock = max(10.0, clock)
            self.tell("penalty", defender.number)
            return
        self.tell("check", defender.number)
        dx = self.place[0] - defender.place[0]
        ways = (UP, DOWN) if dx else (AHEAD, BACK)
        way = ways[self.dice.randrange(2)]   # it is heard at once
        if self.place in BEHIND:             # there is only one way out
            way = BACK
        self.shaken, self.moving, self.tapped = SHAKEN, None, None
        self.send(self.place, way, 2)

    def free_square(self, defender: Defender) -> tuple:
        """The nearest one to a defender that is not beside the skater."""
        taken = [d.place for d in self.defenders]
        squares = [(column, row) for column in range(GOAL)
                   for row in range(ROWS)
                   if (column, row) not in taken
                   and distance((column, row), self.place) > 1]
        return min(squares, key=lambda s: (distance(s, defender.place), s))

    def back_to_full_strength(self) -> None:
        if self.boxed:
            defender, self.boxed = self.boxed, None
            defender.place = (CENTER[0], ROWS - 1)       # the box is there
            defender.place = self.free_square(defender)
            defender.reach, defender.wait = 0.0, self.level.beat
            self.defenders.append(defender)
            self.defenders.sort(key=lambda d: d.number)
        self.tell("full strength")

    def defend(self, defender: Defender) -> None:
        """One step: to the puck, to the skater, or back to the lane."""
        goal = self.puck if self.state == LOOSE else self.place
        near = min(self.defenders, key=lambda d: (
            distance(d.place, goal), d.number))
        if self.state == LOOSE:
            if defender is near:
                self.walk(defender, goal)
                if defender.place == self.puck:
                    self.lose("cut off")
            else:
                self.walk(defender, self.lane(defender))
            return
        away = distance(defender.place, self.place)
        if away == 1:
            if (self.is_foul(defender)
                    and self.dice.random() >= self.level.foul):
                self.walk(defender, self.lane(defender))
                return
            defender.reach = self.level.check
            self.tell("reach", defender.number)
        elif defender is near and away <= self.level.sight:
            self.walk(defender, self.place)
        else:
            self.walk(defender, self.lane(defender))

    def lane(self, defender: Defender) -> tuple:
        """Each holds a lane in front of the net, and leans to the skater."""
        home = (4, 2, 3)[defender.number]
        row = self.place[1]
        return (max(4, min(6, self.place[0] + 2)),
                home + (row > home) - (row < home))

    def walk(self, defender: Defender, goal: tuple) -> None:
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
            place = x + dx, y + dy
            if place not in taken and on_ice(place):
                defender.place = place
                self.tell("defender", defender.number)
                return

    # ---- the goalie ------------------------------------------------------
    def move_goalie(self) -> None:
        self.goalie_wait -= TICK
        if self.you_keep:
            if self.goalie_way and ran_out(self.goalie_wait):
                self.goalie_wait = YOUR_GOALIE
                self.shift_goalie(self.goalie_way)
        elif ran_out(self.goalie_wait):
            if self.state == FLIGHT:
                if not self.shot.seen:       # wait for the board
                    return
                self.goalie_wait = self.level.move
                goal = self.shot.aim
            else:
                self.goalie_wait = self.level.sway
                follow = max(SPOTS[0], min(SPOTS[-1], (
                    self.puck or self.place)[1]))
                goal = (follow if self.dice.random() < 0.65
                        else self.dice.choice(SPOTS))
            self.shift_goalie((goal > self.goalie) - (goal < self.goalie))
        self.poke()

    def keep(self, way: int) -> None:
        """You are the goalie: a key for up or down went down or up."""
        self.goalie_way = way
        if self.you_keep and way and self.state in MOVING \
                and ran_out(self.goalie_wait):
            self.goalie_wait = YOUR_GOALIE
            self.shift_goalie(way)

    def shift_goalie(self, way: int) -> None:
        if way and self.goalie + way in SPOTS:
            self.goalie += way
            self.tell("goalie", self.goalie)

    def poke(self) -> None:
        """The goalie's stick knocks the puck away if you come too near."""
        near = (self.state in (LIVE, METER) and not self.standing
                and self.place[0] < GOAL
                and GOAL - self.place[0] <= COMES_OUT
                and abs(self.place[1] - self.goalie) <= COMES_OUT)
        if not near:
            self.goalie_poke = 0.0
        elif not self.goalie_poke:
            self.goalie_poke = POKE
            self.tell("comes out")
        else:
            self.goalie_poke -= TICK
            if ran_out(self.goalie_poke):
                self.tell("poke")
                self.shaken, self.moving, self.tapped = SHAKEN, None, None
                self.send(self.place, BACK, 3)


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
            if g.meter_level >= self.power:
                g.release()
            return
        if self.wait > 0:
            return
        self.wait = self.dice.uniform(0.28, 0.45)
        if g.state == READY:
            g.begin()
            self.wait = self.dice.uniform(0.6, 1.4)
        elif g.state == LOOSE:
            if distance(g.place, g.puck) <= 1:
                g.reach_puck()
            else:
                self.toward(g.puck)
        elif g.state == LIVE:
            left = GOAL - g.place[0]
            pressed = any(distance(d.place, g.place) <= 1
                          for d in g.defenders)
            if (g.rules.drill == "goalie" or left <= 3 or (left <= 5 and (
                    pressed or self.dice.random() < 0.25))
                    or min(g.clock, g.attack_clock) < 3):
                self.shoot()
            else:
                self.toward((GOAL, MIDDLE))

    def shoot(self) -> None:
        g = self.game
        column, row = g.place
        aims = [aim for aim in SPOTS
                if abs(row - aim) <= SHARP * (GOAL - column)] or [MIDDLE]
        if g.rules.level != "easy" and len(aims) > 1 and g.goalie in aims:
            aims.remove(g.goalie)            # not straight at the goalie
        g.aim = self.dice.choice(aims)       # nobody can tell from outside
        g.bank = 0
        if g.rules.level != "easy" and self.dice.random() < 0.15:
            g.bank = 1 if row >= MIDDLE else -1
        self.power = self.dice.choice(g.level.powers)
        while puck_range(self.power) < Shot(g.place, g.aim, self.power,
                                            g.bank).length:
            self.power += 1
        g.press_shot()

    def toward(self, goal: tuple) -> None:
        """The step that gets closest without ending next to a defender."""
        g = self.game
        best, choice = 99.0, None
        for way in (AHEAD, UP, DOWN, BACK):
            spot = g.place[0] + way[0], g.place[1] + way[1]
            near = [distance(d.place, spot) for d in g.defenders]
            if not on_ice(spot) or 0 in near:
                continue
            cost = distance(spot, goal) + 1.5 * near.count(1) \
                + self.dice.random() * 0.4
            if cost < best:
                best, choice = cost, way
        if choice:
            g.hold(choice)
            g.hold(None)
