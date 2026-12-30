"""Rules of LED Lantern. No sound, picture or keys here.

You fly the Lantern, a small salvage tug in a dark field of drifting things.
Crack the geodes, shatter the shards that fly out of them, and catch sparks to
repair the hull. Moths come to your light. The field wraps around: whoever
leaves it at one edge comes back at the other.
"""
import math
import random
from dataclasses import dataclass

from engine import TICK, Engine, ran_out

WIDE, HIGH = 1000, 700               # the size of the field

READY, SET, LIVE, OVER = "ready", "set", "live", "over"
LEFT, RIGHT, THRUST, BRAKE, FIRE, TRACK = (
    "left", "right", "thrust", "brake", "fire", "track")
GEODE, SHARD, MOTH, SPARK = "geode", "shard", "moth", "spark"

SHIP_RADIUS = 14
TURN_RATE = math.radians(170)        # in a second
CLICK = math.radians(30)             # you hear a click for each such turn
PUSH = 260.0                         # thrust, in a second
DRAG, STOPPING = 0.35, 2.5           # share of speed lost: drifting, braking
MAX_SPEED = 260.0
FULL_HULL = 4
SAFE_TIME, SAFE_START = 3.0, 2.0     # nothing can hit you
SHOT_SPEED, SHOT_LIFE, SHOT_DELAY = 600.0, 0.8, 0.22
# Some screen readers turn a key that is held into a row of short taps. So
# each press counts for at least this long.
TAP_TIME = 0.09
SET_TIME = 0.9
SPARK_LIFE = 20.0
SPARK_CHANCE = 0.3                   # a shard leaves a spark
MOST_GEODES, MOST_MOTHS = 7, 5
CLEAR = 50                           # points, times the number of the sector
LOOK_AHEAD = 1.3                     # the crash warning, in seconds
DRILL_WAIT = 1.2                     # before the next one in practice
DRILLS = ("aim", "sparks", "dodge", "moths")


@dataclass(frozen=True)
class Kind:
    radius: float
    slow: float                      # slowest and fastest
    fast: float
    points: int


KINDS = {GEODE: Kind(38, 25, 55, 10), SHARD: Kind(20, 50, 95, 25),
         MOTH: Kind(17, 70, 70, 60), SPARK: Kind(16, 15, 30, 5)}


@dataclass(frozen=True)
class Level:
    pace: float                      # how fast everything else moves
    width: float                     # how wide your shots are
    help: float                      # how fast F turns you, 1 is full speed
    quicken: float                   # the pace grows by this in each sector
    moth_wait: float                 # seconds between moths
    geodes: int                      # more of them in each sector


LEVELS = {"easy": Level(0.6, 14, 1.0, 0.02, 14.0, 0),
          "standard": Level(1.0, 8, 0.6, 0.05, 10.0, 0),
          "challenging": Level(1.4, 3, 0.3, 0.08, 6.0, 1)}
SECTORS = ("Quiet Shoals", "Glass Orchard", "The Low Choir", "Tinder Reach",
           "Moth Harbor", "The Long Hush", "Brindle Deep", "Last Lamp")


@dataclass(frozen=True)
class Rules:
    level: str = "standard"
    sectors: int = 0                 # 0: it goes on for ever
    drill: str = ""


@dataclass
class Tally:
    """Numbers for the K key."""
    shots: int = 0
    hits: int = 0
    sparks: int = 0
    crashes: int = 0
    good: int = 0                    # practice: dodged
    count: int = 0


class Thing:
    """Anything that drifts, and your shots."""

    def __init__(self, number, kind, x, y, vx, vy, life=math.inf):
        self.number, self.kind = number, kind
        self.radius = KINDS[kind].radius if kind in KINDS else 0
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = life

    def move(self) -> None:
        self.x = (self.x + self.vx * TICK) % WIDE
        self.y = (self.y + self.vy * TICK) % HIGH
        self.life -= TICK


def offset(a, b) -> tuple[float, float]:
    """The shortest way from a to b on a field that wraps around."""
    return ((b.x - a.x + WIDE / 2) % WIDE - WIDE / 2,
            (b.y - a.y + HIGH / 2) % HIGH - HIGH / 2)


def half_turn(angle: float) -> float:
    """The same angle, from minus half a turn to half a turn."""
    return (angle + math.pi) % math.tau - math.pi


