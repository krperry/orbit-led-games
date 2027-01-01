"""The table: its menus, players, favorites and the games set aside."""
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any, Callable

import pygame

import shell
import together
from catalog import DRILLS, KINDS, Game, find_games
from host import Seat, command
from picture import Board
from seat import OPENING
from shell import COMMON, LEARN, QUIZ, VOLUMES, Shell, load, plural, save

GAMES = Path(__file__).parent / "games"
TABLE, CLASSIC, EXTENDED = "Table", "classic", "extended"
SHOW, ALL, FAVORITES, RECENT = "Show", "all games", "favorites", "recent"
PLAYER, EVERYONE = "Player", "everyone"
PLAYERS = (EVERYONE, "red", "yellow", "green", "blue")
MAIN, MORE, START = "Main menu", "More about this game", "Start a game"
PLAY, FAVORITE, SETTINGS, LEARN_IT, LAST, CLOSE = (
    "Play", "Favorite", "Its settings", "Learn its sounds", "Last played",
    "Close it without going on")
SHARED = (*(name for name in COMMON if name != OPENING), "Game volume",
          "Key volume")
HOW_TO = "How to use the table"
WHICH = "The games"


class App(Shell):
    NAME = "LED Card Table"
    VERSION = "1.2.0"                    # keep the same as pyproject.toml
    PLACE = GAMES                        # where the games are
    SEAT: Callable[..., Any] = Seat      # the tests have another one
    CHANNELS = {"arcade": "Game volume", "keys": "Key volume"}
    VOLUME_LINES = ("Game volume", "Key volume")
    OPTIONS = {
        TABLE: ((CLASSIC, EXTENDED), CLASSIC),
        SHOW: ((ALL, FAVORITES, RECENT, *KINDS), ALL),
        PLAYER: (PLAYERS, EVERYONE),
        "Game volume": (VOLUMES, "80"), "Key volume": (VOLUMES, "60")}
    PAGES = {
        MAIN: [], MORE: [], START: [], DRILLS: [],
        "Help": [LEARN, QUIZ, HOW_TO, WHICH, "Full help page", "About"],
        "Game menu": ["Settings", "Help"]}
    TEXTS = {
        HOW_TO: [
            "The main menu has the card games. Choose one with Up and Down "
            "Arrow, or press the first letter of its name. Enter starts it. "
            "The game opens in a window of its own and has its own menu.",
            "When you leave the main menu of a game with Escape, you are "
            "back at the table, on the same line.",
            "The classic table is only that. Set Table to extended for "
            "more: Show, Practice and Player come into the main menu, and "
            "Right Arrow on a game opens a page about it.",
            "On that page you can start one of the game's types right away, "
            "make it a favorite, learn its sounds, or let it keep its own "
            "settings.",
            "Show makes the menu shorter: only your favorites, the games "
            "that you played last, or one kind of game. Practice has the "
            "practice of all games.",
            "Put the game aside is in the game menu, which Escape opens in "
            "a game, when you started it from the extended table. The "
            "window goes away, and the game waits. Choose it again to go "
            "on. It opens stopped, so no card shows before you are ready.",
            "Each player has their own settings, favorites, high scores and "
            "games set aside. Everyone is the player at the start, and "
            "shares scores with the games that you installed alone.",
            "The settings of the table are for all games: sounds, speech, "
            "volumes and the picture. If you change one in a game, it "
            "changes at the table too. A game with its own settings does "
            "not take part in this."],
        WHICH: [""],
        "About": [f"{NAME}, version {VERSION}. Twelve card games of light "
                  "in one place. It is a new design and copies no old "
                  "handheld. The source code is at "
                  "github.com/krperry/led-card-table."]}

    def __init__(self, today: Callable[[], date] = date.today, **more):
        self.today = today
        self.games, self.missing = find_games(self.PLACE)
        self.titles = {game.title: game for game in self.games}
        self.REPORTS = tuple(game.name for game in self.games)
        self.at: Game | None = None      # the game of the page MORE
        self.playing: Any = None         # the seat in use, and its game
        self.in_use: Game | None = None
        self.waiting: dict[tuple[str, str], Any] = {}    # set aside
        self.lookout = together.Lookout()
        self.back = []
        more.setdefault("panel", Board)
        super().__init__(**more)
        self.TEXTS = {**self.TEXTS, WHICH: self.about_games()}

    # ---- the players and what is kept for them ---------------------------
    def place_of(self, player: str) -> Path:
        return (self.base if player == EVERYONE
                else self.base / "players" / player)

    def load_options(self):
        self.base = self.folder
        kept = load(self.base / "table.json")
        player, kind = kept.get("player"), kept.get("table")
        self.player = player if player in PLAYERS else EVERYONE
        self.kind = EXTENDED if kind == EXTENDED else CLASSIC
        return self.sit_down()

    def sit_down(self) -> dict[str, str]:
        """Load everything of the player."""
        self.folder = self.place_of(self.player)
        self.chosen = super().load_options()
        self.chosen.update({PLAYER: self.player, TABLE: self.kind})
        kept = load(self.folder / "games.json")

        def folders(name):
            found = kept.get(name)
            return [each for each in found if isinstance(each, str)] \
                if isinstance(found, list) else []
        self.favorites, self.apart = folders("favorites"), folders("apart")
        last = kept.get("last")
        self.last = {folder: each for folder, each in (
            last if isinstance(last, dict) else {}).items()
            if isinstance(each, dict) and all(
                isinstance(each.get(key), str) for key in ("line", "day"))}
        self.refresh()
        return self.chosen

    def keep(self) -> None:
        save(self.folder / "games.json", {
            "favorites": self.favorites, "apart": self.apart,
            "last": self.last})

    def home_of(self, game: Game) -> Path:
        """Where a game keeps the settings and scores of this player."""
        if self.player != EVERYONE:
            return self.folder / game.name
        if self.FOLDER:                  # a test: away from the real ones
            return self.base / "everyone" / game.name
        return shell.DATA / game.name

    def shares(self, game: Game) -> bool:
        return game.folder not in self.apart

    def set_option(self, name, value):
        if name == PLAYER and value != self.player:
            full = self.chosen["Full screen"]
            self.player = value
            self.keep_table()
            self.sit_down()
            if self.chosen["Full screen"] != full:
                self.open_window()
            self.set_levels()
            self.drawn = None
            return
        super().set_option(name, value)
        if name == TABLE:                # the same for all players
            self.kind = value
            self.keep_table()
        self.refresh()

    def keep_table(self) -> None:
        save(self.base / "table.json", {
            "player": self.player, "table": self.kind})

    def choose(self):
        if self.page == SHOW:
            value = self.options[SHOW][0][self.choice]
            if not self.shown(value):
                self.say("There are no favorites yet. Right Arrow on a game "
                         "opens a page where you can make it one."
                         if value == FAVORITES else
                         "There are no games of this kind yet.")
                return
        super().choose()

    def restore(self) -> None:
        super().restore()
        self.chosen.update({PLAYER: self.player, TABLE: self.kind})
        self.refresh()

    # ---- the main menu ---------------------------------------------------
    @property
    def extended(self) -> bool:
        return self.chosen[TABLE] == EXTENDED

    def shown(self, show: str = "") -> list[Game]:
        """The games of the menu, for the chosen Show or another one."""
        show = show or (self.chosen[SHOW] if self.extended else ALL)
        if show == FAVORITES:
            return [g for g in self.games if g.folder in self.favorites]
        if show == RECENT:
            played = [g for g in self.games if g.folder in self.last]
            return sorted(played, key=lambda g: self.last[g.folder].get(
                "number", 0), reverse=True)
        return [g for g in self.games if show == ALL or show in g.kinds]

    def refresh(self) -> None:
        """Make the menus again. The choice stays on its line."""
        old = self.pages[MAIN]
        new = [game.title for game in self.shown()] + (
            [SHOW, DRILLS, TABLE, PLAYER] if self.extended else [TABLE]) + [
            "High scores", "Settings", "Help", *self.alone_lines()]
        self.pages[MAIN] = new
        self.pages[DRILLS] = [f"{game.title}: {line}" for game in self.games
                              for line in game.practice]

        def moved(page, choice):
            if page != MAIN or choice >= len(old):
                return choice
            return new.index(old[choice]) if old[choice] in new else 0
        self.back = [(page, moved(page, choice))
                     for page, choice in self.back]
        if getattr(self, "page", "") == MAIN:
            self.choice = moved(MAIN, self.choice)
        elif getattr(self, "page", "") == MORE:
            self.choice = min(self.choice, len(self.page_items()) - 1)

    def aside(self, game: Game):
        """The seat of this player's game that was set aside."""
        return self.waiting.get((self.player, game.folder))

    def game_line(self, game: Game) -> str:
        words = "Set aside. " if self.aside(game) else ""
        return f"{game.title}. {words}{game.about}"

    def last_line(self, game: Game) -> str:
        last = self.last.get(game.folder)
        if not last:
            return "You have not played it yet"
        try:
            days = (self.today() - date.fromisoformat(last["day"])).days
        except ValueError:
            days = -1
        day = {0: "today", 1: "yesterday"}.get(
            days, plural(days, "day") + " ago" if days > 0 else "")
        end = "to the end" if last.get("ended") else "not to the end"
        return f"{LAST}: {last['line']}, {end}, {day}".rstrip(", ")

    def more_lines(self, game: Game) -> dict[str, tuple[str, Callable]]:
        """The page about a game: each line, its words and what it does."""
        aside, liked = self.aside(game), game.folder in self.favorites
        lines = {
            PLAY: ("Go on with it" if aside else PLAY,
                   lambda: self.start(game)),
            START: (START, lambda: self.open_page(START)),
            FAVORITE: (f"{FAVORITE}: {'yes' if liked else 'no'}",
                       lambda: self.turn(self.favorites, FAVORITE)),
            SETTINGS: (f"{SETTINGS}: "
                       + ("those of the table" if self.shares(game)
                          else "its own"),
                       lambda: self.turn(self.apart, SETTINGS)),
            LEARN_IT: (LEARN_IT, lambda: self.start(game, learn=True)),
            LAST: (self.last_line(game),
                   lambda: self.say(self.last_line(game)))}
        if aside:
            lines[CLOSE] = (CLOSE, lambda: self.ask(
                f"End the game of {game.title} that is set aside?",
                lambda: self.let_end(game)))
        if not game.types:
            del lines[START]
        return lines

    def turn(self, folders: list[str], line: str) -> None:
        """A game is in the list or not."""
        folder = self.at.folder
        if folder in folders:
            folders.remove(folder)
        else:
            folders.append(folder)
        self.keep()
        self.refresh()
        self.say(self.more_lines(self.at)[line][0], always=True)

    def open_more(self, game: Game) -> None:
        self.at = game
        self.pages[MORE] = list(self.more_lines(game))
        self.pages[START] = [
            f"{kind}: {line}"[0].upper() + f"{kind}: {line}"[1:]
            for kind, lines in game.types.items() for line in lines]
        self.open_page(MORE)

    def title(self):
        if self.page in (MORE, START) and self.at:
            return self.at.title
        return super().title()

    def page_items(self):
        if self.page == MAIN:
            return [self.game_line(self.titles[line])
                    if line in self.titles else self.option_text(line)
                    if line in self.options else line
                    for line in self.pages[MAIN]]
        if self.page == MORE and self.at:
            lines = self.more_lines(self.at)
            self.pages[MORE] = list(lines)
            return [words for words, _ in lines.values()]
        return super().page_items()

    def actions(self):
        found = {title: (lambda game=game: self.start(game))
                 for title, game in self.titles.items()}
        for game in self.games:
            for line in game.practice:
                found[f"{game.title}: {line}"] = (
                    lambda game=game, line=line: self.start(
                        game, line=line, kind=list(game.types)[-1],
                        practice=True))
        if self.at:
            found.update({line: action for line, (_, action)
                          in self.more_lines(self.at).items()})
            for kind, lines in self.at.types.items():
                for line in lines:
                    text = f"{kind}: {line}"
                    found[text[0].upper() + text[1:]] = (
                        lambda kind=kind, line=line: self.start(
                            self.at, line=line, kind=kind))
        return found

    def record_lines(self):
        """The high scores of this player in all games."""
        lines = []
        for game in self.games:
            kept = load(self.home_of(game) / "scores.json")
            lines += [f"{game.title}. {words.format(kept[name])}"
                      for name, words in game.records.items()
                      if type(kept.get(name)) in (int, float)]
        return lines or ["No high scores yet."]

    def about_games(self) -> list[str]:
        parts = []
        for start in range(0, len(self.games), 4):
            parts.append(" ".join(
                f"{game.title}: {game.about}." for game in
                self.games[start:start + 4]))
        parts.append("Missing at this table: " + ", ".join(self.missing)
                     + ". Install the table again to get them."
                     if self.missing else "No game is missing.")
        return parts

    # ---- keys ------------------------------------------------------------
    def key(self, key):
        if self.playing and self.deaf <= 0:
            if key not in shell.READER_KEYS:
                self.say(f"{self.in_use.title} is still open. Close it to "
                         "use the table.")
            return
        super().key(key)

    def menu_key(self, key):
        lines = self.pages.get(self.page, [])
        here = lines[self.choice] if self.choice < len(lines) else ""
        if self.page in (MAIN, DRILLS) and pygame.K_a <= key <= pygame.K_z:
            self.jump(chr(key))
        elif (self.page == MAIN and key == pygame.K_RIGHT and self.extended
              and here in self.titles):
            self.play("menu", "choose")
            self.open_more(self.titles[here])
        elif (self.page == MAIN and key == pygame.K_ESCAPE
              and self.waiting):
            self.ask(f"Close the table? {plural(len(self.waiting), 'game')} "
                     "set aside will end.", self.stop)
        else:
            super().menu_key(key)

    def jump(self, letter: str) -> None:
        """To the next line that starts with this letter."""
        items = self.page_items()
        for step in range(1, len(items) + 1):
            line = (self.choice + step) % len(items)
            if items[line].lower().startswith(letter):
                self.choice = line
                self.play("menu", "move")
                self.say(items[line])
                return

    def stop(self) -> None:
        self.running = False

    def menu_help(self):
        if self.page == MAIN:
            return ("Press Up or Down Arrow, or a first letter, to choose a "
                    "game. Enter plays it. " + (
                        "Right Arrow tells more about it. "
                        if self.extended else "") + "Escape closes the "
                    "table.")
        return super().menu_help()

    # ---- games start and end ---------------------------------------------
    def start(self, game: Game, **wish) -> None:
        """Start a game, or go on with the one that is set aside."""
        aside = self.aside(game)
        self.stop_sounds()
        if aside and wish:
            self.say(f"{game.title} is set aside. Go on with it, or close "
                     "it first.")
            return
        settings = {name: self.chosen[name] for name in SHARED} \
            if self.shares(game) else {}
        if aside:
            del self.waiting[self.player, game.folder]
            self.playing = aside
            aside.go_on(settings)
        else:
            wishes = {"folder": str(self.home_of(game)),
                      "settings": settings, "aside": self.extended,
                      # What a game follows if it keeps its own settings.
                      "pack": {name: self.chosen[name] for name in
                               together.plain_values()
                               if name in self.chosen},
                      "reset": together.reset_number()}
            if wish:
                wishes["start"] = wish
            try:
                self.playing = self.SEAT(game.folder, wishes)
            except OSError as error:
                self.play("menu", "trouble")
                self.say(f"{game.title} could not start. {error}")
                return
        self.in_use = game
        self.play("menu", "game_starts")
        self.say(f"Starting {game.title}." if not aside else
                 f"Going on with {game.title}.")

    def hear(self, word: tuple) -> None:
        """Something that the running game tells."""
        folder, kind = self.in_use.folder, word[0]
        if kind == "playing":
            number = 1 + max((each.get("number", 0)
                              for each in self.last.values()), default=0)
            self.last[folder] = {"line": word[1], "ended": False,
                                 "day": self.today().isoformat(),
                                 "number": number}
            self.keep()
        elif kind == "ended" and folder in self.last:
            self.last[folder]["ended"] = True
            self.keep()
        elif kind == "setting" and word[1] in SHARED:
            if word[2] in self.options[word[1]][0] and \
                    self.chosen[word[1]] != word[2]:
                self.set_option(word[1], word[2])
        elif kind == "aside":
            self.waiting[self.player, folder] = self.playing
            self.come_back("set_aside", f"{self.in_use.title} is set aside.")

    def come_back(self, sound: str, words: str = "") -> None:
        """The table is in use again."""
        self.playing = None
        self.refresh()
        self.deaf = 0.6                  # the Escape that left the game
        self.play("menu", sound)
        self.message = words
        self.say_later(0.7, f"{words} {self.NAME}. "
                       f"{self.page_items()[self.choice]}".strip())
        self.to_front()

    def to_front(self) -> None:
        from pygame.window import Window
        try:
            Window.from_display_module().focus()
        except pygame.error:
            pass                         # the player can still go there

    def let_end(self, game: Game) -> None:
        self.waiting.pop((self.player, game.folder)).close()
        self.refresh()
        self.say(f"The game of {game.title} has ended.")

    def update(self, seconds):
        super().update(seconds)
        if self.playing:
            for word in self.playing.take_words():
                self.hear(word)
        if self.playing and getattr(self.playing, "process_id", 0):
            self.lookout.step(self, self.playing, self.playing.process_id,
                              self.in_use.title, seconds)
        if self.playing and self.playing.poll() is not None:
            for word in self.playing.take_words():
                self.hear(word)
        if self.playing and self.playing.poll() is not None:
            if self.playing.poll():
                self.come_back("trouble", f"{self.in_use.title} stopped "
                               "because of a problem.")
                if self.extras:          # or else the pack asks
                    self.extras.look_again()
            else:
                self.come_back("comes_back")
        for place, seat in list(self.waiting.items()):
            if seat.poll() is not None:  # it was closed from outside
                del self.waiting[place]
                self.refresh()

    def greet(self, wait):
        super().greet(wait)
        if self.missing and self.pending:
            self.pending[-1][1] += (
                f" {plural(len(self.missing), 'game')} missing: "
                f"{', '.join(self.missing)}.")

    def click(self, position):
        if self.playing:
            return
        super().click(position)

    def draw(self):
        lines = self.pages.get(self.page, [])
        self.panel.hint = ""
        if self.page == MAIN:
            self.panel.hint = (
                "Up and Down: move   Letter: jump   Enter: play   " + (
                    "Right: more   " if self.extended and lines else "")
                + "F1: help   Esc: quit")
        super().draw()

    def learn_items(self):
        return [("A game starts", "menu", "game_starts", (), 0),
                ("You are back at the table", "menu", "comes_back", (), 0),
                ("A game is set aside", "menu", "set_aside", (), 0),
                ("Something is wrong", "menu", "trouble", (), 0),
                ("The next line of a menu", "menu", "move", (), 0),
                ("You choose a line", "menu", "choose", (), 0)]

    def run(self):
        try:
            super().run()
        finally:
            for seat in self.waiting.values():
                seat.close()


def test_games(path: str) -> bool:
    """Add a line for each game to the report of the self-test."""
    games, missing = find_games(GAMES)

    def test(game: Game) -> str:
        report = Path(folder) / f"{game.folder}.txt"
        try:
            subprocess.run([*command(game.folder), "--self-test",
                            str(report)], timeout=80)
            return report.read_text(encoding="utf-8").strip()
        except (OSError, subprocess.TimeoutExpired) as error:
            return f"FAILED {game.folder}: {error!r}"
    with tempfile.TemporaryDirectory() as folder, \
            ThreadPoolExecutor(4) as workers:
        lines = list(workers.map(test, games))
    lines += [f"FAILED {title} is missing" for title in missing]
    with open(path, "a", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")
    return any(line.startswith("FAILED") for line in lines)
