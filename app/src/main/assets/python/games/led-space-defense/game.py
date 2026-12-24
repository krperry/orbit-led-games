"""Rules of LED Space Defense. No sound, picture or keys here.

The station has five sectors, 0 to 4 from left to right. Things come down
through ten bands, from 9 far away to 0 just above the station. All times
inside are whole ticks of a hundredth of a second.
"""
import random
from dataclasses import dataclass, field

from engine import Engine

READY = "ready"              # before a wave; no clock, time to rest
PLAY = "play"
OVER = "over"

SECTORS, BANDS = 5, 10
REACH = 4                                # a pulse gets this many bands far
METEOR, DRONE, POD = "meteor", "drone", "pod"
WORTH = {METEOR: 10, DRONE: 20}
SAFE_POD, LOST_POD = 30, 30              # points won, and points lost
SLOWER = {METEOR: 1.0, DRONE: 1.25, POD: 1.1}
UNEVEN = (0.85, 1.0, 1.15)               # no two need to be equally fast

PULSE = 25                               # ticks that a pulse lasts
COOL = 50                                # from one pulse to the next
SHIELD = 300                             # ticks that a shield lasts
SHIELD_COOL = 200                        # after it, before the next one
PAUSE = 100                              # before the first thing of a wave
COMBO_EVERY = 5
WHOLE, WAVE_DONE = 20, 50                # points at the end


@dataclass(frozen=True)
class Level:
    band: int                            # ticks for a band in wave 1
    fastest: int
    live: int                            # things at the same time, at most
    gap: int                             # ticks between two arrivals
    integrity: int
    energy: int                          # pulses that are stored
    charge: int                          # ticks to get one back
    shields: int
    drift: float                         # chance of a drone, in each band


LEVELS = {
    "easy": Level(70, 48, 2, 160, 8, 10, 100, 3, 0.15),
    "standard": Level(54, 34, 3, 115, 6, 8, 130, 2, 0.25),
    "hard": Level(42, 26, 4, 85, 4, 6, 150, 2, 0.4)}


@dataclass(frozen=True)
class Rules:
    level: str = "standard"
    waves: int = 8                       # 0: until the station is lost
    practice: tuple[str, ...] = ()       # the things that come, in turn
    live: int = 0                        # practice: at the same time
    energy: int = 0                      # practice: pulses that are stored


@dataclass(eq=False)
class Thing:
    kind: str
    sector: int
    band_ticks: int
    slot: int                            # which sound channel it uses
    age: int = 0
    near: bool = field(default=False)    # its warning was given

    @property
    def height(self) -> float:
        """Bands above the station, with parts."""
        return BANDS - self.age / self.band_ticks

    @property
    def band(self) -> int:
        return max(0, min(BANDS - 1, int(self.height - 1e-9)))

    @property
    def left(self) -> int:
        """Ticks until it gets to the station."""
        return BANDS * self.band_ticks - self.age

    @property
    def hazard(self) -> bool:
        return self.kind != POD


def beats(band: int) -> int:
    """How often a thing is heard in one band. Nearer is quicker."""
    return 3 if band < REACH else 2 if band < 7 else 1


