"""Rules for the 1978-style handheld baseball game. No sound or graphics here.

The game is a small state machine that runs on seconds passed to update().
It never looks at a clock, a key or a sound device, so it plays the same at
any frame rate and in tests. After each call the program reads three things:

  events     what just happened, for the sounds and the speech
  lights()   which red lights are lit, by name
  display()  what the four digits show

Every time and probability is listed below. "Measured" means it was timed by
running the 1978 program; see RESEARCH.md. Nothing here is copied from it.
"""
import random
from dataclasses import dataclass, field

TEAMS = ("Visitor", "Home")

# ---- the lights ----------------------------------------------------------
# The way around the bases. Runners are numbers along this path: 0 is home
# plate, 3 is first base, 6 second, 9 third, and 12 is home again.
PATH = ("home", "A1", "B1", "first", "A2", "B2", "second", "A3", "B3",
        "third", "A4", "B4")
FIRST, SECOND, THIRD, SCORED = 3, 6, 9, 12
BASES = {FIRST: "first", SECOND: "second", THIRD: "third", SCORED: "home"}
FIELDERS = ("deep third", "left", "center", "right", "deep first")
STRAIGHT = ("mound", "p2", "p3", "p4", "p5", "front", "home", "back",
            "catcher")
CURVE = ("mound", "c2", "c3", "c4", "p5", "front", "home", "back", "catcher")
KNUCKLER = ("mound", "c2", "p3", "c4", "p5", "front", "home", "back",
            "catcher")
ZONE = ("front", "home", "back")         # where a swing can meet the ball
SLOWS_AT, ZONE_START, CATCHER = 4, 5, 8  # places along the pitch
LIGHTS = frozenset(PATH + FIELDERS + STRAIGHT + CURVE)


@dataclass(frozen=True)
class Pitch:
    path: tuple
    slow: bool                  # does it slow down as it nears the plate?
    bases: tuple                # bases for a hit at the front, home, back
    speed: float = 1.0


PITCHES = {                     # the patent's table, and measured to match
    "fast ball": Pitch(STRAIGHT, False, (2, 3, 1)),
    "slow ball": Pitch(STRAIGHT, True, (1, 2, 1)),
    "curve ball": Pitch(CURVE, True, (1, 2, 1)),
    # Our own, for enhanced games only.
    "heater": Pitch(STRAIGHT, False, (2, 3, 1), 1.4),
    "knuckleball": Pitch(KNUCKLER, True, (1, 2, 1))}
ORIGINAL_PITCHES = {"fast ball": 50, "slow ball": 25, "curve ball": 25}
EXTRA_PITCHES = {"fast ball": 35, "slow ball": 20, "curve ball": 20,
                 "heater": 13, "knuckleball": 12}

# ---- times, in seconds ---------------------------------------------------
WINDUPS = (1.5, 2.0, 2.5)                # manual, and measured
LIGHT_TIME = {1: 0.0385, 2: 0.0247}      # each light of a pitch
SLOW_TIME = {1: 0.0835, 2: 0.0535}       # from p5 on, for slow pitches
CATCHER_TIME = {1: 0.28, 2: 0.18}        # in the glove before the call
SLOW_CATCHER_TIME = {1: 0.59, 2: 0.39}
CALL_TIME = 1.3                          # the ball stays lit after a call
SAFE_TIME = 0.3                          # our pause after a safe play
RUNNER_TIMES = (0.284, 0.342, 0.342, 0.514)   # fast, medium twice, slow
# How long the fielder's light stays on: a base time and 0 to 7 steps more.
HANG_TIME = {1: 1.18, 2: 2.54, 3: 3.90}
HANG_STEP, HANG_STEPS = 0.169, 8
BEEP_TIME, LAST_BEEP_TIME = 0.33, 0.065  # the lights are dark during these
PLOP_TIME = 0.78
FLASH_TIME, FLASH_ON, FLASH_EVERY = 1.2, 0.104, 0.2
RUN_TIME = 0.83                          # one "ta ta!" and the rest after it
HOMER_TUNE_TIME, CHASE_TIME, CHASE_STEP = 0.39, 0.61, 0.072
CHASE = (("A1", "B1", "deep first"), ("A2", "B2", "deep third"),
         ("A3", "B3", "left"), ("A4", "B4", "center"), ("back", "catcher"),
         ("home", "p5", "front"), ("c2", "c3", "c4"), ("p2", "p3", "p4"))

