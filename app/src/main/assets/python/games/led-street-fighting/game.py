"""Rules of LED Street Fighting. No sound, picture or keys here.

An abstract arcade challenge: walk through sectors made of lights, collect
tokens, and outscore digital challengers by tagging them. Nobody gets hurt. A
tagged challenger loses sparks, and goes home without them.
"""
import random
from collections import deque
from dataclasses import dataclass, field

from engine import TICK, Engine, ran_out

ROWS, WINDOW = 5, 12                 # what can be seen at one time
UP, DOWN, LEFT, RIGHT = (0, 1), (0, -1), (-1, 0), (1, 0)
WAYS = (UP, DOWN, LEFT, RIGHT)

READY, SET, LIVE, SHOW, OVER = "ready", "set", "live", "show", "over"
IDLE, WINDUP, STRIKE, RECOVERY, GUARD = (
    "idle", "windup", "strike", "recovery", "guard")

SET_TIME, SHOW_TIME = 0.9, 2.4
STEP = 0.20                          # seconds for one step
SLOW_STEP = 0.45                     # and out of a slow square
DASH_WAIT = 0.45
FULL, LOW = 100.0, 30.0
GUARD_TIME, GUARD_REST, GUARD_DRAIN = 0.75, 0.30, 22.0
REGAIN = 12.0                        # energy that comes back in a second
DASH_COST = 8.0
STAGGER = 0.40                       # a tag stops whatever you were doing
SAFE = 1.2                           # after a tag, nobody can tag you
BREATHER = 0.6                       # between the windups of two rivals
TRIES = 3
TOKEN, CLEAR = 1, 5                  # points
TOKEN_CHARGE = 4.0                   # a token gives some charge back
COMBO_TIME = 5.0                     # advanced: the next tag scores 1 more
ARRIVE = 5                           # nobody arrives nearer than this
OPEN, CLOSED = 2.4, 1.6              # seconds of a fence
LAST_SECONDS = (30, 10, 5, 3, 2, 1)
DRILLS = ("walk", "tokens", "windup", "one", "two")


@dataclass(frozen=True)
class Action:
    name: str
    windup: float
    active: float
    recovery: float
    far: int                         # squares away, also diagonally
    points: int
    cost: float
    drain: float                     # charge that it takes from you


TAG = Action("tag", 0.25, 0.10, 0.30, 1, 1, 6.0, 18.0)
PULSE = Action("pulse", 0.45, 0.15, 0.55, 2, 2, 16.0, 28.0)
ACTIONS = (TAG, PULSE)


@dataclass(frozen=True)
class Level:
    slow: float                      # how much longer every windup takes
    think: float                     # seconds between a rival's steps
    react: float                     # seconds before it can answer you
    wits: float                      # how often it does
    eager: float                     # how often it tags when it can
    rivals: int                      # at the same time
    sparks: int                      # points that send it home


@dataclass(frozen=True)
class Style:
    title: str
    about: str
    guard: float = 1.0
    roam: float = 0.2                # how often it walks somewhere else
    pulse: float = 0.3               # how often it takes the long one


@dataclass(frozen=True)
class Sector:
    title: str
    about: str
    columns: int
    need: int                        # tokens that open the exit
    extra: int                       # and more of them
    blocks: int
    slow: int
    fences: int
    rivals: int                      # all in all
    seconds: float


LEVELS = {
    "easy": Level(2.4, 0.80, 0.55, 0.20, 0.55, 1, 2),
    "standard": Level(1.9, 0.60, 0.40, 0.40, 0.70, 2, 2),
    "challenging": Level(1.6, 0.45, 0.30, 0.60, 0.85, 2, 3)}
STYLES = (
    Style("Blinker", "comes straight to you", 0.5, 0.10, 0.2),
    Style("Echo", "guards well", 1.6, 0.20, 0.4),
    Style("Zigzag", "wanders about", 0.8, 0.55, 0.3),
    Style("Static", "likes the long pulse", 0.9, 0.25, 0.8))