class Game(Engine):
    def __init__(self, rules: Rules = Rules(), seed: int = 0) -> None:
        super().__init__()
        self.rules, self.level = rules, LEVELS[rules.level]
        self.dice = random.Random(seed)
        self.state = READY
        self.sector = SECTORS // 2
        self.things: list[Thing] = []
        self.integrity = self.level.integrity
        self.most_energy = rules.energy or self.level.energy
        self.energy = self.most_energy
        self.shields = self.level.shields
        self.wave, self.score = 1, 0
        self.combo = self.best_combo = 0
        self.stopped = self.hits = self.pods_safe = self.pods_lost = 0
        self.won = False
        self.pulse: tuple[int, int] | None = None    # sector, ticks left
        self.cool = self.shield = self.shield_cool = self.charging = 0
        self.next = 0
        self.coming = self.plan()
        self.was_lined_up = False

    # ---- waves -----------------------------------------------------------
    def plan(self) -> list[str]:
        """What comes in this wave, in order."""
        if self.rules.practice:
            return list(self.rules.practice)
        wave = self.wave
        pods = 1 + wave // 3
        drones = min(8, 2 * (wave - 1))
        meteors = 5 + wave // 2
        coming = [METEOR] * meteors + [DRONE] * drones + [POD] * pods
        self.dice.shuffle(coming)
        return coming

    @property
    def live(self) -> int:
        """How many things may come down at the same time."""
        if self.rules.live:
            return self.rules.live
        return min(self.level.live, 1 + self.wave // 2)

    @property
    def band_ticks(self) -> int:
        return max(self.level.fastest,
                   round(self.level.band * 0.94 ** (self.wave - 1)))

    def go_on(self) -> None:
        if self.state == READY:
            self.state, self.next = PLAY, self.ticks + PAUSE
            self.tell("wave", self.wave)

    def end_wave(self) -> None:
        """All have come. The station rests and repairs."""
        if self.rules.practice:
            self.end()
            return
        self.score += WAVE_DONE
        last = self.wave == self.rules.waves
        self.energy, self.pulse = self.most_energy, None
        self.shield = self.shield_cool = self.cool = 0
        if last:
            self.won = True
            self.score += WHOLE * self.integrity
            self.end()
            return
        repaired = self.integrity < self.level.integrity
        self.integrity += repaired
        self.shields = min(self.level.shields, self.shields + 1)
        self.state = READY
        self.tell("wave over", self.wave, repaired)
        self.wave += 1
        self.coming = self.plan()

    def end(self) -> None:
        self.state, self.things, self.pulse = OVER, [], None
        self.tell("game over", self.won)

    # ---- what the player does --------------------------------------------
    def move(self, way: int) -> None:
        if self.state != PLAY:
            return
        if not 0 <= self.sector + way < SECTORS:
            self.tell("edge", self.sector)
            return
        self.sector += way
        self.tell("moved", self.sector)
        self.look_up()

    def fire(self) -> None:
        """A short pulse, straight up from where the interceptor is."""
        if self.state != PLAY:
            return
        if self.cool:
            self.tell("not ready")
        elif not self.energy:
            self.tell("no energy")
        else:
            self.energy -= 1
            self.cool, self.pulse = COOL, (self.sector, PULSE)
            self.tell("pulse", self.sector)
            self.catch()

    def raise_shield(self) -> None:
        """Over all five sectors, for three seconds."""
        if self.state != PLAY:
            return
        if self.shield or self.shield_cool:
            self.tell("not ready")
        elif not self.shields:
            self.tell("no shield")
        else:
            self.shields -= 1
            self.shield = SHIELD
            self.tell("shield on")

    # ---- looking ---------------------------------------------------------
    def lowest(self, sector: int) -> Thing | None:
        """What a pulse in this sector would meet first."""
        near = [t for t in self.things
                if t.sector == sector and t.height <= REACH]
        return min(near, key=lambda t: t.height, default=None)

    @property
    def lined_up(self) -> bool:
        """Is a hazard the first thing above, and near enough?"""
        thing = self.lowest(self.sector)
        return thing is not None and thing.hazard

    def look_up(self) -> None:
        now = self.lined_up
        if now and not self.was_lined_up:
            self.tell("lined up", self.sector)
        self.was_lined_up = now

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        """The pulse acts, then things move, then all that counts down."""
        if self.state != PLAY:
            return
        self.catch()
        for thing in sorted(self.things, key=lambda t: (t.left, t.sector)):
            self.fall(thing)
            if self.state != PLAY:
                return
        self.count_down()
        self.look_up()
        if self.coming:
            if self.ticks >= self.next:
                self.bring()
        elif not self.things:
            self.end_wave()

    def catch(self) -> None:
        """A pulse stops one thing: the lowest in its sector."""
        if not self.pulse:
            return
        thing = self.lowest(self.pulse[0])
        if thing is None:
            return
        self.pulse = None
        self.things.remove(thing)
        if thing.kind == POD:
            self.pods_lost += 1
            self.combo = 0
            self.score = max(0, self.score - LOST_POD)
            self.tell("pod lost", thing.sector)
            return
        self.stopped += 1
        self.combo += 1
        self.best_combo = max(self.best_combo, self.combo)
        self.score += WORTH[thing.kind]
        self.tell("stopped", thing.sector, thing.kind, thing.slot)
        if self.combo % COMBO_EVERY == 0:
            bonus = 10 * min(5, self.combo // COMBO_EVERY)
            self.score += bonus
            self.tell("combo", self.combo, bonus)

    def fall(self, thing: Thing) -> None:
        thing.age += 1
        if thing.left <= 0:
            self.things.remove(thing)
            self.arrive(thing)
            return
        bands, part = divmod(thing.age, thing.band_ticks)
        band = BANDS - 1 - bands
        if not part:
            self.drift(thing, band)
        if band == 0 and thing.hazard and not thing.near:
            thing.near = True
            self.tell("warning", thing.sector)
        spots = beats(band)
        if part in {round(i * thing.band_ticks / spots)
                    for i in range(spots)}:
            self.tell("ping", thing.slot, thing.kind, thing.sector, band)

    def drift(self, thing: Thing, band: int) -> None:
        """A drone may change its sector, but not once it is in reach."""
        if (thing.kind != DRONE or band < REACH
                or self.dice.random() >= self.level.drift):
            return
        before = thing.sector
        ways = [s for s in (before - 1, before + 1) if 0 <= s < SECTORS]
        thing.sector = self.dice.choice(ways)
        self.tell("drifted", thing.slot, before, thing.sector)

    def arrive(self, thing: Thing) -> None:
        if thing.kind == POD:            # the shield lets pods in
            self.pods_safe += 1
            self.score += SAFE_POD
            self.tell("pod safe", thing.sector)
            return
        if self.shield:
            self.tell("absorbed", thing.sector)
            return
        self.combo = 0
        self.hits += 1
        if not self.rules.practice:
            self.integrity -= 1
        self.tell("impact", thing.sector, self.integrity)
        if self.integrity <= 0:
            self.end()

    def count_down(self) -> None:
        if self.cool:
            self.cool -= 1
        if self.pulse:
            sector, left = self.pulse
            self.pulse = (sector, left - 1) if left > 1 else None
            if not self.pulse:
                self.combo = 0
                self.tell("nothing hit", sector)
        if self.shield:
            self.shield -= 1
            if not self.shield:
                self.shield_cool = SHIELD_COOL
                self.tell("shield off")
        elif self.shield_cool:
            self.shield_cool -= 1
        if self.energy < self.most_energy:
            self.charging += 1
            if self.charging >= self.level.charge:
                self.charging = 0
                self.energy += 1
                if self.energy == 1:
                    self.tell("energy back")

    def bring(self) -> None:
        """Let the next thing come, if it will not crowd another one."""
        if len(self.things) >= self.live:
            return
        kind = self.coming[0]
        ticks = round(self.band_ticks * SLOWER[kind]
                      * self.dice.choice(UNEVEN))
        arrival = BANDS * ticks
        if any(abs(t.left - arrival) < self.level.gap for t in self.things):
            self.next = self.ticks + 10
            return
        self.coming.pop(0)
        used = {t.slot for t in self.things}
        slot = min(set(range(4)) - used)
        thing = Thing(kind, self.dice.randrange(SECTORS), ticks, slot)
        self.things.append(thing)
        self.next = self.ticks + self.dice.randrange(60, 160)
        self.tell("ping", slot, kind, thing.sector, BANDS - 1)