# ---- chances -------------------------------------------------------------
CALLED_STRIKE = 0.6                      # patent, and measured
MISS = {1: 0.16, 2: 0.24}                # measured. The patent says 0.2.
HOMER = 0.2                              # of fast balls met over the plate
FLY_OUT = 1 / 3                          # measured. The patent says 0.5.

# ---- states --------------------------------------------------------------
READY = "ready"            # press PITCH
WINDUP = "windup"          # the wait before a pitch
PITCH = "pitch"            # the ball is on its way
SHOW = "show"              # the game shows a result; keys do nothing
LIVE = "live"              # a hit: run until the fielder's light goes out
WALK = "walk"              # hold RUN to walk to first base
TROT = "trot"              # hold RUN to circle the bases after a home run
HALF = "half"              # three outs: press SCORE to go on
OVER = "over"
RUNNING = (LIVE, WALK, TROT)


@dataclass(frozen=True)
class Rules:
    """The defaults are the original game. Enhanced games change them."""
    pro: int = 1
    innings: int = 5
    extra_innings: bool = False          # play on when tied
    pitches: str = "original"            # or "extra"
    speed: float = 1.0                   # of the pitches
    wide_swing: bool = False             # forgives a slightly early or late
    #                                      swing
    # For practice only.
    endless: bool = False
    only_pitch: str = ""                 # always throw this one
    only_hit: int = 0                    # every PITCH is a hit this long


@dataclass
class Stats:
    at_bats: int = 0
    singles: int = 0
    doubles: int = 0
    triples: int = 0
    homers: int = 0
    walks: int = 0
    strikeouts: int = 0

    @property
    def hits(self):
        return self.singles + self.doubles + self.triples + self.homers


@dataclass
class Swing:
    """How a swing met the pitch, for practice."""
    spot: str
    early: float = 0.0                   # seconds before the strike zone
    late: float = 0.0                    # seconds after it


