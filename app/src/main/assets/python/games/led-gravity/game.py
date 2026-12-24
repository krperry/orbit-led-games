"""Rules of LED Gravity. No sound, picture or keys here.

There are four tracks, 0 to 3 from left to right, and eight rows. Row 7 is
the top and row 0 the bottom. Each thing falls one row at a time, in a steady
beat. All times inside are whole ticks of a hundredth of a second.
"""
import random
from dataclasses import dataclass

from engine import TICK, Engine

READY = "ready"              # before a game; no clock
PLAY = "play"
OVER = "over"

SORT, RELAY, DOCK = "Cell sorter", "Bounce relay", "Docking rings"
MODES = (SORT, RELAY, DOCK)

TRACKS = 4
TOP = 7                                  # rows are 0 to 7
BOUNCE_TOP = 5                           # an orb bounces up to this row
ROUND, SQUARE, ORB, POD = "round", "square", "orb", "pod"
BINS = {ROUND: -1, SQUARE: 1}            # round goes left, square right

FASTER_EVERY = 8                         # successes until it gets faster
FASTER = 0.93                            # the time for a row, each time
LOCKED = 35                              # ticks after a key that was early
JUST_GONE = 40                           # a key so soon after is "late"
RISE = 60                                # the shortest bounce
PAUSE = 80                               # before the next pod, or a new orb
COMBO_EVERY = 5
GOOD, PERFECT, DOCKED, WELL_DOCKED, BUMP = 10, 15, 20, 30, 5


@dataclass(frozen=True)
class Level:
    row: int                             # ticks for a row at the start
    fastest: int                         # and never less than this
    live: int                            # things at the same time
    gap: float                           # rows between two at the bottom
    wander: int                          # how far an orb may go aside
    turns: float                         # chance that a ring turns around


LEVELS = {
    "easy": Level(55, 38, 1, 4.0, 0, 0.0),
    "standard": Level(45, 27, 2, 2.6, 1, 0.0),
    "hard": Level(36, 20, 3, 2.0, 3, 0.25)}


@dataclass(frozen=True)
class Rules:
    mode: str = SORT
    level: str = "standard"
    misses: int = 5                      # 0: no limit
    tracks: tuple[int, ...] = (0, 1, 2, 3)
    count: int = 0                       # practice: things to handle
    ring_rests: bool = False             # practice


@dataclass(eq=False)
class Thing:
    kind: str
    track: int
    row_ticks: int
    top: int = TOP
    age: int = 0                         # below 0: it still goes up
    rise: int = 0                        # how long it goes up
    came_from: int = 0                   # the track that it bounced from

    @property
    def height(self) -> float:
        """The row, with parts. Below 0 it leaves the bottom row."""
        if self.age < 0:
            return self.top * (1 + self.age / self.rise)
        return self.top - self.age / self.row_ticks

    def off(self, late: int = 0) -> int:
        """Ticks after the beat at row 0, below 0 if it is still to come."""
        return self.age - late - self.top * self.row_ticks


