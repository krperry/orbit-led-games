"""The games of LED Games for Orbit, and which files each one needs."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORBIT = ROOT / "app/src/main/python"        # our own layer
PYTHON = ROOT / "app/src/main/assets/python"  # the games and the stubs

SHELL = ("engine.py", "shell.py", "game.py", "gamemenu.py", "main.py",
         "sounds.py")
DUEL = (*SHELL, "bout.py", "cues.py", "duel.py")
FIRST = ("classic.py", "handheld.py")    # the original handheld
BOTH = (*FIRST, "original.py")
# folder in this app: (folder of the PC game, its files)
GAMES = {
    "led-auto-race": ("led-auto-race", (*SHELL, *BOTH)),
    "led-baseball": ("led-baseball", (
        "game.py", "main.py", "sounds.py", "opponent.py")),
    "led-basketball": ("led-basketball", (*SHELL, *FIRST)),
    "led-bowling": ("led-bowling", (*SHELL, *BOTH, "pins.py")),
    "led-boxing": ("led-boxing", (*DUEL, *BOTH)),
    "led-word-arcade": ("led-word-arcade", (
        *SHELL, *FIRST, "words.py", "assets/words/accepted.txt",
        "assets/words/clues.txt", "assets/words/ladders.txt",
        "assets/words/targets.txt")),
    "led-codebreaker": ("led-codebreaker", (*SHELL, *BOTH)),
    "led-fencing": ("led-fencing", DUEL),
    "led-football": ("led-football", ("game.py", "main.py", "sounds.py")),
    "led-golf": ("led-golf", (*SHELL, *BOTH, "courses.py")),
    "led-gravity": ("led-gravity", (*SHELL, *BOTH)),
    "led-hockey": ("led-hockey", (*SHELL, *FIRST)),
    "led-karate": ("led-karate", DUEL),
    "led-ski-slalom": ("led-ski-slalom", (*SHELL, *BOTH)),
    "led-soccer": ("led-soccer", (*SHELL, *FIRST)),
    "led-space-defense": ("led-space-defense", (*SHELL, *BOTH)),
    "led-street-fighting": ("led-street-fighting", SHELL),
    "led-sub-chase": ("led-sub-chase", (*SHELL, *BOTH)),
    "led-tank-battle": ("led-tank-battle", (*SHELL, *BOTH)),
    "led-wrestling": ("led-wrestling", SHELL)}

# The letters that do something in each game, for playing at random.
LETTERS = {
    "led-auto-race": "slvtkgd", "led-baseball": "pppscbig",
    "led-basketball": "stcdlbgkrr", "led-bowling": "adsfgkp",
    "led-boxing": "zzxxcvsleptk",
    "led-codebreaker": "0123456701234567hfascpr",
    "led-fencing": "zzxxcqwsleptk", "led-football": "chkprs",
    "led-golf": "hlcwsgdbt", "led-gravity": "asdfgmptl",
    "led-hockey": "xxbbppqstgdlnkc", "led-karate": "zzxxcvqeslptk",
    "led-ski-slalom": "pgslvkrd", "led-soccer": "xxppstgdlkcb",
    "led-street-fighting": "zzxxcgdblsetk",
    "led-space-defense": "sehldg", "led-sub-chase": "sahlgitpppb",
    "led-tank-battle": "shlgdmkzxe",
    "led-word-arcade": "abcdefghijklmnopqrstuvwxyz1234",
    "led-wrestling": "zxxxcccslptke"}