@dataclass
class Game:
    rules: Rules = field(default_factory=Rules)
    rng: random.Random = field(default_factory=random.Random)

    def __post_init__(self):
        self.pro = self.rules.pro
        self.scores = [0, 0]
        self.stats = [Stats(), Stats()]
        self.inning, self.team = 1, 0
        self.events = []
        self.now = 0.0                   # seconds played
        self.run_held = self.run_blocked = False
        self.runner_time = self.step_timer = RUNNER_TIMES[1]
        self._start_half()

    # ---- setting up ------------------------------------------------------
    def _start_half(self):
        self.outs = 0
        self.runners = []                # places on PATH, the leader first
        self._next_batter()

    def _next_batter(self):
        self.balls = self.strikes = 0
        self._next_pitch()

    def _next_pitch(self):
        self.state = READY
        self.timer = 0.0
        self.pitch_name = ""
        self.index = 0                   # where the ball is on its path
        self.ball = None                 # the light of the ball, if any
        self.log = []                    # when the ball reached each light
        self.swing = None
        self.fielder = None
        self.hit_bases = 0
        self.steps = []                  # what SHOW still has to show
        self.lit = True
        self.effect = None               # "flash" or "chase"

    def set_pro(self, pro):
        """The original's switch could be moved between plays."""
        if self.state in (READY, HALF):
            self.pro = pro

    # ---- the keys --------------------------------------------------------
    def pitch(self):
        if self.state != READY:
            return
        rules = self.rules
        self.events.append(("pitch",))
        if rules.only_hit:
            self.pitch_name = "fast ball"
            self.ball = "home"
            self._hit(rules.only_hit)
            return
        chances = (ORIGINAL_PITCHES if rules.pitches == "original"
                   else EXTRA_PITCHES)
        self.pitch_name = rules.only_pitch or self.rng.choices(
            list(chances), list(chances.values()))[0]
        self.state, self.timer = WINDUP, self.rng.choice(WINDUPS)

    def hit(self, delay=0.0):
        """Swing. One swing is allowed for each pitch.

        delay is how many seconds the player's sound lags behind the game.
        The swing then counts from where the ball was heard to be.
        """
        if self.state != PITCH or self.swing:
            return
        index = self.index
        if delay:
            passed = [i for i, when in enumerate(self.log)
                      if when <= self.now - delay]
            index = passed[-1] if passed else 0
        self.index = index
        self.ball = self.thrown.path[index]
        self.swing = self._judge(index, self.now - delay)
        self.events.append(("swing", self.ball))
        self._swung(index)

    def run(self, held):
        """RUN pressed or let go. The runners move only while it is held."""
        if held and not self.run_held:
            self.step_timer = self.runner_time
        self.run_held = held
        if not held:
            self.run_blocked = False

    def score(self):
        """SCORE pressed. It starts the next half inning when one is due."""
        if self.state != HALF:
            return
        if self.team == 1:
            self.inning += 1
        self.team = 1 - self.team
        self.events.append(("half starts",))
        self._start_half()

    # ---- pitching --------------------------------------------------------
    @property
    def thrown(self):
        return PITCHES[self.pitch_name]

    def light_time(self, index):
        """How long the ball stays at one place on its path."""
        return pitch_time(self.pitch_name, index, self.pro, self.rules.speed)

    def _ball_to(self, index):
        self.index = index
        self.ball = self.thrown.path[index]
        self.log.append(self.now)
        self.timer = self.light_time(index)
        self.events.append(("ball", self.ball, index, self.timer))

    def _call(self):
        """No swing: the umpire decides."""
        if self.rng.random() < CALLED_STRIKE:
            self._strike("called strike")
            return
        self.balls += 1
        self.events.append(("call", "ball"))
        if self.balls < 4:
            self._show([(None, CALL_TIME, True)], self._next_pitch)
            return
        self.stats[self.team].walks += 1
        self.events.append(("walk",))
        self._batter_runs(WALK)

    def _strike(self, kind):
        self.strikes += 1
        self.events.append(("call", kind))
        if self.strikes < 3:
            self._show([(None, CALL_TIME, True)], self._next_pitch)
            return
        self.stats[self.team].at_bats += 1
        self.stats[self.team].strikeouts += 1
        self._out("strikeout")
        self._show([(("plop",), PLOP_TIME, True), (None, CALL_TIME, True)],
                   self._batter_done)

    # ---- hitting ---------------------------------------------------------
    def _judge(self, index, when):
        """Where the swing came, and how early or late it was."""
        swing = Swing(self.thrown.path[index])
        if index < ZONE_START:
            into = when - self.log[index]
            swing.early = max(0.0, sum(self.light_time(i) for i in
                                       range(index, ZONE_START)) - into)
        elif index == CATCHER:
            swing.late = max(0.0, when - self.log[CATCHER])
        return swing

    def _swung(self, index):
        zone = index - ZONE_START
        if self.rules.wide_swing:
            if index == ZONE_START - 1:
                zone = 0
            elif index == CATCHER and self.swing.late < 0.12:
                zone = 2
        if not 0 <= zone < len(ZONE) or self.rng.random() < MISS[self.pro]:
            self._strike("swinging strike")
            return
        bases = self.thrown.bases[zone]
        self.ball = ZONE[zone]
        self.stats[self.team].at_bats += 1
        if bases == 3 and self.rng.random() < HOMER:
            self._homer()
        elif self.rng.random() < FLY_OUT:
            self.fielder = fielder_for(zone, bases)
            self._out("fly out")
            self._show([(("plop",), PLOP_TIME, False),
                        (None, FLASH_TIME, True, "flash")],
                       self._batter_done)
        else:
            self._hit(bases, zone)

    def _hit(self, bases, zone=1):
        self.hit_bases = bases
        self.fielder = fielder_for(zone, bases)
        self.hang = HANG_TIME[bases] + HANG_STEP * self.rng.randrange(
            HANG_STEPS)
        steps = [(("beep",), BEEP_TIME, False)] * (bases - 1)
        self._show(steps + [(("beep",), LAST_BEEP_TIME, False)],
                   self._ball_in_play)

    def _ball_in_play(self):
        self.events.append(("in play", self.fielder))
        self._batter_runs(LIVE)
        self.timer = self.hang

    def _homer(self):
        self.stats[self.team].homers += 1
        self.events.append(("homer",))
        self._show([(("tune",), HOMER_TUNE_TIME, False),
                    (None, CHASE_TIME, True, "chase")] * 4,
                   lambda: self._batter_runs(TROT))

    # ---- running ---------------------------------------------------------
    def _batter_runs(self, state):
        self.state = state
        self.lit, self.effect = True, None
        self.runners.append(0)
        self.crossed = 0                 # runs scored on this play
        self.runner_time = self.rng.choice(RUNNER_TIMES)
        self.step_timer = self.runner_time
        # RUN held since before the hit does nothing until it is let go.
        self.run_blocked = self.run_held

    @property
    def moving(self):
        return (self.state in RUNNING and self.run_held
                and not self.run_blocked and bool(self.runners))

    def _step(self):
        """Every runner moves one light, all together."""
        self.step_timer = self.runner_time
        self.runners = [place + 1 for place in self.runners]
        self.events.append(("step", tuple(self.runners)))
        if self.runners[0] == SCORED:
            self.runners.pop(0)
            self.crossed += 1
            self.scores[self.team] += 1
            self.events.append(("crossed",))
        if self.state == WALK and self.runners[-1] == FIRST:
            self._play_over(("walked", self.crossed), out=False)
        elif self.state == TROT and not self.runners:
            self._play_over(("home run", self.crossed), out=False)

    def _fielded(self):
        """The fielder's light goes out. Anyone between bases is in trouble.

        The lights are equally spaced and everyone runs at one speed, so
        either all the runners are on a base or none of them are.
        """
        self.events.append(("fielded",))
        batter = self.runners[-1] if self.runners else SCORED
        self.fielder = self.ball = None
        if batter < FIRST:
            # The manual: the batter is out and the others go back.
            self._out("out at first")
            self.runners = [p - p % 3 for p in self.runners[:-1]]
            self._play_over(("caught", FIRST, self.crossed), out=True)
            return
        kind = min(batter, SCORED) // 3
        if batter % 3 == 0:
            self._count_hit(kind)
            self._play_over(("safe", batter, self.crossed), out=False)
            return
        # The leading runner is out. The others go back from an A light or
        # on to the next base from a B light.
        lead = self.runners.pop(0)
        self._count_hit(kind)
        base = lead - lead % 3 + 3
        self._out("out at " + BASES[base])
        self.runners = [p - 1 if p % 3 == 1 else p + 1
                        for p in self.runners]
        self._play_over(("caught", base, self.crossed), out=True)

    def _count_hit(self, bases):
        name = ("singles", "doubles", "triples", "homers")[bases - 1]
        stats = self.stats[self.team]
        setattr(stats, name, getattr(stats, name) + 1)

    def _play_over(self, result, out):
        self.events.append(result)
        steps = [(("plop",), PLOP_TIME, False)] if out else []
        steps += [(("tune",), RUN_TIME, False)] * self.crossed
        rest = CALL_TIME if out else SAFE_TIME
        self._show(steps + [(None, rest, True)], self._batter_done)

    # ---- outs, innings and the end ---------------------------------------
    def _out(self, how):
        self.outs += 1
        self.events.append(("out", how, self.outs))

    def _batter_done(self):
        if self.outs < 3:
            self._next_batter()
        elif self.rules.endless:
            self._start_half()
        elif self._is_last_half():
            self.state = OVER
            self.events.append(("game over",))
        else:
            self.state = HALF
            self.events.append(("half over", self.inning, self.team))

    def _is_last_half(self):
        """The original always plays the last half, even for a leader."""
        return (self.team == 1 and self.inning >= self.rules.innings
                and not (self.rules.extra_innings
                         and self.scores[0] == self.scores[1]))

    # ---- time ------------------------------------------------------------
    def _show(self, steps, then):
        """Show a list of (event, seconds, lit, effect), then go on."""
        self.state, self.steps, self.then = SHOW, list(steps), then
        self._next_step()

    def _next_step(self):
        if not self.steps:
            self.then()
            return
        event, self.timer, self.lit, *effect = self.steps.pop(0)
        self.effect = effect[0] if effect else None
        self.shown = self.timer
        if event:
            self.events.append(event)

    def update(self, seconds):
        """Let time pass, handling each change at its exact moment."""
        while seconds > 0:
            if self.state in (READY, HALF, OVER):
                self.now += seconds      # a caught ball goes on flashing
                return
            timed = self.state not in (WALK, TROT)
            waits = [seconds]
            if timed:
                waits.append(self.timer)
            if self.moving:
                waits.append(self.step_timer)
            passed = max(0.0, min(waits))
            seconds -= passed
            self.now += passed
            if timed:
                self.timer -= passed
            if self.moving:
                self.step_timer -= passed
                if self.step_timer <= 1e-9:
                    self._step()
                    continue
            if not timed or self.timer > 1e-9:
                continue
            if self.state == WINDUP:
                self.state = PITCH
                self._ball_to(0)
            elif self.state == PITCH:
                if self.index < CATCHER:
                    self._ball_to(self.index + 1)
                else:
                    self._call()
            elif self.state == LIVE:
                self._fielded()
            else:
                self._next_step()

    # ---- what the player sees --------------------------------------------
    @property
    def occupied(self):
        """Names of the bases with a runner standing on them."""
        return [BASES[p] for p in sorted(self.runners)
                if p in (FIRST, SECOND, THIRD)]

    def lights(self):
        """The names of the lights that are lit now."""
        if self.state == SHOW and self.effect == "chase":
            frame = int((self.shown - self.timer) / CHASE_STEP)
            return set(CHASE[min(frame, len(CHASE) - 1)])
        lit = {PATH[p] for p in self.runners if p < SCORED}
        if self.state == SHOW and not self.lit:
            # The original's processor could not light anything while it
            # made a sound, so the whole field goes dark for a moment.
            return set()
        if self.ball:
            lit.add(self.ball)
        if self.fielder:
            if self.effect != "flash" or self.now % FLASH_EVERY < FLASH_ON:
                lit.add(self.fielder)
        return lit

    def display(self, show_score=False):
        """The four digits, and which one has its dot lit (or None).

        Normally inning, outs, balls and strikes. The dot tells who bats:
        the outs digit for Visitor, the strikes digit for Home. The score is
        two digits for each team.
        """
        dot = 1 if self.team == 0 else 3
        if show_score or self.state == OVER:
            return (f"{self.scores[0] % 100:02}{self.scores[1] % 100:02}",
                    None if self.state == OVER else dot)
        if self.state == READY:
            return (f"{self.inning % 10}{self.outs}{self.balls}"
                    f"{self.strikes}", dot)
        if self.state == HALF or (self.state == SHOW and self.lit
                                  and not self.effect):
            return f"  {self.balls % 10}{self.strikes}", None
        return "    ", None


def pitch_time(name, index, pro=1, speed=1.0):
    """How long a pitch stays at one place on its path, in seconds."""
    pitch = PITCHES[name]
    if index == CATCHER:
        seconds = (SLOW_CATCHER_TIME if pitch.slow else CATCHER_TIME)[pro]
    elif pitch.slow and index >= SLOWS_AT:
        seconds = SLOW_TIME[pro]
    else:
        seconds = LIGHT_TIME[pro]
    return seconds / (pitch.speed * speed)


def fielder_for(zone, bases):
    """Which light a hit goes to. An early swing pulls the ball left."""
    if bases == 3:
        return "center"
    if bases == 2:
        return "left" if zone == 0 else "right"
    return "deep first" if zone == 2 else "deep third"
