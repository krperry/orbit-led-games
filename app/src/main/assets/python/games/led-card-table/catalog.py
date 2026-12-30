"""Which games belong to the table, and which of them are here."""
import json
from dataclasses import dataclass, field
from pathlib import Path

CASINO, TRICKS, MATCHING, EASY, ALONE = (
    "casino games", "games with tricks", "matching games", "easy games",
    "games for one player")
KINDS = (CASINO, TRICKS, MATCHING, EASY, ALONE)
# Folder, title, what it is about, its kinds, and other names of its folder.
KNOWN = (
    ("led-blackjack", "Blackjack", "Get closer to 21 than the dealer",
     (CASINO,), ("led-21", "led-twenty-one", "led-pontoon")),
    ("led-bridge", "Bridge", "Bid with your partner, then take the tricks",
     (TRICKS,), ("led-contract-bridge",)),
    ("led-crazy-eights", "Crazy Eights", "Get rid of your cards first",
     (MATCHING, EASY), ("led-eights",)),
    ("led-cribbage", "Cribbage", "Count to 15, and peg to 121",
     (MATCHING,), ("led-crib",)),
    ("led-gin-rummy", "Gin Rummy", "Make sets and runs, then knock",
     (MATCHING,), ("led-gin", "led-rummy")),
    ("led-go-fish", "Go Fish", "Ask for cards and collect books",
     (MATCHING, EASY), ("led-go-draw", "led-fish")),
    ("led-hearts", "Hearts", "Take no hearts, or take them all",
     (TRICKS,), ()),
    ("led-memory-match", "Memory Match", "Find the pairs",
     (EASY, ALONE), ("led-memory", "led-concentration", "led-pairs")),
    ("led-poker", "Poker", "Draw a better hand, and bet on it",
     (CASINO,), ("led-draw-poker", "led-video-poker")),
    ("led-solitaire", "Solitaire", "Klondike, FreeCell and Spider",
     (ALONE,), ("led-patience", "led-klondike")),
    ("led-spades", "Spades", "Bid with your partner. Spades are trumps",
     (TRICKS,), ()),
    ("led-war", "War", "The higher card wins", (EASY,),
     ("led-battle",)))
DRILLS = "Practice"


@dataclass
class Game:
    """A game that is here."""
    title: str
    about: str
    path: Path
    kinds: tuple[str, ...]
    name: str = ""                       # what the game calls itself
    version: str = ""
    types: dict[str, list[str]] = field(default_factory=dict)
    practice: list[str] = field(default_factory=list)
    records: dict[str, str] = field(default_factory=dict)

    @property
    def folder(self) -> str:
        return self.path.name


def plain(name: str) -> str:
    """led-go-fish, LED_GoFish and gofish are all the same name."""
    name = name.lower().replace("_", "-")
    return name.removeprefix("led-").replace("-", "").replace(" ", "")


def is_game(path: Path) -> bool:
    return all((path / f"{name}.py").is_file()
               for name in ("main", "shell", "gamemenu", "players"))


def find_games(place: Path) -> tuple[list[Game], list[str]]:
    """The games in this folder, and the titles of those that miss."""
    try:
        here = {plain(path.name): path for path in sorted(place.iterdir())
                if path.is_dir() and is_game(path)}
    except OSError:
        here = {}
    found, missing = [], []
    for folder, title, about, kinds, others in KNOWN:
        path = next((here[plain(name)] for name in (folder, *others)
                     if plain(name) in here), None)
        if path is None:
            missing.append(title)
            continue
        game = Game(title, about, path, kinds, f"LED {title}")
        tell_more(game)
        found.append(game)
    return found, missing


def tell_more(game: Game) -> None:
    """What make_games.py wrote about the game. It works without, too."""
    try:
        facts = json.loads((game.path / "table.json").read_text("utf-8"))
        game.name, game.version = facts["name"], facts["version"]
        game.types, game.practice = facts["types"], facts["practice"]
        game.records = facts["records"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
