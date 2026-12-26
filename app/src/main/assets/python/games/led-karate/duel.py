"""The rules that every duel shares. No sound, picture or keys here.

Two rivals stand on squares, (column, row) from the bottom left. Fighter 0 is
the player and fighter 1 the computer. A game describes its sport in game.py.

Every action has four parts, and everyone can see and hear them: the windup,
the moment it can score, the recovery, and rest. Nothing is hidden, and no
result is a matter of luck. See ARCHITECTURE.md for the order of one step.
"""
import random
from dataclasses import dataclass

from engine import TICK, Engine, ran_out

UP, DOWN, LEFT, RIGHT = (0, 1), (0, -1), (-1, 0), (1, 0)
WAYS = (UP, DOWN, LEFT, RIGHT)
# ---- the states of a match -----------------------------------------------
READY = "ready"              # waiting for the player to start
SET = "set"                  # the ready signal, just before it goes on
LIVE = "live"
SHOW = "show"                # a short pause after a result
OVER = "over"
# ---- what a fighter is doing ---------------------------------------------
IDLE, WINDUP, STRIKE = "idle", "windup", "strike"
RECOVERY, GUARD = "recovery", "guard"

SET_TIME, SHOW_TIME = 0.9, 2.2
FULL = 100.0                 # energy
REST = 14.0                  # energy that comes back in a second of rest
LOW = 25.0                   # your heart can be heard
STAGGER = 0.3                # after a touch, before you can act again
OPENING = 0.25               # a blocked fighter recovers this much later
DRILL_GAP = 2.4              # between two signals in practice


@dataclass(frozen=True)
class Action:
    name: str
    windup: float                        # seconds, before the level's scale
    active: float                        # it can score during this time
    recovery: float
    near: int                            # the distances at which it scores
    far: int
    points: int
    cost: float                          # energy
    push: float = 0.0                    # balance that a touch takes
    real: bool = True                    # False: a feint, which never scores


@dataclass(frozen=True)
class Level:
    """A difficulty. It never changes what you can hear or see."""
    slow: float                          # every windup takes this much longer
    beat: float                          # between the computer's decisions
    react: float                         # before it can answer a windup
    wits: float                          # how often it answers well
    eager: float                         # how often it attacks in reach


@dataclass(frozen=True)
class Style:
    """How one opponent likes to fight. All of it can be heard."""
    title: str
    about: str
    attack: float = 1.0                  # these multiply the level's numbers
    guard: float = 1.0
    roam: float = 0.2                    # how often it walks around
    heavy: float = 0.35                  # how often it uses the slow action
    feint: float = 0.0


@dataclass(frozen=True)
class Sport:
    columns: int
    rows: int
    starts: tuple                        # where the two begin
    actions: tuple[Action, ...]          # quick, slow and maybe a feint
    step: float                          # seconds between steps
    dash_wait: float                     # between two quick steps
    guard_time: float                    # a guard lasts at most this long
    guard_rest: float                    # before the next guard
    guard_drain: float                   # energy in a second
    guard_rise: float = 0.0              # before a guard works
    held_guard: bool = True              # False: it always lasts guard_time
    zones: tuple[str, ...] = ()          # from low to high
    zone_time: float = 0.2               # to change to another zone
    resets: bool = False                 # after a point, back to the start
    exits: bool = False                  # one can step off the field
    double: bool = True                  # both score when both touch at once
    counter: int = 0                     # more points against a recovery
    must_win: bool = False               # no round may end in a tie


@dataclass(frozen=True)
class Rules:
    level: str = "standard"
    style: int = 0
    advanced: bool = False               # zones, feints and counters
    rounds: int = 3
    seconds: float = 60.0
    target: int = 0                      # points that end a round, or 0
    extra: bool = True                   # a tie goes on until one scores
    drill: str = ""                      # move, attack, signal, mixed, spar


@dataclass
class Fighter:
    place: tuple[int, int]
    energy: float = FULL
    phase: str = IDLE
    left: float = 0.0                    # of this phase
    action: Action | None = None
    done: bool = False                   # this action has had its result
    zone: int = 0                        # where it aims and guards
    zone_wait: float = 0.0
    step_wait: float = 0.0
    dash_wait: float = 0.0
    guard_wait: float = 0.0
    risen: float = 0.0                   # how long the guard has been up
    exits: int = 0


