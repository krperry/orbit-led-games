"""Game controllers. They press the same keys that a keyboard has.

Without controllers, or on a system that knows none, nothing here does
anything. The game never needs one.
"""
import math
import time

import pygame

import crashlog

try:
    from pygame._sdl2 import controller as known
    READY = hasattr(pygame, "joystick")
except ImportError:                      # such as on Android
    known, READY = None, False

DEAD_ZONE = 0.25
SLOW = 0.1                               # vibrating may not take longer
BUTTONS = {} if not READY else {
    "a": pygame.CONTROLLER_BUTTON_A, "b": pygame.CONTROLLER_BUTTON_B,
    "x": pygame.CONTROLLER_BUTTON_X, "y": pygame.CONTROLLER_BUTTON_Y,
    "lb": pygame.CONTROLLER_BUTTON_LEFTSHOULDER,
    "rb": pygame.CONTROLLER_BUTTON_RIGHTSHOULDER,
    "back": pygame.CONTROLLER_BUTTON_BACK,
    "start": pygame.CONTROLLER_BUTTON_START,
    "up": pygame.CONTROLLER_BUTTON_DPAD_UP,
    "down": pygame.CONTROLLER_BUTTON_DPAD_DOWN,
    "left": pygame.CONTROLLER_BUTTON_DPAD_LEFT,
    "right": pygame.CONTROLLER_BUTTON_DPAD_RIGHT}
# For a controller that the system has no layout for.
PLAIN = ("a", "b", "x", "y", "lb", "rb", "back", "start")
IN_GAME = {
    "left": pygame.K_LEFT, "right": pygame.K_RIGHT, "up": pygame.K_UP,
    "rt": pygame.K_UP, "down": pygame.K_DOWN, "lt": pygame.K_DOWN,
    "a": pygame.K_SPACE, "rb": pygame.K_SPACE, "x": pygame.K_f,
    "lb": pygame.K_f, "y": pygame.K_d, "back": pygame.K_s,
    "start": pygame.K_ESCAPE}
IN_MENU = {
    "up": pygame.K_UP, "stick up": pygame.K_UP, "down": pygame.K_DOWN,
    "stick down": pygame.K_DOWN, "a": pygame.K_RETURN,
    "b": pygame.K_ESCAPE}


class Pad:
    """One controller."""

    def __init__(self, index: int):
        self.joystick = pygame.joystick.Joystick(index)
        self.id = self.joystick.get_instance_id()
        self.mapped = (known.Controller.from_joystick(self.joystick)
                       if known.is_controller(index) else None)
        self.pushed = ""                 # the stick, as a menu button
        self.shakes = True               # not if it is broken or too slow

    def read(self) -> tuple[float, float, set[str]]:
        """The stick, and the buttons that are down."""
        if self.mapped:
            down = {name for name, number in BUTTONS.items()
                    if self.mapped.get_button(number)}
            for name, axis in (("lt", pygame.CONTROLLER_AXIS_TRIGGERLEFT),
                               ("rt", pygame.CONTROLLER_AXIS_TRIGGERRIGHT)):
                if self.mapped.get_axis(axis) > 9000:
                    down.add(name)
            x, y = (self.mapped.get_axis(axis) / 32767 for axis in (
                pygame.CONTROLLER_AXIS_LEFTX, pygame.CONTROLLER_AXIS_LEFTY))
        else:
            joy = self.joystick
            down = {name for number, name in enumerate(PLAIN)
                    if number < joy.get_numbuttons()
                    and joy.get_button(number)}
            if joy.get_numhats():
                across, up = joy.get_hat(0)
                down |= {name for name, on in (
                    ("left", across < 0), ("right", across > 0),
                    ("up", up > 0), ("down", up < 0)) if on}
            x, y = ((joy.get_axis(0), joy.get_axis(1))
                    if joy.get_numaxes() >= 2 else (0.0, 0.0))
        if abs(y) > 0.6:                 # and it stays until it is let go
            self.pushed = "stick up" if y < 0 else "stick down"
        elif abs(y) < 0.4:
            self.pushed = ""
        return x, y, down | ({self.pushed} if self.pushed else set())


class Pads:
    """All the controllers, which work together as one."""

    def __init__(self) -> None:
        self.all: dict[int, Pad] = {}
        self.keys: set[int] = set()      # what they hold down now
        self.in_game = False
        self.ready = READY
        self.lost = False                # one broke while we read it

    def event(self, event) -> str:
        """Was one connected or taken away? Returns words about it.

        gamepad.py begins to look for controllers when the player turns
        them on.
        """
        if not self.ready:
            return ""
        if event.type == pygame.JOYDEVICEADDED:
            try:
                pad = Pad(event.device_index)
            except Exception:            # pygame has two kinds of errors
                return ""
            new = pad.id not in self.all
            self.all[pad.id] = pad
            return "Controller connected." if new else ""
        if event.type == pygame.JOYDEVICEREMOVED:
            if self.all.pop(event.instance_id, None):
                return "Controller disconnected."
        return ""

    def poll(self, in_game: bool) -> tuple[set[int], set[int], float]:
        """Keys that went down, keys that came up, and the steering.

        A button that is held while a menu opens or closes does nothing
        until it is pressed again.
        """
        down: set[str] = set()
        steer = 0.0
        for number, pad in list(self.all.items()):
            try:
                x, _, buttons = pad.read()
            except Exception as error:   # as if it had been taken away
                crashlog.fact(f"A controller broke: {type(error).__name__}")
                del self.all[number]
                self.lost = True
                continue
            down |= buttons
            if abs(x) > DEAD_ZONE:
                steer += math.copysign((abs(x) - DEAD_ZONE)
                                       / (1 - DEAD_ZONE), x)
        names = IN_GAME if in_game else IN_MENU
        keys = {names[name] for name in down if name in names}
        before, self.keys = self.keys, keys
        if in_game != self.in_game:
            self.in_game = in_game
            return set(), set(), 0.0
        return keys - before, before - keys, max(-1.0, min(1.0, steer))

    def rumble(self) -> None:
        for pad in self.all.values():
            if not getattr(pad, "shakes", False):
                continue
            begun = time.perf_counter()
            try:
                pad.joystick.rumble(1.0, 1.0, 400)
            except Exception:
                pad.shakes = False
            if time.perf_counter() - begun > SLOW:
                pad.shakes = False       # the game waited, so never again
                crashlog.fact("Slow: vibration")