class Game(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0,
                 late: float = 0.0) -> None:
        super().__init__()
        self.rules, self.level = rules, LEVELS[rules.level]
        self.dice = random.Random(seed)
        self.late = round(late / TICK)   # slow headphones, in ticks
        self.state = READY
        self.things: list[Thing] = []
        self.selected = rules.tracks[0]  # the gate that Left and Right move
        self.score = self.misses = self.hits = self.perfects = 0
        self.combo = self.best_combo = self.made = self.done = 0
        self.locked = [0] * TRACKS       # until this tick
        self.gone = [-1000] * TRACKS     # when something fell through
        self.next = 0                    # the next thing, not before then
        self.ring = self.ring_before = rules.tracks[-1]
        self.ring_way, self.ring_age, self.bumps = -1, 0, 0
        self.was_aligned = False

    # ---- speed -----------------------------------------------------------
    @property
    def row_ticks(self) -> int:
        """How long things take for one row now."""
        if self.rules.count:             # practice keeps its speed
            return self.level.row
        steps = self.hits // FASTER_EVERY
        return max(self.level.fastest,
                   round(self.level.row * FASTER ** steps))

    @property
    def speed(self) -> int:
        """1 at the start, then one more each time it gets faster."""
        return 1 if self.rules.count else self.hits // FASTER_EVERY + 1

    @property
    def pod_ticks(self) -> int:
        return round(self.row_ticks * 1.4)

    @property
    def ring_ticks(self) -> int:
        """How long the ring stays on a track."""
        return round(self.row_ticks * 2.2)

    # ---- the beginning ---------------------------------------------------
    def go_on(self) -> None:
        if self.state == READY:
            self.state, self.next = PLAY, self.ticks + PAUSE
            self.tell("started")

    # ---- what the player does --------------------------------------------
    def select(self, track: int) -> None:
        """A track key: a gate, a bounce, or a place for the pod."""
        if self.state != PLAY:
            return
        if self.rules.mode == RELAY:
            self.bounce(track)
        elif self.rules.mode == DOCK:
            self.steer(track)
        else:
            self.selected = track
            self.tell("selected", track)

    def side(self, way: int) -> None:
        """Left (-1) or Right (1)."""
        if self.state != PLAY:
            return
        if self.rules.mode == SORT:
            self.send(way)
        elif self.rules.mode == DOCK and self.things:
            self.steer(self.things[0].track + way)

    def aimed(self, track: int) -> Thing | None:
        """The lowest thing on a track that comes down."""
        here = [t for t in self.things if t.track == track and t.age >= 0]
        return max(here, key=lambda t: t.off(), default=None)

    def too_soon(self, track: int, thing: Thing | None) -> bool:
        """Handle a key that has nothing to catch, and say so."""
        if self.ticks < self.locked[track]:
            self.tell("locked", track)
            return True
        if thing is not None and thing.off(self.late) >= -thing.row_ticks:
            return False
        if self.ticks - self.gone[track] <= JUST_GONE:
            self.tell("late", track)
        elif thing is None:
            self.tell("empty", track)
        else:
            self.locked[track] = self.ticks + LOCKED
            self.tell("early", track)
        self.combo = 0
        return True

    def send(self, way: int) -> None:
        """Push the cell at the chosen gate into a bin."""
        track = self.selected
        thing = self.aimed(track)
        if self.too_soon(track, thing):
            return
        self.things.remove(thing)
        if BINS[thing.kind] != way:
            self.miss("wrong bin", track)
        else:
            self.hit(thing, GOOD, PERFECT, way)

    def bounce(self, track: int) -> None:
        thing = self.aimed(track)
        if self.too_soon(track, thing):
            return
        self.hit(thing, GOOD, PERFECT)
        self.things.remove(thing)
        if self.state != PLAY or self.finished():
            return
        wander = self.level.wander
        ways = [t for t in self.rules.tracks if abs(t - track) <= wander]
        if len(self.rules.tracks) == 2:
            ways = list(self.rules.tracks)
        self.launch(self.dice.choice(ways), track)

    def launch(self, track: int, came_from: int) -> None:
        """An orb goes up, long enough that no two come down together."""
        row, rise = self.row_ticks, RISE
        while not self.clear(rise + BOUNCE_TOP * row, row):
            rise += 5
        self.things.append(Thing(ORB, track, row, BOUNCE_TOP, -rise, rise,
                                 came_from))
        self.tell("bounced", came_from, track, rise)

    def clear(self, ticks: int, row: int) -> bool:
        """Is nothing else at the bottom close to that time from now?"""
        gap = self.level.gap * row
        return all(abs(-t.off() - ticks) >= gap for t in self.things)

    def steer(self, track: int) -> None:
        if not self.things:
            return
        pod = self.things[0]
        if track not in self.rules.tracks or track == pod.track:
            self.tell("edge", pod.track)
            return
        pod.track = track
        self.tell("steered", track)
        self.look_aligned()

    def release(self) -> None:
        """Space: clamp the pod into the ring."""
        if self.state != PLAY or self.rules.mode != DOCK or not self.things:
            return
        pod = self.things[0]
        if self.too_soon(pod.track, pod):
            return
        ring = self.ring_before if self.ring_age < self.late else self.ring
        if pod.track != ring:
            self.bumps += 1
            self.combo = 0
            self.locked = [self.ticks + LOCKED] * TRACKS
            self.tell("bump", pod.track)
            return
        less = BUMP * min(3, self.bumps)
        self.things.remove(pod)
        self.hit(pod, DOCKED - less, WELL_DOCKED - less)
        self.after_pod()

    def after_pod(self) -> None:
        self.next, self.bumps = self.ticks + PAUSE, 0
        self.was_aligned = False

    # ---- points ----------------------------------------------------------
    def hit(self, thing: Thing, good: int, perfect: int,
            way: int = 0) -> None:
        off = thing.off(self.late)
        exact = abs(off) <= min(15, round(thing.row_ticks * 0.35))
        before = self.speed
        self.hits += 1
        self.done += 1
        self.combo += 1
        self.best_combo = max(self.best_combo, self.combo)
        self.perfects += exact
        self.score += perfect if exact else good
        self.tell("hit", thing.track, 0 if exact else
                  (-1 if off < 0 else 1), way)
        if self.combo % COMBO_EVERY == 0:
            bonus = 10 * min(5, self.combo // COMBO_EVERY)
            self.score += bonus
            self.tell("combo", self.combo, bonus)
        if self.speed > before:
            self.tell("faster", self.speed)

    def miss(self, why: str, track: int) -> None:
        self.misses += 1
        self.done += 1
        self.combo = 0
        self.tell("miss", why, track, self.misses)
        if self.rules.misses and self.misses >= self.rules.misses:
            self.end()

    def end(self) -> None:
        self.state, self.things = OVER, []
        self.tell("game over")

    def finished(self) -> bool:
        return bool(self.rules.count) and self.done >= self.rules.count

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        """First things move, then the ring, and then new things come."""
        if self.state != PLAY:
            return
        for thing in sorted(self.things, key=lambda t: (-t.off(), t.track)):
            self.move(thing)
            if self.state != PLAY:
                return
        if self.rules.mode == DOCK:
            self.move_ring()
        if self.finished():
            if not self.things or self.rules.mode == RELAY:
                self.end()
            return
        if self.ticks >= self.next:
            self.bring()

    def move(self, thing: Thing) -> None:
        thing.age += 1
        if thing.age < 0:
            return
        rows, part = divmod(thing.age, thing.row_ticks)
        if not part and rows <= thing.top:
            self.tell("row", thing.track, thing.kind, thing.top - rows,
                      thing.row_ticks)
        if thing.off(self.late) >= thing.row_ticks:
            self.things.remove(thing)
            self.gone[thing.track] = self.ticks
            self.next = max(self.next, self.ticks + PAUSE)
            self.miss("fell", thing.track)
            if thing.kind == POD and self.state == PLAY:
                self.after_pod()

    def bring(self) -> None:
        """Let something new fall, if there is room for it."""
        row, mode = self.row_ticks, self.rules.mode
        if self.rules.count and self.made >= self.rules.count:
            return
        if mode == DOCK:
            if not self.things:
                self.drop(POD, self.pod_ticks)
                self.look_aligned()
            return
        most = self.level.live
        if mode == RELAY:                # one more orb after each 8 bounces
            most = min(most, 1 + self.hits // FASTER_EVERY)
            if self.rules.count:
                most = 1
        if len(self.things) >= most or not self.clear(TOP * row, row):
            return
        self.drop(ORB if mode == RELAY else
                  self.dice.choice((ROUND, SQUARE)), row)

    def drop(self, kind: str, row: int) -> None:
        thing = Thing(kind, self.dice.choice(self.rules.tracks), row)
        self.things.append(thing)
        if kind != ORB:
            self.made += 1
        self.tell("row", thing.track, kind, TOP, row)

    def move_ring(self) -> None:
        self.ring_age += 1
        if self.rules.ring_rests or self.ring_age < self.ring_ticks:
            return
        tracks = self.rules.tracks
        if self.dice.random() < self.level.turns:
            self.ring_way *= -1
        place = tracks.index(self.ring) + self.ring_way
        if not 0 <= place < len(tracks):
            self.ring_way *= -1
            place = tracks.index(self.ring) + self.ring_way
        self.ring_before, self.ring = self.ring, tracks[place]
        self.ring_age = 0
        self.tell("ring", self.ring_before, self.ring)
        self.look_aligned()

    def look_aligned(self) -> None:
        """Tell when the pod comes to be above the ring."""
        now = bool(self.things) and self.things[0].track == self.ring
        if now and not self.was_aligned:
            self.tell("aligned", self.ring)
        self.was_aligned = now