SECTORS = (
    Sector("Neon Plaza", "Open floor, with few blockers",
           24, 3, 1, 4, 0, 0, 2, 100.0),
    Sector("Lantern Market", "Stalls stand in the way",
           28, 4, 1, 14, 0, 0, 3, 120.0),
    Sector("Rain Arcade", "Wet floor, where steps are slow",
           28, 4, 1, 8, 14, 0, 3, 120.0),
    Sector("Gate Walk", "Fences of light that open and close",
           30, 4, 1, 8, 0, 3, 4, 130.0),
    Sector("Grand Floor", "Everything at once",
           34, 5, 1, 12, 10, 2, 5, 150.0))
PRACTICE = Sector("Practice floor", "A quiet place", 24, 3, 1, 8, 4, 1, 2,
                  999.0)


@dataclass(frozen=True)
class Rules:
    level: str = "standard"
    sectors: int = 5
    advanced: bool = False           # a combo scores more
    clock: bool = True
    rivals: int = 9                  # at most this many at a time
    endless: bool = False
    drill: str = ""


@dataclass
class Actor:
    """You, or a rival."""
    place: tuple[int, int]
    slot: int = -1                   # 0 and 1 for rivals
    style: Style | None = None
    sparks: int = 0
    energy: float = FULL
    phase: str = IDLE
    left: float = 0.0
    action: Action | None = None
    hit: bool = False
    step_wait: float = 0.0
    dash_wait: float = 0.0
    guard_wait: float = 0.0
    safe: float = 0.0
    think: float = 0.0
    noticed: bool = False


@dataclass
class Fence:
    """A whole column of light. Closed, nobody gets through."""
    column: int
    open: bool = True
    left: float = OPEN


@dataclass
class Tally:
    tokens: int = 0
    tags: int = 0
    tried: int = 0
    sent_home: int = 0
    guarded: int = 0
    taken: int = 0
    sectors: int = 0


@dataclass
class Trial:
    count: int = 0
    good: int = 0


@dataclass
class Floor:
    """One sector, as it is built from the seed."""
    columns: int
    blocks: set = field(default_factory=set)
    slow: set = field(default_factory=set)
    fences: list = field(default_factory=list)
    tokens: set = field(default_factory=set)
    exit: tuple = (0, 0)
    entry: tuple = (0, 2)
    middle: tuple = (0, 2)               # where you go on after half of it

    def inside(self, place: tuple) -> bool:
        return 0 <= place[0] < self.columns and 0 <= place[1] < ROWS

    def around(self, place: tuple):
        for way in WAYS:
            near = place[0] + way[0], place[1] + way[1]
            if self.inside(near) and near not in self.blocks:
                yield near

    def ways_from(self, start: tuple) -> dict:
        """How many steps it is from here to everywhere."""
        steps, todo = {start: 0}, deque([start])
        while todo:
            place = todo.popleft()
            for near in self.around(place):
                if near not in steps:
                    steps[near] = steps[place] + 1
                    todo.append(near)
        return steps


def build(sector: Sector, dice: random.Random) -> Floor:
    """A new floor. Every token and the exit can be reached from the entry,
    and no column is ever more than half blocked."""
    while True:
        floor = Floor(sector.columns)
        fences = [round(sector.columns * (n + 1) / (sector.fences + 1))
                  for n in range(sector.fences)]
        floor.fences = [Fence(c, left=OPEN + n * 0.7)
                        for n, c in enumerate(fences)]
        free = [(c, r) for c in range(3, sector.columns - 2)
                for r in range(ROWS)
                if all(abs(c - f) > 1 for f in fences)]
        dice.shuffle(free)
        for place in free:
            if len(floor.blocks) == sector.blocks:
                break
            if sum(b[0] == place[0] for b in floor.blocks) < 2:
                floor.blocks.add(place)
        free = [place for place in free if place not in floor.blocks]
        floor.slow = set(free[:sector.slow])
        floor.exit = sector.columns - 1, dice.randrange(ROWS)
        half = sector.columns // 2
        rows = sorted(range(ROWS), key=lambda r: abs(r - 2))
        floor.middle = next((c, r) for c in range(half, half + 4)
                            for r in rows if (c, r) not in floor.blocks
                            and c not in fences)
        count = sector.need + sector.extra
        for place in free[sector.slow:]:     # tokens keep apart
            if len(floor.tokens) < count and place != floor.middle and all(
                    max(abs(place[0] - t[0]), abs(place[1] - t[1])) > 2
                    for t in floor.tokens):
                floor.tokens.add(place)
        steps = floor.ways_from(floor.entry)
        wanted = {*floor.tokens, floor.exit, floor.middle}
        early = sum(t[0] < half for t in floor.tokens)
        if len(floor.tokens) == count and wanted <= steps.keys() \
                and 0 < early < count:
            return floor


