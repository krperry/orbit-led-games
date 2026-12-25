"""The sounds of LED Fencing. What all duels share is in cues.py.

The opponent is a ring of metal. It gets higher and faster as the gap closes.
"""
import numpy as np

from cues import (  # noqa: F401
    ROW_NOTES, bump, clash, defeat, edge, get_set, go, heart, locked,
    my_dash, my_guard, my_guard_down, my_miss, my_windup, my_zone, parry,
    ring_bell, rival_guard, rival_guard_down, rival_miss, rival_zone,
    scored, stopped, struck, tick, tired, victory, warning, windup)
from waves import bell, fall_off, join, mix, noise, silence, slide, soft


def step(row: int = 0) -> np.ndarray:
    """Your shoe on the metal piste."""
    return mix(fall_off(noise(0.04, 0.35, 0.002, 6)), soft(262, 0.05, 0.5))


def presence(gap: int, reach: int) -> np.ndarray:
    """Metal that rings: high when close, low when far. In reach of the long
    touch there is one more ring, and in reach of the fast touch two."""
    ring = bell(1150 * 0.9 ** gap, 0.09, 0.85)
    ping = bell(2300, 0.045, 0.7)
    return join(ring, *([ping] * reach))


def rival_step(above: int, closer: int = 0) -> np.ndarray:
    """The opponent's shoes: up if they come closer, down if they go."""
    tap = mix(fall_off(noise(0.03, 0.35, 0.002, 3)), soft(330, 0.04, 0.5))
    if not closer:
        return tap
    return join(tap, silence(0.015),
                soft(330 * (1.5 if closer > 0 else 0.67), 0.05, 0.6))


def rival_dash(above: int) -> np.ndarray:
    return mix(noise(0.13, 0.25, 0.03, 1), slide(900, 420, 0.13, 0.4))


# ---- the opening announcement --------------------------------------------
def blades() -> np.ndarray:
    """Two pieces of metal touch."""
    return mix(bell(1760, 0.35, 0.6), bell(2217, 0.25, 0.4),
               fall_off(noise(0.02, 0.5, 0.001, 1)))


def intro_start() -> np.ndarray:
    """Blades, and an opponent who comes closer."""
    walk = [part for gap in range(6, 0, -1) for part in (
        rival_step(0, 1), silence(0.05), presence(gap, 0),
        silence(0.08))]
    return join(blades(), silence(0.1), blades(), silence(0.4), *walk)


def intro_end() -> np.ndarray:
    return join(windup("fast", 0.42), parry(), silence(0.08),
                windup("long", 0.65), silence(0.05), scored(1), blades(),
                silence(0.2))
