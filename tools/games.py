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
# The games with a players.py, and those with cards.
PLAYS = (*SHELL, "players.py", "tablesounds.py")
HAND = (*PLAYS, "tables.py", "cards.py", "cardplay.py")
BOARD = (*PLAYS, "handheld.py", "tables.py")
SPORT = (*PLAYS, *FIRST, "plays.py", "fields.py")
TEAM = (*(file for file in SPORT if file != "tablesounds.py"),
        "fieldsounds.py", "team.py", "teamplay.py")
# The games that Card Table has. They are the same as those in the menu.
CARDS = ("led-blackjack", "led-bridge", "led-crazy-eights", "led-cribbage",
         "led-gin-rummy", "led-go-fish", "led-hearts", "led-memory-match",
         "led-poker", "led-solitaire", "led-spades", "led-war")
# In the order of the menu: the folder of a game, and its files. What is not
# here is replaced by the stubs, such as everything that draws.
GAMES = {
    "led-auto-race": (*SHELL, *BOTH),
    "led-backgammon": (*BOARD, "board.py", "drills.py"),
    "led-baseball": (
        "game.py", "main.py", "sounds.py", "opponent.py"),
    "led-basketball": (*SHELL, *FIRST),
    "led-basketball-advanced": TEAM,
    "led-blackjack": (
        *BOARD, "cards.py", "classic.py"),
    "led-bowling": (*SHELL, *BOTH, "pins.py"),
    "led-boxing": (*DUEL, *BOTH),
    "led-word-arcade": (
        *SHELL, *FIRST, "words.py", "assets/words/accepted.txt",
        "assets/words/clues.txt", "assets/words/ladders.txt",
        "assets/words/targets.txt"),
    "led-brick-bounce": (*BOARD, "classic.py", "field.py"),
    "led-bridge": (
        *HAND, "handheld.py", "bidding.py", "fidelity.py", "tricks.py"),
    "led-card-table": (
        "main.py", "shell.py", "sounds.py", "tablesounds.py", "table.py",
        "catalog.py", "seat.py"),
    "led-checkers": (
        *BOARD, "brain.py", "rules.py", "shots.py"),
    "led-chess": (
        *BOARD, "brain.py", "rules.py", "puzzles.py"),
    "led-codebreaker": (*SHELL, *BOTH),
    "led-crazy-eights": HAND,
    "led-cribbage": (
        *HAND, "handheld.py", "counting.py", "fidelity.py"),
    "led-darts": (*BOARD, "board.py", "classic.py"),
    "led-fencing": DUEL,
    "led-football": ("game.py", "main.py", "sounds.py"),
    "led-football-advanced": tuple(
        file for file in SPORT if file != "tablesounds.py"),
    "led-gin-rummy": (
        *HAND, "handheld.py", "classic.py", "melds.py"),
    "led-go-fish": (*HAND, *FIRST),
    "led-golf": (*SHELL, *BOTH, "courses.py"),
    "led-gravity": (*SHELL, *BOTH),
    "led-hearts": (*HAND, "tricks.py"),
    "led-hockey": (*SHELL, *FIRST),
    "led-karate": DUEL,
    "led-lantern": (*SHELL, "pad.py"),
    "led-maze": (*BOARD, "classic.py"),
    "led-memory-match": (
        *BOARD, "cards.py", "classic.py", "picture.py"),
    "led-merlin": (*PLAYS, *FIRST, "extended.py"),
    "led-peg-jump": (
        *(file for file in PLAYS if file != "game.py"), *FIRST, "boards.py",
        "extended.py", "solver.py"),
    "led-pinball": (*BOARD, "classic.py"),
    "led-poker": (*HAND, *FIRST, "hands.py"),
    "led-reversi": (*BOARD, "brain.py", "rules.py"),
    "led-ski-slalom": (*SHELL, *BOTH),
    "led-soccer": (*SHELL, *FIRST),
    "led-soccer-advanced": TEAM,
    "led-solitaire": (*PLAYS, "tables.py", "cards.py"),
    "led-space-defense": (*SHELL, *BOTH),
    "led-spades": (*HAND, "tricks.py"),
    "led-street-fighting": SHELL,
    "led-sub-chase": (*SHELL, *BOTH),
    "led-tank-battle": (*SHELL, *BOTH),
    "led-tennis": (*BOARD, "classic.py", "scoring.py"),
    "led-war": (*PLAYS, "tables.py", "cards.py"),
    "led-wrestling": SHELL,
}

# The letters that do something in each game, for playing at random.
LETTERS = {
    "led-backgammon": "123456123456cxpkgowbulvyn",
    "led-basketball-advanced": "ppp123stdlbcgfqv",
    "led-blackjack": "ddhhssxpbtcuavkl0123456789",
    "led-brick-bounce": "wsb", "led-bridge": "1234567cdhsnpxwmibgvtyledace",
    "led-card-table": "bcghmpsw", "led-checkers": "0123456789twlpocvunhqam",
    "led-chess": "abcdefgh12345678wlpotkmviunjq",
    "led-crazy-eights": "ddpshcdtlyn", "led-cribbage": "gg023456789jqkacdhswoitl",
    "led-darts": "0123456789sdtbwplmhc",
    "led-football-advanced": "123ppkkscdtbylfwg",
    "led-gin-rummy": "dddusckkmp0123456789thuvlo",
    "led-go-fish": "nnddxxckhtslq123", "led-hearts": "phtysla",
    "led-lantern": "fffdgleskw", "led-maze": "wtmvh",
    "led-memory-match": "wobstg", "led-merlin": "0123456789nmhclsgxepkt",
    "led-peg-jump": "abcdefghij123456789lhomtsukx",
    "led-pinball": "adzpstw123f", "led-poker": "dd123450678bbacxtvusfhl",
    "led-reversi": "abcdefgh12345678wlptuskvimoqn",
    "led-soccer-advanced": "ppphstdlbgfqv",
    "led-solitaire": "dddwfeohlsuix1234567890", "led-spades": "0123456htbyslna",
    "led-tennis": "adxzcvfrwsg", "led-war": "ajtsphoq12",
    "led-auto-race": "slvtkgdw", "led-baseball": "pppscbigt",
    "led-basketball": "stcdlbgkrrw", "led-bowling": "adsfgkpw",
    "led-boxing": "zzxxcvsleptkdg",
    "led-codebreaker": "0123456701234567hfascpr",
    "led-fencing": "zzxxcqwsleptkdg", "led-football": "chkprsf",
    "led-golf": "hlcwsgdbt", "led-gravity": "asdfgmptlw",
    "led-hockey": "xxbbppqstgdlnkcfw", "led-karate": "zzxxcvqeslptkdg",
    "led-ski-slalom": "pgslvkrdw", "led-soccer": "xxppstgdlkcbfw",
    "led-street-fighting": "zzxxcgdblsetkw",
    "led-space-defense": "sehldgw", "led-sub-chase": "sahlgitpppbfewd",
    "led-tank-battle": "shlgdmkzxef",
    "led-word-arcade": "abcdefghijklmnopqrstuvwxyz1234",
    "led-wrestling": "zxxxcccslptkedg"}