class Game(Engine):
    LEVELS, STYLES, SECTORS = LEVELS, STYLES, SECTORS

    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__()
        self.rules, self.seed = rules, seed
        self.state, self.timer = READY, 0.0
        self.number = 0                      # of the sector, from 0
        self.score = 0
        self.sector_score = 0                # in this sector only
        self.charge, self.tries = FULL, TRIES
        self.tally, self.trial = Tally(), Trial()
        self.combo, self.combo_left = 0, 0.0
        self.held: tuple | None = None
        self.tapped: tuple | None = None
        self.guarding = False
        self.won = False
        self.enter()

    # ---- what is public --------------------------------------------------
    @property
    def practice(self) -> bool:
        return bool(self.rules.drill)

    @property
    def sector(self) -> Sector:
        return PRACTICE if self.practice else SECTORS[
            self.number % len(SECTORS)]

    @property
    def level_name(self) -> str:
        """An endless walk starts easy and gets harder."""
        if self.rules.endless:
            return ("easy" if self.number < 2 else
                    "standard" if self.number < 5 else "challenging")
        return self.rules.level

    @property
    def camera(self) -> int:
        """The first column that can be seen."""
        return max(0, min(self.floor.columns - WINDOW,
                          self.you.place[0] - 5))

    def visible(self, place: tuple) -> bool:
        return self.camera <= place[0] < self.camera + WINDOW

    @property
    def exit_open(self) -> bool:
        return self.found >= self.sector.need

    def fence_at(self, column: int) -> Fence | None:
        return next((f for f in self.floor.fences if f.column == column),
                    None)

    def blocked(self, place: tuple) -> str:
        """Why nobody can go there now, or nothing."""
        if not self.floor.inside(place):
            return "edge"
        if place in self.floor.blocks:
            return "blocker"
        fence = self.fence_at(place[0])
        return "fence" if fence and not fence.open else ""

    def distance(self, a: Actor, b: Actor | None = None) -> int:
        b = b or self.you
        return max(abs(a.place[0] - b.place[0]), abs(a.place[1] - b.place[1]))

    @property
    def nearest(self) -> Actor | None:
        seen = [r for r in self.rivals if self.visible(r.place)]
        return min(seen, key=lambda r: (self.distance(r), r.slot),
                   default=None)

    def goal(self) -> tuple | None:
        """The token that takes the fewest steps, of those in sight. If there
        is none, the exit, once it is open and in sight."""
        seen = [t for t in self.floor.tokens if self.visible(t)]
        if seen:
            steps = self.floor.ways_from(self.you.place)
            return min(seen, key=lambda t: (steps.get(t, 999), t))
        if self.exit_open and self.visible(self.floor.exit):
            return self.floor.exit
        return None

    def way_on(self) -> int:
        """Where to walk if nothing is in sight: 1 right, -1 left, or 0.
        The picture shows it as an arrow."""
        if self.goal():
            return 0
        if self.exit_open:
            return 1
        column = self.you.place[0]
        near = min(self.floor.tokens, key=lambda t: abs(t[0] - column),
                   default=self.floor.exit)
        return 1 if near[0] > column else -1

    def windup_time(self, action: Action) -> float:
        return action.windup * self.level.slow

    # ---- sectors ---------------------------------------------------------
    def enter(self) -> None:
        """A new sector, ready to begin."""
        dice = random.Random(f"{self.seed}/{self.number}")
        self.level = LEVELS[self.level_name]
        self.most = min(self.level.rivals, self.rules.rivals)
        self.dice = random.Random(f"{self.seed}/{self.number}/rivals")
        self.floor = build(self.sector, dice)
        self.you = Actor(self.floor.entry)
        self.rivals: list[Actor] = []
        self.found, self.half = 0, False
        self.sector_score = 0
        self.clock = self.sector.seconds
        self.breather = 0.0                  # until a rival may tag again
        drill = self.rules.drill
        count = 0 if drill in ("walk", "tokens") else self.sector.rivals
        if self.level_name == "easy" and not self.practice:
            count = (count + 1) // 2
        if drill:
            self.most = {"two": 2}.get(drill, 1 if count else 0)
        # Each one arrives when you get far enough.
        self.waiting = [
            (1 if drill else round(
                3 + n * (self.sector.columns - 10) / max(1, count)),
             STYLES[(self.number + n) % len(STYLES)]) for n in range(count)]
        if drill == "walk":
            self.floor.tokens.clear()
        if drill == "windup":
            self.floor.blocks.clear()
            self.floor.tokens.clear()
            self.you.place = 5, 2
        self.state = READY

    def begin(self) -> None:
        if self.state == READY:
            self.state, self.timer = SET, SET_TIME
            self.tell("set")

    # ---- the clock -------------------------------------------------------
    def tick(self) -> None:
        if self.state == SET:
            self.timer -= TICK
            if ran_out(self.timer):
                self.state = LIVE
                self.tell("go")
        elif self.state == SHOW:
            self.timer -= TICK
            if ran_out(self.timer):
                self.after_show()
        elif self.state == LIVE:
            self.run()

    def run(self) -> None:
        """One step. Walks first, then rivals decide, then strikes land."""
        if self.you.step_wait <= TICK / 2 and (self.tapped or self.held):
            way, self.tapped = self.tapped or self.held, None
            self.step(self.you, way)
        if self.state != LIVE:               # through the exit
            return
        self.run_fences()
        self.arrive()
        for rival in list(self.rivals):
            self.decide(rival)
        self.breather = max(0.0, self.breather - TICK)
        self.combo_left = max(0.0, self.combo_left - TICK)
        if self.combo_left <= 0:
            self.combo = 0
        for actor in (self.you, *self.rivals):
            self.run_actor(actor)
        self.settle()
        if self.state == LIVE:
            self.run_clock()

    def run_clock(self) -> None:
        if self.practice or not self.rules.clock:
            return
        before, self.clock = self.clock, max(0.0, self.clock - TICK)
        for second in LAST_SECONDS:
            if before > second >= self.clock:
                self.tell("time", second)
        if ran_out(self.clock):
            self.lose_try("time")

    def run_fences(self) -> None:
        for fence in self.floor.fences:
            fence.left -= TICK
            if not ran_out(fence.left):
                continue
            if fence.open and any(a.place[0] == fence.column
                                  for a in (self.you, *self.rivals)):
                fence.left = 0.1             # it never closes on anyone
                continue
            fence.open = not fence.open
            fence.left = OPEN if fence.open else CLOSED
            self.tell("fence", fence.column, fence.open)

    # ---- moving ----------------------------------------------------------
    def hold(self, way: tuple | None) -> None:
        """An arrow goes down, or None when all are up."""
        self.held = way
        if way is None or self.state != LIVE:
            return
        if self.you.step_wait > 0:
            self.tapped = way
        else:
            self.step(self.you, way)

    def taken(self, place: tuple, by: Actor) -> bool:
        return any(a.place == place for a in (self.you, *self.rivals)
                   if a is not by)

    def step(self, actor: Actor, way: tuple, dash: bool = False) -> bool:
        if self.state != LIVE or actor.phase != IDLE or (
                actor.step_wait > 0 and not dash):
            return False
        place = actor.place[0] + way[0], actor.place[1] + way[1]
        mine = actor is self.you
        why = self.blocked(place)
        if mine and place == self.floor.exit and not self.exit_open:
            why = "exit"
        if not why and self.taken(place, actor):
            why = "rival"
        if why:
            if mine:
                self.tell("bump", why)
                actor.step_wait = STEP
            return False
        actor.step_wait = (SLOW_STEP if place in self.floor.slow else STEP)
        actor.place = place
        if mine:
            self.tell("dash" if dash else "step", place)
            self.arrived(way)
        else:
            self.tell("rival step", actor.slot)
        return True

    def arrived(self, way: tuple) -> None:
        """You are on a new square: a token, the half, or the exit."""
        place = self.you.place
        if place in self.floor.tokens:
            self.floor.tokens.remove(place)
            self.found += 1
            self.tally.tokens += 1
            self.charge = min(FULL, self.charge + TOKEN_CHARGE)
            self.gain(TOKEN)
            self.tell("token", self.found)
            if self.found == self.sector.need:
                self.tell("exit opens")
        if not self.half and place[0] >= self.floor.middle[0]:
            self.half = True
            self.tell("half way")
        if place == self.floor.exit and self.exit_open:
            self.finish_sector()
            return
        # What is ahead? This is what the picture shows, one square on.
        ahead = self.blocked((place[0] + way[0], place[1] + way[1]))
        if ahead:
            self.tell("ahead", ahead)

    def dash(self) -> None:
        """A quick step: where the arrow points, or away from a rival."""
        you = self.you
        if self.state != LIVE:
            return
        if you.phase != IDLE or you.dash_wait > 0:
            self.tell("locked")
            return
        if you.energy < DASH_COST:
            self.tell("tired")
            return
        way = self.held
        if not way:
            rival = self.nearest
            ways = [w for w in WAYS if self.can_go(w)]
            if not ways:
                self.tell("bump", "blocker")
                return
            if rival:
                def apart(w):
                    x = abs(you.place[0] + w[0] - rival.place[0])
                    y = abs(you.place[1] + w[1] - rival.place[1])
                    return max(x, y), x + y
                way = max(ways, key=apart)
            else:
                way = ways[0]
        if self.step(you, way, dash=True):
            you.energy -= DASH_COST
            you.dash_wait = DASH_WAIT

    def can_go(self, way: tuple) -> bool:
        place = self.you.place[0] + way[0], self.you.place[1] + way[1]
        return not self.blocked(place) and not self.taken(
            place, self.you) and (place != self.floor.exit or self.exit_open)

    # ---- actions and guards ----------------------------------------------
    def act(self, actor: Actor, action: Action) -> bool:
        if self.state != LIVE:
            return False
        mine = actor is self.you
        if actor.phase != IDLE:
            if mine:
                self.tell("locked")
            return False
        if actor.energy < action.cost:
            if mine:
                self.tell("tired")
            return False
        actor.energy -= action.cost
        actor.phase, actor.action = WINDUP, action
        actor.left, actor.hit = self.windup_time(action), False
        if mine:
            self.tally.tried += 1
            for rival in self.rivals:
                rival.noticed = False
        self.tell("windup", actor.slot, action.name, round(actor.left, 3))
        return True

    def set_guard(self, up: bool) -> None:
        self.guarding = up
        if up:
            self.raise_guard(self.you)
        elif self.you.phase == GUARD:
            self.drop_guard(self.you)

    def raise_guard(self, actor: Actor) -> bool:
        if self.state != LIVE:
            return False
        if actor.phase != IDLE or actor.guard_wait > 0 or actor.energy < 5:
            if actor is self.you:
                self.tell("locked")
            return False
        actor.phase, actor.left = GUARD, GUARD_TIME
        self.tell("guard", actor.slot)
        return True

    def drop_guard(self, actor: Actor) -> None:
        actor.phase, actor.left = IDLE, 0.0
        actor.guard_wait = GUARD_REST
        self.tell("guard down", actor.slot)

    def run_actor(self, actor: Actor) -> None:
        for name in ("step_wait", "dash_wait", "guard_wait", "safe"):
            setattr(actor, name, max(0.0, getattr(actor, name) - TICK))
        if actor.phase == IDLE:
            actor.energy = min(FULL, actor.energy + REGAIN * TICK)
            return
        actor.left -= TICK
        if actor.phase == GUARD:
            actor.energy = max(0.0, actor.energy - GUARD_DRAIN * TICK)
            if ran_out(actor.left) or actor.energy <= 0:
                self.drop_guard(actor)
        elif ran_out(actor.left):
            if actor.phase == WINDUP:
                actor.phase, actor.left = STRIKE, actor.action.active
            elif actor.phase == STRIKE:
                actor.phase = RECOVERY
                actor.left = actor.action.recovery
                if not actor.hit:
                    self.tell("miss", actor.slot)
            else:
                actor.phase, actor.left, actor.action = IDLE, 0.0, None

    def settle(self) -> None:
        """All strikes of this step, against the guards of this step."""
        you, landed = self.you, []
        if you.phase == STRIKE and not you.hit:
            near = [r for r in self.rivals
                    if self.distance(r) <= you.action.far]
            if near:                         # always the nearest one
                rival = min(near, key=lambda r: (self.distance(r), r.slot))
                you.hit = True
                landed.append((you, rival, you.action))
        for rival in self.rivals:
            if rival.phase == STRIKE and not rival.hit \
                    and self.distance(rival) <= rival.action.far:
                rival.hit = True
                landed.append((rival, you, rival.action))
        blocked = [target.phase == GUARD for _, target, _ in landed]
        for (actor, target, action), stopped in zip(landed, blocked):
            if stopped:
                self.tell("blocked", actor.slot)
                if target is you:
                    self.tally.guarded += 1
            elif actor is you:
                self.tag_rival(target, action)
            elif you.safe <= 0:
                self.tag_you(actor, action)
        if self.charge <= 0 and self.state == LIVE:
            self.lose_try("charge")

    def stagger(self, actor: Actor) -> None:
        if actor.phase != STRIKE:            # a strike may still land
            actor.phase, actor.left, actor.action = RECOVERY, STAGGER, None

    def tag_rival(self, rival: Actor, action: Action) -> None:
        points = action.points
        if self.rules.advanced:
            points += self.combo > 0
            self.combo, self.combo_left = self.combo + 1, COMBO_TIME
        self.tally.tags += 1
        self.gain(points)
        rival.sparks -= action.points
        self.tell("tagged", rival.slot, points, max(0, rival.sparks))
        if rival.sparks <= 0:
            self.rivals.remove(rival)
            self.tally.sent_home += 1
            self.tell("goes home", rival.slot, rival.style.title)
        else:
            self.stagger(rival)

    def tag_you(self, rival: Actor, action: Action) -> None:
        self.charge = max(0.0, self.charge - action.drain)
        if self.practice:
            self.charge = max(self.charge, LOW)
        self.tally.taken += 1
        self.combo, self.you.safe = 0, SAFE
        self.tell("drained", rival.slot, action.name)
        self.stagger(self.you)

    def gain(self, points: int) -> None:
        self.score += points
        self.sector_score += points

    # ---- rivals ----------------------------------------------------------
    def arrive(self) -> None:
        """Who comes next? Always in sight, and never close to you."""
        if len(self.rivals) >= self.most or not self.waiting \
                or self.you.place[0] < self.waiting[0][0]:
            return
        x, y = self.you.place
        steps = self.floor.ways_from(self.you.place)
        places = [p for p in steps if self.visible(p)
                  and max(abs(p[0] - x), abs(p[1] - y)) >= ARRIVE
                  and p != self.floor.exit and not self.fence_at(p[0])
                  and not self.taken(p, self.you)]
        if self.rules.drill == "windup":
            places = [(6, 2)]
        if not places:
            return
        _, style = self.waiting.pop(0)
        slot = 1 if any(r.slot == 0 for r in self.rivals) else 0
        rival = Actor(self.dice.choice(sorted(places)), slot, style,
                      self.level.sparks, think=1.2)
        self.rivals.append(rival)
        self.tell("arrives", slot, style.title)

    def decide(self, rival: Actor) -> None:
        """What a rival does. It uses only what everyone can see and hear."""
        level, you = self.level, self.you
        if self.rules.drill == "windup":
            self.dummy(rival)
            return
        # Your windup: guard or step away, after the reaction time.
        if you.phase == WINDUP and not rival.noticed and \
                self.windup_time(you.action) - you.left >= level.react:
            rival.noticed = True
            if self.distance(rival) <= you.action.far and \
                    self.dice.random() < level.wits * rival.style.guard:
                self.raise_guard(rival)
                return
        rival.think -= TICK
        if rival.think > 0 or rival.phase != IDLE:
            return
        rival.think = level.think * self.dice.uniform(0.7, 1.3)
        far = self.distance(rival)
        action = (PULSE if far == 2 or self.dice.random()
                  < rival.style.pulse * 0.5 else TAG)
        others = any(r.phase in (WINDUP, STRIKE) for r in self.rivals)
        if far <= action.far and not others and self.breather <= 0 \
                and you.safe <= 0 and self.visible(rival.place):
            if self.dice.random() < level.eager * (
                    rival.style.pulse if far == 2 else 1.0):
                if self.act(rival, action):
                    self.breather = (self.windup_time(action)
                                     + action.active + BREATHER)
                return
        if far > 1:
            self.walk(rival)

    def walk(self, rival: Actor) -> None:
        ways = [w for w in WAYS if self.free_for(rival, w)]
        if not ways:
            return
        if self.dice.random() < rival.style.roam:
            self.step(rival, self.dice.choice(ways))
            return
        steps = self.floor.ways_from(self.you.place)
        self.dice.shuffle(ways)
        self.step(rival, min(ways, key=lambda w: steps.get(
            (rival.place[0] + w[0], rival.place[1] + w[1]), 999)))

    def free_for(self, rival: Actor, way: tuple) -> bool:
        place = rival.place[0] + way[0], rival.place[1] + way[1]
        return (not self.blocked(place) and not self.taken(place, rival)
                and place != self.floor.exit)

    def dummy(self, rival: Actor) -> None:
        """Practice: the same tag or pulse again and again."""
        rival.sparks, rival.energy = 9, FULL
        rival.think -= TICK
        if rival.phase == IDLE and rival.think <= 0:
            if self.trial.count % 6 < 3:
                self.act(rival, TAG)
            else:
                self.act(rival, PULSE)
            rival.think = 2.6
            self.trial.count += 1
            self.before = self.tally.taken, self.tally.guarded
        elif rival.phase == RECOVERY and rival.action and rival.noticed:
            rival.noticed = False
            taken, guarded = self.before
            good = self.tally.taken == taken
            self.trial.good += good
            self.tell("judged", "guarded" if self.tally.guarded > guarded
                      else "away" if good else "tagged")
        elif rival.phase == WINDUP:
            rival.noticed = True

    # ---- tries, sectors and the end --------------------------------------
    def stand_still(self) -> None:
        self.tapped, self.combo = None, 0
        for actor in (self.you, *self.rivals):
            actor.phase, actor.left, actor.action = IDLE, 0.0, None
            actor.step_wait = actor.dash_wait = actor.guard_wait = 0.0

    def lose_try(self, why: str) -> None:
        """Back to the entry, or to the half. Tokens and points stay."""
        self.tries -= 1
        self.stand_still()
        self.tell("try lost", why, self.tries)
        if self.tries == 0:
            self.end(False)
            return
        here = [(0, rival.style) for rival in self.rivals]
        self.waiting = here + self.waiting
        self.rivals = []
        self.state, self.timer = SHOW, SHOW_TIME

    def after_show(self) -> None:
        self.you = Actor(self.floor.middle if self.half
                         else self.floor.entry)
        self.charge, self.breather = FULL, 0.0
        if ran_out(self.clock):
            self.clock = self.sector.seconds
        self.state, self.timer = SET, SET_TIME
        self.tell("set")

    def finish_sector(self) -> None:
        bonus = CLEAR
        if self.rules.clock and not self.practice:
            bonus += int(self.clock / 10)
        self.gain(bonus)
        self.tally.sectors += 1
        self.stand_still()
        self.tell("sector done", self.number, bonus)
        last = self.number + 1 >= self.rules.sectors
        if last and not self.rules.endless and not self.practice:
            self.end(True)
            return
        self.number += 1
        self.enter()

    def end(self, won: bool) -> None:
        self.state, self.won = OVER, won
        self.tell("over", won)
