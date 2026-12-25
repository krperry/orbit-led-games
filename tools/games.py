"""The games of LED Games for Orbit, and which files each one needs."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORBIT = ROOT / "app/src/main/python"        # our own layer
PYTHON = ROOT / "app/src/main/assets/python"  # the games and the stubs

SHELL = ("engine.py", "shell.py", "game.py", "main.py", "sounds.py")
DUEL = (*SHELL, "bout.py", "cues.py", "duel.py")
# folder in this app: (folder of the PC game, its files)
GAMES = {
    "led-auto-race": ("led-auto-race", SHELL),
    "led-baseball": ("led-baseball", (
        "game.py", "main.py", "sounds.py", "opponent.py")),
    "led-basketball": ("led-basketball", SHELL),
    "led-bowling": ("led-bowling", (*SHELL, "pins.py")),
    "led-boxing": ("led-boxing", DUEL),
    "led-codebreaker": ("led-codebreaker", SHELL),
    "led-fencing": ("led-fencing", DUEL),
    "led-football": ("led-football", ("game.py", "main.py", "sounds.py")),
    "led-golf": ("led-golf", (*SHELL, "courses.py")),
    "led-gravity": ("led-gravity", SHELL),
    "led-hockey": ("led-hockey", SHELL),
    "led-karate": ("led-karate", DUEL),
    "led-ski-slalom": ("led-ski-slalom", SHELL),
    "led-soccer": ("led-soccer", SHELL),
    "led-space-defense": ("led-space-defense", SHELL),
    "led-street-fighting": ("led-street-fighting", SHELL),
    "led-sub-chase": ("led-sub-chase", SHELL),
    "led-tank-battle": ("led-tank-battle", SHELL),
    "led-word-arcade": ("led-word-arcade", (
        *SHELL, "words.py", "assets/words/accepted.txt",
        "assets/words/clues.txt", "assets/words/ladders.txt",
        "assets/words/targets.txt")),
    "led-wrestling": ("led-wrestling", SHELL)}

# The letters that do something in each game, for playing at random.
LETTERS = {
    "led-auto-race": "slvtkg", "led-baseball": "pppscbig",
    "led-basketball": "stcdlbgkrr", "led-bowling": "adsfgkp",
    "led-boxing": "zzxxcvsleptk",
    "led-codebreaker": "0123456701234567hfasc",
    "led-fencing": "zzxxcqwsleptk", "led-football": "chkprs",
    "led-golf": "hlcwsgdbt", "led-gravity": "asdfgmp",
    "led-hockey": "xxbbppqstgdlnk", "led-karate": "zzxxcvqeslptk",
    "led-ski-slalom": "pgslvkr", "led-soccer": "xxppstgdlk",
    "led-street-fighting": "zzxxcgdblsetk",
    "led-space-defense": "sehl", "led-sub-chase": "sahlgitppp",
    "led-tank-battle": "shlgdmkzx",
    "led-word-arcade": "abcdefghijklmnopqrstuvwxyz",
    "led-wrestling": "zxxxcccslptke"}
