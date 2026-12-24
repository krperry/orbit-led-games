"""The games of LED Games for Orbit, and which files each one needs."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORBIT = ROOT / "app/src/main/python"        # our own layer
PYTHON = ROOT / "app/src/main/assets/python"  # the games and the stubs

SHELL = ("engine.py", "shell.py", "game.py", "main.py", "sounds.py")
# folder in this app: (folder of the PC game, its files)
GAMES = {
    "led-auto-race": ("led-auto-race", SHELL),
    "led-baseball": ("led-baseball", (
        "game.py", "main.py", "sounds.py", "opponent.py")),
    "led-basketball": ("led-basketball", SHELL),
    "led-bowling": ("led-bowling", (*SHELL, "pins.py")),
    "led-codebreaker": ("led-codebreaker", SHELL),
    "led-football": ("led-football", ("game.py", "main.py", "sounds.py")),
    "led-golf": ("led-golf", (*SHELL, "courses.py")),
    "led-gravity": ("led-gravity", SHELL),
    "led-space-defense": ("led-space-defense", SHELL),
    "led-sub-chase": ("led-sub-chase", SHELL),
    "led-tank-battle": ("led-tank-battle", SHELL),
    "led-word-arcade": ("led-word-arcade", (
        *SHELL, "words.py", "assets/words/accepted.txt",
        "assets/words/clues.txt", "assets/words/ladders.txt",
        "assets/words/targets.txt"))}

# The letters that do something in each game, for playing at random.
LETTERS = {
    "led-auto-race": "slvtkg", "led-baseball": "pppscbig",
    "led-basketball": "stcdlbgkrr", "led-bowling": "adsfgkp",
    "led-codebreaker": "0123456701234567hfasc", "led-football": "chkprs",
    "led-golf": "hlcwsgdbt", "led-gravity": "asdfgmp",
    "led-space-defense": "sehl", "led-sub-chase": "sahlgitppp",
    "led-tank-battle": "shlgdmkzx",
    "led-word-arcade": "abcdefghijklmnopqrstuvwxyz"}