def closest_pass(dx, dy, vx, vy, limit) -> tuple[float, float] | None:
    """When, and how near, something passes. None if not within the limit."""
    speed = vx * vx + vy * vy
    if not speed:
        return None
    when = -(dx * vx + dy * vy) / speed
    if not 0 <= when <= limit:
        return None
    return when, math.hypot(dx + vx * when, dy + vy * when)


class Game(Engine):
    def __init__(self, rules: Rules, seed: int):
        super().__init__()
        self.rules, self.seed = rules, seed
        self.level = LEVELS[rules.level]
        self.rng = random.Random(seed)
        self.state, self.timer = READY, 0.0
        self.x, self.y, self.vx, self.vy = WIDE / 2, HIGH / 2, 0.0, 0.0
        self.heading = 0.0           # clockwise, 0 is up
        self.steer = 0.0             # the stick of a controller, -1 to 1
        self.held: set[str] = set()
        self.until: dict[str, int] = {}
        self.hull, self.score, self.sector = FULL_HULL, 0, 0
        self.safe = self.reload = 0.0
        self.things: list[Thing] = []
        self.shots: list[Thing] = []
        self.moths_left, self.moth_timer = 0, 0.0
        self.wait = 0.0              # practice: until the next one
        self.numbers = 0
        self.won = False
        self.tally = Tally()
        if not rules.drill:
            self.next_sector()

    @property
    def practice(self) -> bool:
        return bool(self.rules.drill)

    @property
    def pace(self) -> float:
        """How fast everything else moves. It grows with the sectors."""
        return self.level.pace * (
            1 + self.level.quicken * max(0, self.sector - 1))

    @property
    def title(self) -> str:
        return SECTORS[(self.sector - 1) % len(SECTORS)]

    # ---- what the player does --------------------------------------------
    def begin(self) -> None:
        if self.state == READY:
            self.state, self.timer = SET, SET_TIME
            self.tell("set")

    def press(self, action: str) -> None:
        self.held.add(action)
        self.until[action] = self.ticks + round(TAP_TIME / TICK)

    def release(self, action: str) -> None:
        self.held.discard(action)

    def let_go(self) -> None:
        self.held.clear()
        self.until.clear()
        self.steer = 0.0

    def doing(self, action: str) -> bool:
        return (action in self.held
                or self.ticks <= self.until.get(action, -1))

    # ---- putting things in the field -------------------------------------
    def add(self, kind, x, y, vx, vy, life=math.inf) -> Thing:
        self.numbers += 1
        thing = Thing(self.numbers, kind, x, y, vx, vy, life)
        self.things.append(thing)
        return thing

    def drift(self, kind: str, x: float, y: float) -> Thing:
        """Something that starts here and goes any way."""
        speed = self.rng.uniform(
            KINDS[kind].slow, KINDS[kind].fast) * self.pace
        angle = self.rng.uniform(0, math.tau)
        return self.add(kind, x, y, speed * math.sin(angle),
                        speed * math.cos(angle),
                        SPARK_LIFE if kind == SPARK else math.inf)

    def far_spot(self) -> tuple[float, float]:
        """A place well away from you."""
        angle = self.rng.uniform(0, math.tau)
        far = self.rng.uniform(260, 340)
        return ((self.x + far * math.sin(angle)) % WIDE,
                (self.y + far * math.cos(angle)) % HIGH)

    def next_sector(self) -> None:
        """The next sector is laid out, and waits for you to start."""
        self.sector += 1
        self.state = READY
        self.vx = self.vy = 0.0      # you come to rest
        self.shots = []
        for _ in range(min(1 + self.sector + self.level.geodes, MOST_GEODES)):
            self.drift(GEODE, *self.far_spot())
        self.moths_left = min(self.sector - 1, MOST_MOTHS)
        self.moth_timer = self.level.moth_wait

    # ---- where things are ------------------------------------------------
    def bearing(self, thing: Thing) -> tuple[float, float]:
        """Distance, and angle: 0 is ahead, above 0 is to the right."""
        dx, dy = offset(self, thing)
        return math.hypot(dx, dy), half_turn(
            math.atan2(dx, -dy) - self.heading)

    def nearby(self) -> list[tuple[float, float, Thing]]:
        """Everything, the nearest first."""
        return sorted(((*self.bearing(t), t) for t in self.things),
                      key=lambda each: each[0])

    def targets(self) -> list[Thing]:
        return [t for t in self.things if t.kind != SPARK]

    @property
    def armed(self) -> bool:
        """Can you shoot? Not where you practice something else."""
        return self.rules.drill not in ("sparks", "dodge")

    def on_target(self) -> bool:
        """Would a shot hit now?"""
        if not self.armed:
            return False
        x = self.vx + SHOT_SPEED * math.sin(self.heading)
        y = self.vy - SHOT_SPEED * math.cos(self.heading)
        for thing in self.targets():
            found = closest_pass(*offset(self, thing), thing.vx - x,
                                 thing.vy - y, SHOT_LIFE)
            if found and found[1] < thing.radius + self.level.width:
                return True
        return False

    def danger(self) -> Thing | None:
        """Something that is about to hit you."""
        if self.safe > 0:
            return None
        soonest = None
        for thing in self.targets():
            found = closest_pass(*offset(self, thing), thing.vx - self.vx,
                                 thing.vy - self.vy, LOOK_AHEAD)
            if found and found[1] < thing.radius + SHIP_RADIUS + 4 and (
                    soonest is None or found[0] < soonest[0]):
                soonest = found[0], thing
        return soonest and soonest[1]

    def aim_error(self, thing: Thing) -> float:
        """How far to turn, so that a shot meets this."""
        dx, dy = offset(self, thing)
        time = math.hypot(dx, dy) / SHOT_SPEED
        dx += (thing.vx - self.vx) * time
        dy += (thing.vy - self.vy) * time
        return half_turn(math.atan2(dx, -dy) - self.heading)

    # ---- one step --------------------------------------------------------
    def tick(self) -> None:
        if self.state == SET:
            self.timer -= TICK
            if ran_out(self.timer):
                self.state = LIVE
                self.safe = max(self.safe, SAFE_START)
                self.tell("go")
        elif self.state == LIVE:
            self.live()

    def live(self) -> None:
        self.fly()
        self.fire()
        for thing in self.things:
            if thing.kind == MOTH:
                self.chase(thing)
            thing.move()
            if thing.life <= 0:
                self.tell("faded")
        self.things = [t for t in self.things if t.life > 0]
        self.move_shots()
        self.collide()
        if self.state != LIVE:
            return
        if self.practice:
            self.drill()
            return
        self.send_moths()
        if not self.targets() and not self.moths_left:
            self.finish_sector()

    def finish_sector(self) -> None:
        bonus = CLEAR * self.sector
        self.score += bonus
        if self.sector == self.rules.sectors:
            self.state, self.won = OVER, True
            self.tell("sector_done", bonus)
            self.tell("over", True)
            return
        self.next_sector()
        self.tell("sector_done", bonus)

    def turning(self) -> float:
        """How far you turn in this step."""
        way = self.doing(RIGHT) - self.doing(LEFT) + self.steer
        most = TURN_RATE * TICK
        goals = (self.targets() if self.armed else
                 self.things)        # where you cannot shoot, face it
        if not way and self.doing(TRACK) and goals:
            nearest = min(goals, key=lambda t: self.bearing(t)[0])
            most *= self.level.help
            return max(-most, min(most, self.aim_error(nearest)))
        return max(-1.0, min(1.0, way)) * most

    def fly(self) -> None:
        turn = self.turning()
        before = math.floor(self.heading / CLICK)
        self.heading += turn
        if math.floor(self.heading / CLICK) != before:
            self.tell("click", 1 if turn > 0 else -1)
        self.heading %= math.tau
        if self.doing(THRUST):
            self.vx += PUSH * math.sin(self.heading) * TICK
            self.vy -= PUSH * math.cos(self.heading) * TICK
        slow = math.exp(-(STOPPING if self.doing(BRAKE) else DRAG) * TICK)
        speed = math.hypot(self.vx, self.vy)
        if speed > MAX_SPEED:
            slow *= MAX_SPEED / speed
        self.vx *= slow
        self.vy *= slow
        self.x = (self.x + self.vx * TICK) % WIDE
        self.y = (self.y + self.vy * TICK) % HIGH
        self.safe = max(0.0, self.safe - TICK)

    def fire(self) -> None:
        self.reload = max(0.0, self.reload - TICK)
        if self.doing(FIRE) and self.armed and ran_out(self.reload):
            self.reload = SHOT_DELAY
            self.tally.shots += 1
            self.shots.append(Thing(
                0, "shot", self.x, self.y,
                self.vx + SHOT_SPEED * math.sin(self.heading),
                self.vy - SHOT_SPEED * math.cos(self.heading), SHOT_LIFE))
            self.tell("shot")

    def chase(self, moth: Thing) -> None:
        """Moths swing wide, and never turn sharply."""
        dx, dy = offset(moth, self)
        far = math.hypot(dx, dy) or 1.0
        speed = KINDS[MOTH].fast * self.pace
        ease = 1.5 * TICK
        moth.vx += (speed * dx / far - moth.vx) * ease
        moth.vy += (speed * dy / far - moth.vy) * ease

    def send_moths(self) -> None:
        if not self.moths_left:
            return
        self.moth_timer -= TICK
        if ran_out(self.moth_timer) or not self.targets():
            self.moths_left -= 1
            self.moth_timer = self.level.moth_wait
            moth = self.drift(MOTH, *self.far_spot())
            self.tell("moth", self.bearing(moth)[1])

    def move_shots(self) -> None:
        flying = []
        for shot in self.shots:
            shot.move()
            struck = next((t for t in self.targets() if math.hypot(
                *offset(shot, t)) < t.radius + self.level.width), None)
            if struck:
                self.tally.hits += 1
                if not self.practice:
                    self.score += KINDS[struck.kind].points
                self.break_up(struck)
            elif shot.life > 0:
                flying.append(shot)
        self.shots = flying

    def break_up(self, thing: Thing, sparks: bool = True) -> None:
        self.tell("broken", thing.kind, self.bearing(thing)[1])
        self.things.remove(thing)
        if self.practice:
            return
        if thing.kind == GEODE:
            for _ in range(2):
                self.drift(SHARD, thing.x, thing.y)
        elif (thing.kind == SHARD and sparks
              and self.rng.random() < SPARK_CHANCE):
            self.drift(SPARK, thing.x, thing.y)

    def collide(self) -> None:
        for thing in list(self.things):
            if self.bearing(thing)[0] >= thing.radius + SHIP_RADIUS:
                continue
            if thing.kind == SPARK:
                self.things.remove(thing)
                self.tally.sparks += 1
                if not self.practice:
                    self.score += KINDS[SPARK].points
                self.hull = min(FULL_HULL, self.hull + 1)
                self.tell("caught", self.hull)
            elif self.safe <= 0:
                self.crash(thing)
                if self.state != LIVE:
                    return

    def crash(self, thing: Thing) -> None:
        self.tally.crashes += 1
        self.break_up(thing, False)  # a spark here would mend it at once
        if not self.practice:
            self.hull -= 1
            self.safe = SAFE_TIME
        self.tell("crash", self.hull)
        if self.hull <= 0:
            self.state = OVER
            self.tell("over", False)
        elif self.rules.drill == "dodge":
            self.tell("judged", False)

    # ---- practice --------------------------------------------------------
    def drill(self) -> None:
        """One thing at a time, again and again."""
        self.safe = 0.0
        if self.things:
            self.wait = DRILL_WAIT
            if self.rules.drill == "dodge":
                self.judge(self.things[0])
            return
        self.wait -= TICK
        if not ran_out(self.wait):
            return
        self.tally.count += 1
        kind = {"aim": GEODE, "sparks": SPARK, "dodge": GEODE,
                "moths": MOTH}[self.rules.drill]
        thing = self.drift(kind, *self.far_spot())
        if kind == SPARK:
            thing.life = math.inf
        elif kind == MOTH:
            self.tell("moth", self.bearing(thing)[1])
        elif self.rules.drill == "aim":
            thing.vx = thing.vy = 0.0
        else:                        # straight at you, and you stand still
            self.vx = self.vy = 0.0
            dx, dy = offset(thing, self)
            speed = 150 * self.pace / math.hypot(dx, dy)
            thing.vx, thing.vy = dx * speed, dy * speed

    def judge(self, thing: Thing) -> None:
        """It missed you once it is going away."""
        dx, dy = offset(self, thing)
        away = dx * (thing.vx - self.vx) + dy * (thing.vy - self.vy)
        if away > 0 and math.hypot(dx, dy) > 110:
            self.things.remove(thing)
            self.tally.good += 1
            self.tell("judged", True)