@dataclass
class Tally:
    tried: int = 0
    scored: int = 0
    blocked: int = 0                     # touches that this side stopped
    missed: int = 0
    points: int = 0                      # of the whole match


@dataclass
class Trial:
    """One signal of practice, and what you did about it."""
    count: int = 0
    good: int = 0
    guarded: float | None = None         # when the guard went up


class Duel(Engine):
    SPORT: Sport
    LEVELS: dict[str, Level]
    STYLES: tuple[Style, ...]

    def __init__(self, rules: Rules, seed: int = 0) -> None:
        super().__init__()
        self.rules, self.seed, self.sport = rules, seed, self.SPORT
        self.level = self.LEVELS[rules.level]
        self.style = self.STYLES[rules.style]
        self.dice = random.Random(f"{seed}/{rules.style}")
        self.fighters = [Fighter(place) for place in self.sport.starts]
        middle = len(self.sport.zones) // 2 if len(
            self.sport.zones) == 3 else 0
        for fighter in self.fighters:
            fighter.zone = middle
        self.score = [0, 0]                  # of this round
        self.rounds = [0, 0]                 # won
        self.tally = [Tally(), Tally()]
        self.round, self.clock = 1, rules.seconds
        self.extra = False                   # the next point wins
        self.state, self.timer = READY, 0.0
        self.ended = ""
        self.winner: int | None = None
        self.held: tuple | None = None       # the arrow you hold
        self.tapped: tuple | None = None     # a tap that came too soon
        self.guarding = False                # you hold the guard key
        self.rival = Rival(self)
        self.trial = Trial()
        if rules.drill in ("signal", "mixed"):
            self.fighters[1].place = self.in_reach()
        elif rules.drill == "attack":
            self.fighters[1].place = self.in_reach(2)

    # ---- what is known ---------------------------------------------------
    @property
    def practice(self) -> bool:
        return bool(self.rules.drill)

    @property
    def zones(self) -> tuple[str, ...]:
        """The zones, if this game uses them."""
        return self.sport.zones if self.rules.advanced else ()

    @property
    def gap(self) -> int:
        """The distance, where a diagonal step counts as one."""
        a, b = (fighter.place for fighter in self.fighters)
        return max(abs(a[0] - b[0]), abs(a[1] - b[1]))

    def in_reach(self, more: int = 0) -> tuple:
        x, y = self.fighters[0].place
        return x + self.sport.actions[0].far + more, y

    def reaches(self, action: Action, gap: int | None = None) -> bool:
        return action.near <= (self.gap if gap is None else gap) <= action.far

    @property
    def close(self) -> bool:
        """Can your quick action score from here?"""
        return self.reaches(self.sport.actions[0])

    def windup_time(self, action: Action) -> float:
        return action.windup * self.level.slow

    def on_field(self, place: tuple) -> bool:
        return (0 <= place[0] < self.sport.columns
                and 0 <= place[1] < self.sport.rows)

    def guard_works(self, who: int) -> bool:
        fighter = self.fighters[who]
        return (fighter.phase == GUARD
                and fighter.risen >= self.sport.guard_rise - 1e-6)

    # ---- what a fighter can do -------------------------------------------
    def begin(self) -> None:
        """The player is ready. A signal comes first."""
        if self.state == READY:
            self.state, self.timer = SET, SET_TIME
            self.tell("set")

    def hold(self, way: tuple | None) -> None:
        """You hold an arrow, or None."""
        self.held = way
        if way and self.state == LIVE:
            self.tapped = way
            self.move_player()

    def move_player(self) -> None:
        way = self.tapped or self.held
        you = self.fighters[0]
        if way and you.phase == IDLE and ran_out(you.step_wait):
            fresh, self.tapped = self.tapped is not None, None
            self.step(0, way, fresh)

    def step(self, who: int, way: tuple, fresh: bool = False) -> bool:
        """One square. Only a fresh press can leave the field."""
        fighter = self.fighters[who]
        if (self.state != LIVE or fighter.phase != IDLE
                or not ran_out(fighter.step_wait)):
            return False
        if self.sport.rows == 1 and way in (UP, DOWN):
            return False
        fighter.step_wait = self.sport.step
        place = fighter.place[0] + way[0], fighter.place[1] + way[1]
        if place == self.fighters[1 - who].place:
            self.tell("bump", who)
        elif self.on_field(place):
            fighter.place = place
            self.tell("step", who, place)
            return True
        elif self.sport.exits and fresh and not self.practice:
            self.leave_field(who)
        else:
            self.tell("edge", who)
        return False

    def dash(self, who: int) -> None:
        """A quick step away from the other, or the way you hold."""
        fighter = self.fighters[who]
        if (self.state != LIVE or fighter.phase not in (IDLE, GUARD)
                or not ran_out(fighter.dash_wait)):
            self.tell("locked", who)
            return
        other = self.fighters[1 - who].place
        ways = [self.held] if who == 0 and self.held else sorted(
            WAYS, key=lambda way: -self.distance_after(who, way, other))
        for way in ways:
            place = fighter.place[0] + way[0], fighter.place[1] + way[1]
            if self.on_field(place) and place != other:
                fighter.phase, fighter.place = IDLE, place
                fighter.dash_wait = self.sport.dash_wait
                fighter.step_wait = self.sport.step
                self.tell("dash", who, place)
                return
        self.tell("edge", who)

    def distance_after(self, who: int, way: tuple, other: tuple) -> float:
        x, y = self.fighters[who].place
        dx, dy = abs(x + way[0] - other[0]), abs(y + way[1] - other[1])
        room = min(x, self.sport.columns - 1 - x) / 10
        return max(dx, dy) + (dx + dy) / 10 + (room if way[1] else 0)

    def act(self, who: int, number: int) -> bool:
        """Start an action: its windup begins now."""
        fighter, action = self.fighters[who], self.sport.actions[number]
        if self.state != LIVE:
            return False
        if fighter.phase != IDLE:
            self.tell("locked", who)
            return False
        if fighter.energy < action.cost:
            self.tell("tired", who)
            return False
        fighter.energy -= action.cost
        fighter.phase, fighter.action = WINDUP, action
        fighter.left, fighter.done = self.windup_time(action), False
        if action.real:
            self.tally[who].tried += 1
        self.tell("windup", who, action.name, fighter.zone,
                  round(fighter.left, 3))
        return True

    def guard(self, who: int) -> None:
        fighter = self.fighters[who]
        if self.state != LIVE:
            return
        if fighter.phase != IDLE or not ran_out(fighter.guard_wait):
            self.tell("locked", who)
        elif fighter.energy < 5:
            self.tell("tired", who)
        else:
            fighter.phase, fighter.left = GUARD, self.sport.guard_time
            fighter.risen = 0.0
            self.tell("guard", who, fighter.zone)
            if who == 0:
                self.trial.guarded = self.ticks * TICK

    def drop(self, who: int) -> None:
        """Let the guard down. One that is not held ends by itself."""
        if self.fighters[who].phase == GUARD and self.sport.held_guard:
            self.end_guard(who)

    def end_guard(self, who: int) -> None:
        fighter = self.fighters[who]
        fighter.phase, fighter.guard_wait = IDLE, self.sport.guard_rest
        self.tell("guard down", who)

    def set_guard(self, up: bool) -> None:
        """You press or let go of the guard key."""
        self.guarding = up
        if up:
            self.guard(0)
        else:
            self.drop(0)

    def aim(self, who: int, change: int) -> None:
        """Another zone. It is where you aim, and where your guard is."""
        fighter = self.fighters[who]
        zone = fighter.zone + change
        if not self.zones:
            return
        if (not 0 <= zone < len(self.zones) or not ran_out(fighter.zone_wait)
                or fighter.phase in (WINDUP, STRIKE)):
            self.tell("same zone", who, fighter.zone)
            return
        fighter.zone, fighter.zone_wait = zone, self.sport.zone_time
        fighter.risen = 0.0                  # the guard has to move there
        self.tell("zone", who, zone)

    # ---- time ------------------------------------------------------------
    def tick(self) -> None:
        if self.state in (SET, SHOW):
            self.timer -= TICK
            if ran_out(self.timer):
                if self.state == SET:
                    self.state = LIVE
                    self.tell("go")
                else:
                    self.after_show()
        elif self.state == LIVE:
            self.live()

    def live(self) -> None:
        """One step. Both sides are treated alike at each point of it."""
        self.rival.tick()
        self.move_player()
        for who in (0, 1):
            self.count_down(who)
        touches = [who for who in (0, 1) if self.touches(who)]
        self.settle(touches)
        if self.state != LIVE:
            return
        for who in (0, 1):
            self.end_strike(who)
        if not self.practice and self.clock > 0:
            before = int(self.clock - 1e-6)
            self.clock = max(0.0, self.clock - TICK)
            now = int(self.clock - 1e-6)
            if now < before and before in (10, 5, 3, 2, 1):
                self.tell("time", before)
        if self.time_is_up():
            self.end_round()

    def time_is_up(self) -> bool:
        """An action that has begun may still end after the bell."""
        return (not self.practice and not self.extra and ran_out(self.clock)
                and all(f.phase not in (WINDUP, STRIKE)
                        for f in self.fighters))

    def count_down(self, who: int) -> None:
        fighter = self.fighters[who]
        fighter.step_wait = max(0.0, fighter.step_wait - TICK)
        fighter.dash_wait = max(0.0, fighter.dash_wait - TICK)
        fighter.guard_wait = max(0.0, fighter.guard_wait - TICK)
        fighter.zone_wait = max(0.0, fighter.zone_wait - TICK)
        before = fighter.energy
        if fighter.phase == IDLE:
            fighter.energy = min(FULL, before + REST * TICK)
            return
        if fighter.phase == GUARD:
            fighter.energy = max(0.0, before - self.sport.guard_drain * TICK)
            fighter.risen += TICK
        if fighter.phase == STRIKE:
            return                           # see end_strike()
        fighter.left -= TICK
        if fighter.phase == GUARD:
            if ran_out(fighter.left) or fighter.energy <= 0:
                self.end_guard(who)
        elif ran_out(fighter.left):
            if fighter.phase == RECOVERY:
                fighter.phase, fighter.action = IDLE, None
                self.tell("recovered", who)
            elif not fighter.action.real:    # a feint ends here
                self.recover(who, fighter.action.recovery)
                self.tell("feint over", who)
            else:
                fighter.phase = STRIKE
                fighter.left = fighter.action.active
                self.tell("strike", who, fighter.action.name)

    def recover(self, who: int, seconds: float) -> None:
        self.fighters[who].phase = RECOVERY
        self.fighters[who].left = seconds

    def touches(self, who: int) -> bool:
        fighter = self.fighters[who]
        return (fighter.phase == STRIKE and not fighter.done
                and self.reaches(fighter.action))

    def end_strike(self, who: int) -> None:
        fighter = self.fighters[who]
        if fighter.phase != STRIKE:
            return
        fighter.left -= TICK
        if ran_out(fighter.left):
            if not fighter.done:
                self.tally[who].missed += 1
                self.tell("miss", who)
                if who == 1:
                    self.judge("away")
            self.recover(who, fighter.action.recovery)

    def blocks(self, who: int) -> bool:
        """Does the other's guard stop this one?"""
        other = self.fighters[1 - who]
        return self.guard_works(1 - who) and (
            not self.zones or other.zone == self.fighters[who].zone)

    def settle(self, touches: list[int]) -> None:
        """Touches at the same moment are found first, then all counted."""
        clean = []
        for who in touches:
            self.fighters[who].done = True
            if self.blocks(who):
                self.tally[1 - who].blocked += 1
                self.recover(who, self.fighters[who].action.recovery
                             + OPENING)
                self.tell("blocked", who)
                if not self.sport.held_guard:
                    self.end_guard(1 - who)
                if who == 1:
                    self.judge("blocked")
            else:
                clean.append(who)
        if len(clean) == 2 and not self.sport.double:
            self.tell("clash")
            self.pause("clash")
            return
        opened = [self.fighters[1 - who].phase == RECOVERY for who in clean]
        gains = [0, 0]
        for who, open_ in zip(clean, opened):
            gains[who] = self.touch(who, open_)
        if clean:
            self.add(gains)

    def touch(self, who: int, counter: bool) -> int:
        """A clean touch, and its points.

        counter: the other was still recovering.
        """
        fighter, other = self.fighters[who], self.fighters[1 - who]
        points = fighter.action.points
        if counter and self.rules.advanced:
            points += self.sport.counter
        self.tally[who].scored += 1
        self.tell("touch", who, fighter.action.name, points)
        if other.phase in (IDLE, WINDUP, GUARD):
            if other.phase == GUARD:
                other.guard_wait = self.sport.guard_rest
            other.phase, other.left, other.action = RECOVERY, STAGGER, None
        if who == 1:
            self.judge("touched")
        return points

    def add(self, gains: list[int]) -> None:
        """Points for both sides, and then whatever follows from them."""
        if self.practice:
            if self.rules.drill == "spar":
                self.score = [a + b for a, b in zip(self.score, gains)]
                if self.sport.resets:
                    self.pause("touch")
            return
        for who in (0, 1):
            self.score[who] += gains[who]
            self.tally[who].points += gains[who]
        target = self.rules.target
        if self.score[0] != self.score[1] and (
                self.extra or target and max(self.score) >= target):
            self.end_round()
        elif self.sport.resets:
            self.pause("touch")

    def leave_field(self, who: int) -> None:
        """The first time is a warning. Then it costs a point."""
        fighter = self.fighters[who]
        fighter.exits += 1
        self.tell("exit", who, fighter.exits > 1)
        if fighter.exits > 1:
            self.add([who, 1 - who])
        if self.state == LIVE:
            self.pause("exit")

    # ---- pauses, rounds and the end --------------------------------------
    def stand_still(self) -> None:
        """Nobody may finish an old action after a pause."""
        for fighter in self.fighters:
            fighter.phase, fighter.left, fighter.action = IDLE, 0.0, None
            fighter.done, fighter.risen = False, 0.0
            fighter.step_wait = fighter.dash_wait = fighter.guard_wait = 0.0
        self.held = self.tapped = None
        self.guarding = False
        self.rival.rest()

    def pause(self, why: str) -> None:
        self.stand_still()
        self.state, self.timer, self.ended = SHOW, SHOW_TIME, why
        self.tell("pause", why)

    def after_show(self) -> None:
        """Back to the start, and the ready signal again."""
        for fighter, place in zip(self.fighters, self.sport.starts):
            fighter.place = place
        self.state, self.timer = SET, SET_TIME
        self.tell("set")

    def end_round(self) -> None:
        self.stand_still()
        a, b = self.score
        if a == b and not self.extra and self.rules.extra \
                and not self.rounds_decide():
            self.extra = True
            self.next_round(new=False)
            self.tell("extra")
            return
        won = None if a == b else 0 if a > b else 1
        if won is not None:
            self.rounds[won] += 1
        self.tell("round", self.round, won, a, b)
        need = self.rules.rounds // 2 + 1
        if self.round >= self.rules.rounds or max(self.rounds) >= need:
            a, b = self.rounds
            self.end_match(None if a == b else 0 if a > b else 1)
        else:
            self.round += 1
            self.next_round()

    def rounds_decide(self) -> bool:
        """Can a drawn round stand? Only if the match goes on, or has a
        winner anyway."""
        return not self.sport.must_win and (
            self.round < self.rules.rounds
            or self.rounds[0] != self.rounds[1])

    def next_round(self, new: bool = True) -> None:
        for fighter, place in zip(self.fighters, self.sport.starts):
            fighter.place, fighter.energy = place, FULL
        if new:
            self.score = [0, 0]
            self.clock = self.rules.seconds
        self.state = READY

    def end_match(self, winner: int | None, how: str = "") -> None:
        self.state, self.winner, self.ended = OVER, winner, how
        self.tell("over", winner, how)

    # ---- practice --------------------------------------------------------
    def judge(self, how: str) -> None:
        """Say honestly how early or late the answer was."""
        if self.rules.drill not in ("signal", "mixed"):
            return
        trial, now = self.trial, self.ticks * TICK
        trial.count += 1
        trial.good += how != "touched"
        early = None if trial.guarded is None else now - trial.guarded
        self.tell("judged", how, early)


