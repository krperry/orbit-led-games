"""How the ball and the pins knock into each other.

Seen from above, the ball and the pins are discs. They bounce off each other
and slow down. That is all, and it uses no chance: the same ball always
gives the same result. Lengths are in boards: the lane is 7 boards wide, and
0 is its middle.
"""
import math

HALF_LANE = 3.5
ROW = 1.75                               # between two rows of pins
# Pin number: how far right of the middle, and how far behind pin 1.
PINS = {1: (0.0, 0.0), 2: (-1.01, ROW), 3: (1.01, ROW),
        4: (-2.02, 2 * ROW), 5: (0.0, 2 * ROW), 6: (2.02, 2 * ROW),
        7: (-3.03, 3 * ROW), 8: (-1.01, 3 * ROW), 9: (1.01, 3 * ROW),
        10: (3.03, 3 * ROW)}
RACK = frozenset(PINS)
BALL_SIZE, PIN_SIZE = 0.72, 0.4          # half as wide as they are
FALLING = 0.62                           # a falling pin reaches farther
BALL_WEIGHT = 4.5                        # a pin weighs 1
BOUNCE = 0.75
SLOW = 0.55                              # how fast a sliding pin slows down
STEP = 0.004


def knock(standing: frozenset, x: float, slant: float,
          speed: float) -> list[tuple[float, int]]:
    """Roll the ball into the pins that stand.

    x is where the ball crosses the row of pin 1, and slant is how far it
    moves right for each board forward. Returns when each pin falls, in
    seconds, in the order they fall.
    """
    size = {0: BALL_SIZE, **{pin: PIN_SIZE for pin in standing}}
    weight = {0: BALL_WEIGHT, **{pin: 1.0 for pin in standing}}
    back = 1.6
    place = {0: [x - slant * back, -back],
             **{pin: list(PINS[pin]) for pin in standing}}
    length = math.hypot(slant, 1)
    pace = {0: [speed * slant / length, speed / length],
            **{pin: [0.0, 0.0] for pin in standing}}
    fallen: list[tuple[float, int]] = []
    down: set[int] = set()
    moving = {0}
    time = 0.0
    while moving and time < 4:
        time += STEP
        for body in list(moving):
            px, py = place[body]
            vx, vy = pace[body]
            place[body] = [px + vx * STEP, py + vy * STEP]
            if body:
                part = max(0.0, 1 - SLOW * STEP
                           * 10 / max(1.0, math.hypot(vx, vy)))
                pace[body] = [vx * part, vy * part]
            now = place[body]
            if (abs(now[0]) > HALF_LANE + 1.2 or now[1] > 3 * ROW + 2.5
                    or now[1] < -2.5
                    or math.hypot(*pace[body]) < 0.4):
                moving.discard(body)
        for body in sorted(moving):
            for other in sorted(place):
                if other == body or (other in moving and other < body):
                    continue
                if other and other in down and other not in moving:
                    continue                     # it lies on the lane
                if not other and 0 not in moving:
                    continue
                if collide(body, other, place, pace, size, weight):
                    for hit in (body, other):
                        if hit and hit not in down:
                            down.add(hit)
                            size[hit] = FALLING
                            fallen.append((time, hit))
                        moving.add(hit)
    return fallen


def collide(a: int, b: int, place: dict, pace: dict, size: dict,
            weight: dict) -> bool:
    """Bounce two discs off each other if they touch and come closer."""
    dx, dy = place[b][0] - place[a][0], place[b][1] - place[a][1]
    apart = math.hypot(dx, dy)
    if apart >= size[a] + size[b] or apart == 0:
        return False
    dx, dy = dx / apart, dy / apart
    closing = ((pace[a][0] - pace[b][0]) * dx
               + (pace[a][1] - pace[b][1]) * dy)
    if closing <= 0:
        return False
    push = (1 + BOUNCE) * closing / (1 / weight[a] + 1 / weight[b])
    pace[a] = [pace[a][0] - push * dx / weight[a],
               pace[a][1] - push * dy / weight[a]]
    pace[b] = [pace[b][0] + push * dx / weight[b],
               pace[b][1] + push * dy / weight[b]]
    return True
