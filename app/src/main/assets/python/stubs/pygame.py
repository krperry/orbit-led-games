"""The small part of pygame that the games use, without a window.

Sounds go to the mixer in the app. There is nothing to see, so everything
that draws does nothing.
"""
import string
import sys
import time as clock
import types

host = None                    # set by orbit.runner

for _letter in string.ascii_lowercase + string.digits:
    globals()["K_" + _letter] = ord(_letter)
K_BACKSPACE, K_TAB, K_RETURN, K_ESCAPE, K_SPACE = 8, 9, 13, 27, 32
(K_UP, K_DOWN, K_LEFT, K_RIGHT, K_HOME, K_END, K_PAGEUP, K_PAGEDOWN,
 K_INSERT, K_DELETE) = range(1001, 1011)
(K_F1, K_F2, K_F3, K_F4, K_F5, K_F6, K_F7, K_F8, K_F9, K_F10, K_F11,
 K_F12) = range(1101, 1113)
(K_LCTRL, K_RCTRL, K_LSHIFT, K_RSHIFT, K_LALT, K_RALT, K_LGUI, K_RGUI,
 K_CAPSLOCK, K_NUMLOCKCLEAR, K_KP_ENTER) = range(1201, 1212)
(K_KP0, K_KP1, K_KP2, K_KP3, K_KP4, K_KP5, K_KP6, K_KP7, K_KP8,
 K_KP9, K_KP_EQUALS) = range(1301, 1312)
K_KP_MINUS, K_KP_PERIOD, K_KP_PLUS = range(1401, 1404)
K_COMMA, K_PERIOD, K_EQUALS, K_MINUS, K_SLASH, K_BACKQUOTE = map(
    ord, ",.=-/`")
KMOD_SHIFT, KMOD_CTRL, KMOD_ALT = 3, 192, 768
(QUIT, KEYDOWN, KEYUP, MOUSEBUTTONDOWN, MOUSEBUTTONUP,
 WINDOWFOCUSLOST) = range(1, 7)
FULLSCREEN = RESIZABLE = 0


class error(RuntimeError):
    pass


class Nothing:
    """Accepts anything and does nothing."""

    def __init__(self, *args, **more):
        pass

    def __call__(self, *args, **more):
        return self

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return self


Surface = Rect = Nothing
font, image, draw, transform = (Nothing() for _ in range(4))
time = types.SimpleNamespace(
    wait=Nothing(), Clock=Nothing(),
    get_ticks=lambda: int(clock.monotonic() * 1000))
# Card Table brings its window to the front with this.
sys.modules["pygame.window"] = types.SimpleNamespace(Window=Nothing())


def init():
    pass


quit = init
display = types.SimpleNamespace(
    init=init, set_caption=Nothing(), set_mode=Nothing(),
    get_desktop_sizes=lambda: [(100, 100)])


class _Keys:
    mods = 0

    def get_mods(self):
        return self.mods

    set_repeat = Nothing()

    def name(self, key):
        return chr(key) if 32 < key < 127 else ""


key = _Keys()


class Sound:
    """A list of pieces of sounds.pcm, or a recording from a file."""

    def __init__(self, path=None, pieces="", left=1.0, right=1.0):
        self.path, self.pieces = path, pieces
        self.left, self.right, self.volume = left, right, 1.0

    def set_volume(self, volume):
        self.volume = volume

    def get_length(self):
        """In seconds. Each piece is start:length:kind, and 1 is mono."""
        parts = [part.split(":") for part in self.pieces.split(",") if part]
        return sum(int(length) // (1 if kind == "1" else 2)
                   for _, length, kind in parts) / 48000

    def stop(self):
        for channel in list(Channel.made.values()):
            if channel.sound is self:
                channel.stop()


class Channel:
    """One sound at a time.

    The games start a sound and set its volume right after. Waiting for
    flush() makes those one step, so nothing is loud for a moment.
    """
    made: dict = {}

    def __new__(cls, number):
        if number not in cls.made:
            self = cls.made[number] = super().__new__(cls)
            self.number, self.sound, self.loops = number, None, 0
            self.waiting, self.levels = False, (1.0, 1.0)
        return cls.made[number]

    def play(self, sound, loops=0):
        self.sound, self.loops = sound, loops
        self.waiting, self.levels = True, (1.0, 1.0)

    def queue(self, sound):
        """Play it right after the sound that starts now."""
        if self.waiting:
            sound = Sound(pieces=f"{self.sound.pieces},{sound.pieces}")
        self.play(sound)

    def set_volume(self, left, right=None):
        self.levels = left, left if right is None else right
        if not self.waiting and self.sound:
            host.volume(self.number, *self._loudness())

    def _loudness(self):
        s = self.sound
        return (s.left * s.volume * self.levels[0],
                s.right * s.volume * self.levels[1])

    def flush(self):
        if self.waiting:
            self.waiting = False
            if self.sound.path:
                host.playFile(self.number, self._loudness()[0])
            else:
                host.play(self.number, self.sound.pieces, *self._loudness(),
                          self.loops)

    def stop(self):
        self.waiting, self.sound = False, None
        host.stop(self.number)

    def get_busy(self):
        return self.waiting or bool(host.busy(self.number))


def flush():
    for channel in list(Channel.made.values()):
        channel.flush()


def _stop_all():
    for channel in list(Channel.made.values()):
        channel.stop()


mixer = types.SimpleNamespace(
    pre_init=Nothing(), init=init, quit=init, get_init=lambda: True,
    set_num_channels=Nothing(), set_reserved=Nothing(), stop=_stop_all,
    Channel=Channel, Sound=Sound)
sndarray = types.SimpleNamespace(make_sound=lambda sound: sound)
event = types.SimpleNamespace(Event=Nothing, get=lambda: [], clear=Nothing())
