"""Plays the games on a PC, without sound, by pressing the Speak's keys."""
import random
import sys
import tempfile

from games import LETTERS, ORBIT, PYTHON

if str(ORBIT) not in sys.path:
    sys.path.insert(0, str(ORBIT))

from orbit import runner  # noqa: E402

DOTS = tuple(range(3001, 3007))
LEFT, RIGHT, UP, DOWN, SELECT = 3014, 3015, 3016, 3017, 3018
SPACE, DOT7, DOT8, LEAVE = 3009, 3007, 3008, 3445
F3, F4 = 3012, 3013
DELETE, TAB, HOME, END, PAGE_UP, PAGE_DOWN = SPECIAL = [
    3417, 3422, 3397, 3432, 3398, 3440]


def cell(letter: str) -> int:
    from orbit import keys
    dots = next(d for d, code in {**keys.LETTERS, **keys.DIGITS}.items()
                if code == ord(letter))
    single = {1: 3001, 2: 3002, 4: 3003, 8: 3004, 16: 3005, 32: 3006}
    return single.get(dots) or 3200 + dots


class Host:
    """Stands in for the Kotlin side, and writes down what it is told."""

    def __init__(self, stereo=False):
        self.said, self.played, self.wide = [], [], stereo

    def say(self, text): self.said.append(text)
    def hush(self): pass
    def stereo(self): return self.wide
    def busy(self, number): return False
    def stop(self, number): pass
    def bank(self, folder): self.folder = folder
    def volume(self, number, left, right): pass
    def playFile(self, number, volume): self.played.append("welcome")

    def play(self, number, pieces, left, right, loops):
        self.played.append(pieces)


class Player:
    def __init__(self, folder, stereo=False, seed=1, data=None):
        random.seed(seed)
        self.random = random.Random(seed)
        self.host = Host(stereo)
        self.data = data or tempfile.mkdtemp()
        self.run = runner.start(
            self.host, folder, str(PYTHON), self.data, False)
        self.run.app.rng = random.Random(seed)   # the same game each time
        self.wait(1.5)

    @property
    def app(self):
        """The app that has the keys: at Card Table, that of the game."""
        return (self.run.guest or self.run).app

    def wait(self, seconds, step=0.01):
        for _ in range(max(1, round(seconds / step))):
            self.run.step(step)
            self.run.flush()

    def press(self, code, hold=0.05):
        self.run.handle((code, 0, 0))
        self.wait(hold)
        self.run.handle((code, 1, 0))
        self.wait(0.03)

    def choose(self, *lines):
        """Go to each menu line and press Select."""
        for line in lines:
            items = self.app.page_items()
            at = next(i for i, item in enumerate(items)
                      if item == line or item.startswith(line + ":"))
            while self.app.choice != at:
                self.press(DOWN if self.app.choice < at else UP)
            self.press(SELECT)
            self.wait(0.7)

    def pick(self, name="", kind="extended"):
        """Choose a game in the main menu, as its lines do."""
        import gamemenu
        app = self.app
        if gamemenu.TYPE in app.options:
            app.set_option(gamemenu.TYPE, kind)
        if name and len(app.GAMES[kind]) > 1:
            app.set_option(gamemenu.game_line(kind, app.GAMES), name)

    def start(self, name="", kind="extended"):
        self.pick(name, kind)
        self.choose("Play")

    def wander(self, steps):
        """Press keys at random, in the menus and in the games."""
        pick = self.random
        for _ in range(steps):
            letters = LETTERS[(self.run.guest or self.run).folder]
            if self.app.page == "game":
                code = pick.choice(
                    [LEFT, RIGHT, UP, DOWN, SPACE, SPACE, SELECT, *DOTS]
                    + [cell(x) for x in letters] + SPECIAL
                    + [DOT7, DOT8, F3, F4])
                if pick.random() < 0.004:
                    code = LEAVE
                self.press(code, pick.choice((0.03, 0.1, 0.3, 1.0)))
                self.wait(pick.choice((0, 0, 0.2, 1)))
            else:
                self.press(pick.choice(
                    [DOWN, DOWN, UP, SELECT, SELECT, SELECT, LEFT, SPACE]
                    + [LEAVE] * (self.app.page != "Main menu"
                                 or bool(self.run.guest))))
                self.wait(0.1)
            if not self.run.app.running:
                self.run.app.running = True