class Rival:
    """The computer. It knows only what the player can also hear.

    It answers a windup only after `react` seconds, and never sees a key
    before its result is public.
    """

    def __init__(self, game: Duel) -> None:
        self.game, self.dice = game, game.dice
        self.wait, self.seen, self.answered = 0.8, 0.0, False
        self.rest()

    def rest(self) -> None:
        self.wait, self.seen, self.answered = 0.6, 0.0, False

    def tick(self) -> None:
        g = self.game
        drill = g.rules.drill
        self.wait -= TICK
        if drill in ("move", "attack"):
            return
        if drill in ("signal", "mixed"):
            self.drill(drill)
            return
        me, you = g.fighters[1], g.fighters[0]
        if you.phase in (WINDUP, STRIKE):
            self.seen += TICK
            if self.seen >= g.level.react and not self.answered:
                self.answered = True
                self.answer(me, you)
        else:
            self.seen, self.answered = 0.0, False
            if me.phase == GUARD and self.wait <= 0:
                g.drop(1)
        if self.wait > 0 or me.phase != IDLE:
            return
        self.wait = g.level.beat * self.dice.uniform(0.75, 1.3)
        self.decide(me, you)

    def drill(self, drill: str) -> None:
        """The same signal again and again, or a mix."""
        g = self.game
        if self.wait > 0 or g.fighters[1].phase != IDLE:
            return
        self.wait = DRILL_GAP + g.windup_time(g.sport.actions[1])
        if g.fighters[0].phase != GUARD:     # one that is up still counts
            g.trial.guarded = None
        g.fighters[1].energy = FULL
        if g.zones and drill == "mixed":
            g.fighters[1].zone = self.dice.randrange(len(g.zones))
        g.act(1, self.dice.randrange(2) if drill == "mixed" else 0)

    def answer(self, me: Fighter, you: Fighter) -> None:
        g = self.game
        if me.phase != IDLE or not g.reaches(you.action) \
                or self.dice.random() > g.level.wits * g.style.guard:
            return
        if self.dice.random() < g.style.roam and ran_out(me.dash_wait):
            g.dash(1)
            return
        if g.zones:
            if me.zone != you.zone:
                g.aim(1, 1 if you.zone > me.zone else -1)
        g.guard(1)
        self.wait = max(self.wait, 0.25)

    def decide(self, me: Fighter, you: Fighter) -> None:
        g, dice = self.game, self.dice
        quick, slow, *feints = g.sport.actions
        if me.energy < LOW:
            self.walk(away=True)
            return
        if you.phase == GUARD and dice.random() < 0.7:
            return                           # it waits for the guard to end
        if g.zones and dice.random() < 0.3:
            change = dice.choice((-1, 1))
            if 0 <= me.zone + change < len(g.zones):
                g.aim(1, change)
                return
        can = [n for n, action in enumerate((quick, slow))
               if g.reaches(action)]
        if you.phase == RECOVERY and can and dice.random() < g.level.wits:
            g.act(1, can[0])
        elif can and dice.random() < g.level.eager * g.style.attack:
            if feints and g.rules.advanced and dice.random() < g.style.feint:
                g.act(1, 2)
            else:
                g.act(1, can[-1] if dice.random() < g.style.heavy
                      else can[0])
        elif dice.random() < g.style.roam:
            self.walk(away=bool(can) and dice.random() < 0.6, around=True)
        elif not can or g.gap > quick.far and dice.random() < 0.5:
            self.walk(away=g.gap < min(quick.near, slow.near))

    def walk(self, away: bool, around: bool = False) -> None:
        """A step closer or farther, or to one side."""
        g = self.game
        x, y = g.fighters[1].place
        other = g.fighters[0].place
        best, choice = 99.0, None
        for way in WAYS:
            place = x + way[0], y + way[1]
            if not g.on_field(place) or place == other:
                continue
            dx, dy = abs(place[0] - other[0]), abs(place[1] - other[1])
            cost = (max(dx, dy) + (dx + dy) / 4) * (-1 if away else 1)
            if away:                         # not into a corner
                cost -= min(x, g.sport.columns - 1 - x) / 8
            cost += self.dice.random() * (2.0 if around else 0.3)
            if cost < best:
                best, choice = cost, way
        if choice:
            g.step(1, choice)
