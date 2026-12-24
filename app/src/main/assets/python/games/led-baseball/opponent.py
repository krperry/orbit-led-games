"""A computer batter for enhanced games.

It presses the same keys as a person and knows only what a person can see or
hear: where the ball is, how many beeps a hit made and how fast its runners
are. It never looks at the dice or at the time a fielder has left.
"""
from game import (FIRST, HANG_STEP, HANG_STEPS, HANG_TIME, LIVE, PITCH,
                  READY, TROT, WALK, ZONE_START)

# How far off its swings are, in seconds, how often it swings, and how much
# time it wants to spare before it tries for another base.
LEVELS = {"rookie": (0.16, 0.8, 0.0), "veteran": (0.1, 0.8, 0.15),
          "all star": (0.055, 0.85, 0.25)}
THINKING = 2.5                 # seconds before each pitch, to hear the speech


class Opponent:
    def __init__(self, level, rng):
        self.spread, self.swings, self.spare = LEVELS[level]
        self.rng = rng
        self.wait = THINKING
        self.swing_in = None
        self.running_for = 0.0

    def update(self, game, seconds):
        """Decide what to press. Call this just before game.update()."""
        if game.state == READY:
            self.wait -= seconds
            if self.wait <= 0:
                self.wait, self.swing_in = THINKING, None
                game.run(False)
                game.pitch()
        elif game.state == PITCH and not game.swing:
            self._bat(game, seconds)
        elif game.state in (WALK, TROT):
            game.run(True)
        elif game.state == LIVE:
            self.running_for += seconds
            game.run(self._keep_running(game))
        else:
            self.running_for = 0.0
            game.run(False)

    def _bat(self, game, seconds):
        if self.swing_in is None:
            if self.rng.random() > self.swings:
                self.swing_in = float("inf")
            else:
                # Aim for the middle of the light over the plate.
                aim = (sum(game.light_time(i)
                           for i in range(ZONE_START + 1))
                       + game.light_time(ZONE_START + 1) / 2)
                self.swing_in = max(0.0, self.rng.gauss(aim, self.spread))
        self.swing_in -= seconds
        if self.swing_in <= 0:
            game.hit()

    def _keep_running(self, game):
        """Run on if the next base looks likely before the ball is fielded."""
        batter = game.runners[-1] if game.runners else 0
        if batter % 3 or batter < FIRST:
            return bool(game.runners)
        usual = HANG_TIME[game.hit_bases] + HANG_STEP * (HANG_STEPS - 1) / 2
        left = usual - self.running_for
        return bool(game.runners) and left - 3 * game.runner_time > self.spare
