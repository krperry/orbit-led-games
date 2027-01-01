"""Copies the games into the app and makes their sounds.

Run from anywhere, with numpy installed and ffmpeg on the PATH:

    python tools/update_games.py C:/repos/led-games [folder ...]

    python tools/update_games.py --keep-sounds C:/repos/led-games [folder ...]

The second one is for a change that makes no new sounds, such as of the keys.

The Python files are copied without any change. Every sound comes from the
game's own sounds.py, made here at 48000 samples a second. The app only plays
them.
"""
import hashlib
import importlib
import itertools
import json
import shutil
import subprocess
import sys
import traceback
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from games import CARDS, GAMES, ORBIT, PYTHON, ROOT

RATE = 48000
ASSETS = ROOT / "app/src/main/assets"


def steps(low, high, step=1):
    """From low to high, both included."""
    return [round(low + i * step, 4)
            for i in range(round((high - low) / step) + 1)]


YES_NO = (False, True)
SIDES = steps(-1, 1, 0.05)
WHO = (0, 1)


def duel(columns, rows, points, zones=()):
    """What boxing, fencing and karate share. Windups are in windups()."""
    above = range(1 - rows, rows)
    return {
        "step": [(range(rows),)], "presence": [(above, range(3))],
        "rival_step": [(above, (-1, 0, 1))], "rival_dash": [(above,)],
        "scored": [(range(1, points + 1),)],
        "struck": [(range(1, points + 1),)], "ring_bell": [((1, 3),)],
        "rival_guard": [(("", *zones),)], "rival_zone": [(zones,)],
        "my_zone": [(zones,)]}


def field(*names):
    """What hockey and soccer share. The names have a row, of seven."""
    return {**{name: [(range(7),)] for name in names},
            "defender": [(range(3), range(-6, 7))],
            "meter": [(range(1, 11), YES_NO)]}


def team(rows, *names):
    """What the advanced basketball and soccer share. All have rows."""
    return {**{name: [(range(rows),)] for name in (
                "own_step", "flying", "loose", *names)},
            "step": [(range(rows), YES_NO)],
            "mate": [((1, 2), range(rows), YES_NO)],
            "defender": [(range(-4, 5),)], "close_one": [((-1, 0, 1),)],
            "runner": [((-1, 0, 1), YES_NO)],
            "meter": [(range(1, 11), YES_NO)], "whistle": [((1, 2, 3),)]}


MINE = [(YES_NO,)]
TEN = [(range(10),)]             # the number that was typed
BUMPS = ("blocker", "edge", "exit", "fence", "rival")
CHOICES = ("control", "resist", "release", "strong")
# Details that a player may take long to meet by chance.
DETAILS = {
    "led-backgammon": {"point": [(WHO,)], "victory": [((1, 2, 3),)],
                       "defeat": [((1, 2, 3),)]},
    "led-basketball-advanced": {
        **team(7), "buzzer": [(), ((1.6,),)], "fanfare": [((1, 2, 3),)],
        "arc": [(range(1, 6), (4,))]},
    "led-blackjack": {"typed": TEN},
    "led-brick-bounce": {
        "brick": [(range(12),)], "lands": [(range(11), YES_NO)],
        "step": [(range(11), YES_NO)], "ball": [(range(11), range(4))],
        "near": [(range(4),)]},
    "led-bridge": {"trick": MINE, "call": [(("bid", "pass", "double"),)]},
    "led-card-table": {},
    "led-checkers": {"put": MINE, "jump": [(range(1, 21), YES_NO)],
                     "square": [(range(-2, 3),)]},
    "led-chess": {"put": MINE, "take": MINE, "square": MINE},
    "led-crazy-eights": {"suit": [("SHDC",)]},
    "led-cribbage": {"peg": [(range(1, 30),)]},
    "led-darts": {
        "runs": [(range(6),)], "stops": [((-20, -10, 0, 10, 20, 50),)],
        "swing": [(range(9),)], "lift": [(range(17),)],
        "lands": [(range(4),)], "target": [(range(1, 6),)]},
    "led-football-advanced": {
        "whistle": [((1, 2),)], "step": [(range(3),)],
        "defender": [(range(1, 10),)], "beside": [(range(1, 10), YES_NO)],
        "receiver": [((-1, 0, 1),)], "flying": [(range(11),)],
        "stride": [(range(7),)], "own_step": [(range(7),)],
        "target": [(WHO, range(7), YES_NO)],
        "chaser": [(range(1, 10), (-1, 0, 1))],
        "runner": [((-1, 0, 1), YES_NO)],
        "meter": [(range(1, 11), YES_NO)]},
    "led-gin-rummy": {"picked": [(range(11),)]},
    "led-go-fish": {"trick": MINE, "book": MINE},
    "led-hearts": {"trick": MINE, "points": [(range(1, 27),)]},
    "led-lantern": {
        "voice": [(("geode", "shard", "moth", "spark"), YES_NO, range(5))],
        "warning": MINE, "broken": [(("geode", "shard", "moth"),)],
        "caught": [(range(1, 5),)], "crash": [(range(5),)]},
    "led-maze": {
        "tick_tock": [(WHO,)], "walk": MINE, "turn": MINE, "square": [(range(5),)],
        "openings": [([sides for count in range(1, 5) for sides in
                       itertools.combinations(
                           ("north", "east", "south", "west"), count)],)]},
    "led-memory-match": {"panel": [(range(8),)], "match": MINE},
    "led-merlin": {"note": [(range(11),)], "signal": [(range(5),)],
                   "turned": [(WHO,)]},
    "led-peg-jump": {},
    "led-pinball": {
        "beep": [(), ((220,),)], "shooter": [(range(4),)],
        "bumper": [(range(3), YES_NO)], "cave": MINE, "ball": [(range(9),)],
        "ready": [(("left", "right"), YES_NO)]},
    "led-poker": {"typed": TEN},
    "led-reversi": {"pressed": MINE, "square": [((-1, 0, 1),)],
                    "turn": [(range(1, 33), YES_NO)]},
    "led-soccer-advanced": {
        **team(9, "keeper"), "aim": [((3, 4, 5),)], "shot": [((3, 4, 5),)]},
    "led-solitaire": {"home": [(range(1, 14),)]},
    "led-spades": {"trick": MINE, "bid": [(range(14),)]},
    "led-tennis": {
        "racket": [(WHO,)], "point": MINE, "game_won": MINE,
        "ball": [(range(5), YES_NO)], "hit_now": [(range(5),)],
        "aim": [(range(5),)], "lane": [(range(5),)]},
    "led-war": {
        "rank": [(range(1, 15),)], "silence": [((0.05,),)],
        "war": [(range(1, 27),)], "face_down": [(range(1, 5),)],
        "captured": MINE, "big_capture": MINE},
    "led-auto-race": {
        "engine": [(steps(0, 24), (1, 2))], "lane": [(range(4),)],
        "gear": [((1, 2),)], "car": [(range(4), YES_NO, YES_NO)],
        "hazard": [(range(4), YES_NO)], "passed": [(range(4),)],
        "curve_ahead": [((-1, 1),)], "curve": [((-1, 1),)],
        "skid": [(range(4),)]},
    "led-baseball": {"runner": [(range(13), YES_NO), (range(13),)],
                     "beeps": [((1, 2, 3),)]},
    "led-basketball": {
        "arc": [(range(1, s + 1), (s,)) for s in range(1, 13)],
        "step": [(range(5),)], "dribble": [(range(5),)],
        "defender": [(range(5), range(-4, 5))], "loose": [(range(5),)],
        "meter": [(range(1, 11), YES_NO)], "points": [((1, 2, 3),)]},
    "led-bowling": {
        "stand": [(steps(-3, 3),)], "aim": [(steps(-3.6, 3.6, 0.6),)],
        "aimed": [(steps(-3.6, 3.6, 0.6),)],
        "meter": [(range(1, 11), YES_NO)], "hook": [((-1, 1),)],
        "roll": [(range(1, 13), steps(-3.9, 3.9, 0.3))]},
    "led-boxing": {**duel(7, 7, 3), "down": [(WHO,)],
                   "count": [(range(1, 11), YES_NO)]},
    "led-codebreaker": {"clue": [(range(7), range(7))]},
    "led-fencing": {
        **duel(15, 1, 1, ("lower", "middle", "upper")),
        "presence": [(range(1, 15), range(3))]},
    "led-football": {},
    "led-golf": {
        "aim": [(steps(-1, 1, 0.01),)], "club": [(range(14),)],
        "cup": [(steps(-1, 1, 0.1), range(1, 6))],
        "meter": [(range(1, 21), YES_NO)],
        "ground": [(("fairway", "rough", "sand", "water", "green",
                     "out of bounds"), SIDES)],
        "fly": [(SIDES, steps(0, 1, 0.1))], "roll": [(SIDES,)]},
    "led-gravity": {
        "select": [(range(4),)], "missed": [(range(4),)],
        "hit": [(range(4), (-1, 0, 1))], "docked": [(range(4), (-1, 0, 1))],
        "rise": [(range(4), range(4), (60,))],
        "ring": [(range(4), range(4))], "combo": [(range(1, 8),)]},
    "led-hockey": {
        **field("step", "glide", "skate", "goalie", "aim", "banked", "puck",
                "glassy", "loose"),
        "shot": [((None, *range(7)),)], "bank": [((-1, 0, 1),)]},
    "led-karate": duel(9, 5, 2, ("low", "high")),
    "led-ski-slalom": {
        "wind": [(range(17),)], "lane": [(range(5),)],
        "gate": [(range(5),), (range(5), (None, -1, 0, 1))],
        "tree": [(range(5), YES_NO)], "rough": [(range(5), YES_NO)],
        "missed": [((-1, 1),)]},
    "led-soccer": field("step", "dribble", "run", "keeper", "aim", "kick",
                        "ball", "roll", "loose"),
    "led-space-defense": {
        "ping": [(("meteor", "drone", "pod"), range(5), YES_NO)],
        "stopped": [(("meteor", "drone"), range(5))],
        "beam": [(range(5),)], "drifted": [(range(5), range(5))], "combo": [(range(1, 8),)]},
    "led-street-fighting": {
        "step": [(range(5), YES_NO)], "bump": [(BUMPS,)], "ahead": [(BUMPS,)],
        "my_windup": [(("tag", "pulse"),)], "token_here": [(range(-4, 5),)],
        "exit_here": [(range(-4, 5),)], "way_on": [((-1, 1),)],
        "fence": [(YES_NO,)], "got_token": [(range(1, 13),)],
        "rival_here": [(WHO, range(-4, 5), range(3))], "arrives": [(WHO,)],
        "rival_guard": [(WHO,)], "goes_home": [(WHO,)],
        "tagged": [((1, 2, 3),)], "drained": [(("tag", "pulse"),)]},
    "led-sub-chase": {
        "echo": [((-1, 0, 1),)], "pips": [(range(1, 6),)],
        "passive": [(range(5),)], "target": [(range(-7, 8),)],
        "aim": [(range(-2, 3),)], "sink": [(range(1, 5),)],
        "miss": [(YES_NO,)], "tag": [(YES_NO,)], "step": [(range(8),)],
        "alarm": [(range(-4, 5),)], "incoming": [(range(-4, 5),)]},
    "led-tank-battle": {
        "rival": [(range(3), range(-8, 9), YES_NO)],
        "pickup": [(range(-8, 9),)], "hazard_near": [((-1, 0, 1),)],
        "step": [(range(9),)], "flying": [(range(1, 10),)],
        "incoming": [(range(10),)]},
    "led-word-arcade": {
        "item": [("BFHIKOQRXABCDEGJLMNPSTUVWYZ"[:9],)],
        "combo": [(range(1, 6),)]},
    "led-wrestling": {
        "step": [(range(7), YES_NO)], "presence": [(range(-6, 7), YES_NO)],
        "rival_step": [(range(-6, 7), (-1, 0, 1))],
        "contest": [((None, 0, 1),)], "beat": [((None, 0, 1),)],
        "rival_choice": [(CHOICES,)], "my_choice": [(CHOICES,)],
        "swing": [(range(-3, 4), WHO)], "pushed": [(WHO,)],
        "shift": [(WHO,)], "hold": [(WHO, range(1, 5))],
        "grip": [(WHO, range(4))], "escape": [(WHO,)],
        "points": [(WHO, range(1, 5))]}}
LANES = {
    "your_lane": [(range(3),)], "your_row": [(range(7),)],
    "comes": [(range(3), range(7), YES_NO)], "gear_step": [(range(1, 5),)],
    "running": [(range(1, 5),)]}
PLACES = ("tee", "fairway", "out of bounds", "water", "sand", "green", "cup")
CHANCE = ("", "lane", "guard", "open")
# The same for the originals.
ORIGINALS = {
    "led-auto-race": LANES, "led-ski-slalom": LANES,
    "led-basketball": {"spot_step": [(range(5),)], "buzzer": [(), ((3,),)]},
    "led-bowling": {"ball_at": [(range(-3, 4), range(9))]},
    "led-boxing": {
        "my_place": [(range(9),)], "his_feet": [(CHANCE, CHANCE, YES_NO)],
        "falls": [(WHO,)], "referee_counts": [(range(1, 11),)],
        "his_punch": [((0.28, 0.14, 0.093, 0.07),)]},
    "led-golf": {
        "power_tick": [(PLACES, YES_NO, YES_NO)], "over_ground": [(PLACES,)],
        "in_trouble": [(("water", "sand", "out of bounds"),)]},
    "led-gravity": {
        **{name: [(range(3), YES_NO)] for name in ("ball_note", "ball_row")},
        **{name: [(range(3),)] for name in (
            "useless", "bounce", "lies", "coin_waits", "coin_falls")},
        "more_columns": [((2, 3),)], "fewer_columns": [((1, 2),)],
        "target_row": [(range(9),)], "craft_row": [(range(9),)],
        "craft_speed": [(range(9),)]},
    "led-hockey": {
        "spot_step": [(range(7),)],
        "sirens": [((2, 4, 7),)]},
    "led-soccer": {"spot_step": [(range(7),)], "referee": [((1, 2, 3),)]},
    "led-space-defense": {
        "guidance": [(range(3),)], "attacker": [(range(3), range(7), YES_NO)],
        "flies_by": [(range(3),)]},
    "led-sub-chase": {"ship_step": [(range(3),)],
                      "torpedo_runs": [(range(3), YES_NO)]},
    "led-tank-battle": {name: [(range(4),)] for name in (
        "tank_step", "enemy_tank", "back_home")},
    "led-word-arcade": {"item": [("1234",)]}}
# Sounds with so many details that only the ones above are made.
ONLY_LISTED = {("led-golf", name) for name in ("aim", "cup", "ground", "fly",
                                               "roll")} | {
    ("led-bowling", "roll"), ("led-gravity", "rise")}
# These can only be made at the rate of the PC, and are changed after that.
AT_44100 = {("led-soccer-advanced", "keeper"),
            ("led-soccer-advanced", "saved")}
WINDUPS = ("led-boxing", "led-fencing", "led-karate", "led-street-fighting",
           "led-wrestling")
UNUSED = ("motor", "birds", "falls", "typing", "tone",
          "envelope", "pulse", "soft", "noise", "silence", "join", "stereo",
          "mix", "bell", "slide", "fall_off", "intro_start", "intro_end",
          "gong", "blades", "struck", "height")


def baseball_pitches():
    """Every pitch at every speed, as the game makes it."""
    import game
    speeds = {0.5, 0.75, 1.0, 1.5}
    for name, pitch in game.PITCHES.items():
        for index, spot in enumerate(pitch.path):
            for pro, speed, high in itertools.product(
                    (1, 2), speeds, (0.6, 1.0, 1.5)):
                seconds = game.pitch_time(name, index, pro, speed)
                yield (index, round(seconds, 4),
                       spot in ("c2", "c3", "c4"), high)


def gravity_lanes():
    """Everything that can fall, at every speed that the game reaches."""
    import game
    rows = {max(level.fastest, round(level.row * game.FASTER ** step))
            for level in game.LEVELS.values() for step in range(60)}
    for pods in (False, True):
        kinds = ("pod",) if pods else ("round", "square", "orb")
        kept = -9
        for ticks in sorted({round(r * 1.4) for r in rows} if pods else rows):
            if ticks - kept > 2:     # a hundredth of a second is not heard
                kept = ticks
                yield from itertools.product(range(4), kinds, range(8),
                                             (ticks,))


def windups(folder):
    """{name: details}: every windup lasts as long as the real one."""
    import game
    if folder == "led-wrestling":
        return {"rival_reach": {(round(game.REACH * level.slow, 3),)
                                for level in game.LEVELS.values()}}
    street = folder == "led-street-fighting"
    sport = None if street else game.Game.SPORT
    actions = game.ACTIONS if street else sport.actions
    levels = game.LEVELS if street else game.Game.LEVELS
    times = {(action.name, round(action.windup * level.slow, 3))
             for action in actions for level in levels.values()}
    if street:
        return {"windup": {(slot, *time) for slot in WHO for time in times}}
    return {"windup": {(*time, zone) for time in times
                       for zone in ("", *sport.zones)},
            "my_windup": {(action.name,) for action in actions}}


def wanted(folder: str) -> dict:
    """{name: set of details}: what the game asks for when it is played."""
    import play
    from orbit import runner
    # Nothing hurries in the card games. The table itself only has a menu, and
    # its games are not here for certain yet.
    random_keys = 500 if folder in CARDS else 900
    seeds = 1 if folder == "led-card-table" else 4
    found: dict[str, set] = {}
    runner.collecting = True
    for seed in range(seeds):
        player = play.Player(folder, bool(seed % 2), seed)
        games = getattr(player.app, "GAMES", {"": ()})
        for kind in games:
            if kind:
                player.app.leave_game() if player.app.game else None
                player.pick(kind=kind)
            if folder != "led-card-table":
                player.wander(random_keys // len(games) + 200)
        waves = sys.modules["waves"]
        for kind in games:                       # each sound of the list
            if kind:
                player.pick(kind=kind)
            for item in player.app.learn_items():
                if folder != "led-football":
                    player.app.play_item(item)
        for name, details in waves.wanted:
            found.setdefault(name, set()).add(details)
        freeze = waves.freeze
    from waves import ROWS
    names = [name for name, thing in vars(sys.modules["sounds"]).items()
             if callable(thing) and not name.startswith("_")
             and runner.is_sound(folder, name) and name not in ROWS]
    runner.collecting = False
    for name in names:
        if name not in UNUSED:
            found.setdefault(name, set())
    if folder == "led-football":
        found["defender"] = {(float(d),) for d in range(9)}
    if folder == "led-baseball":
        found["ball"] |= set(map(freeze, baseball_pitches()))
    if folder == "led-gravity":
        found["lane"] = set(map(freeze, gravity_lanes()))
    if folder in WINDUPS:
        for name, details in windups(folder).items():
            found.setdefault(name, set()).update(map(freeze, details))
    for name, groups in DETAILS[folder].items():
        listed = {freeze(details) for group in groups
                  for details in itertools.product(*group)}
        found[name] = listed if (folder, name) in ONLY_LISTED else (
            found.get(name, set()) | listed)
    for name, groups in ORIGINALS.get(folder, {}).items():
        found.setdefault(name, set()).update(
            freeze(details) for group in groups
            for details in itertools.product(*group))
    if folder == "led-bowling":
        import classic
        found["rising_tone"] = {freeze((round(classic.LAST * seconds, 2),))
                                for seconds in classic.SPEEDS}
    for name in ("move", "choose", "not_now", "count_in"):
        found.setdefault(name, set())
    found["count_in"] |= {(), (0.0,), (1.0,)}
    if folder != "led-baseball" and folder != "led-football":
        found |= {"tick_low": {()}, "tick_high": {()}, "tick_gap": {()}}
    return found


def real(details):
    """2.0 back to 2, for the makers that index with it."""
    return [int(d) if isinstance(d, float) and d.is_integer() else d
            for d in details]


def render(folder: str, source: Path, found: dict) -> tuple[list, bytes]:
    """Make each sound with the game's own code. (the list, the samples)"""
    from orbit import runner
    for name in ("numpy", *runner.modules_of(str(PYTHON))):
        sys.modules.pop(name, None)
    sys.path[:] = [str(source)] + [
        p for p in sys.path if not p.startswith((str(PYTHON), str(ORBIT)))]
    import numpy as np
    if (source / "waves.py").is_file():
        waves = importlib.import_module("waves")
        waves.RATE = RATE
    sounds = importlib.import_module("sounds")
    sounds.RATE = RATE
    if not (source / "waves.py").is_file():
        waves = sounds
    extra = {"tick_low": lambda: waves.join(
                 waves.pulse(260, 0.018, 0.45, 0.3), waves.silence(0.022)),
             "tick_high": lambda: waves.join(
                 waves.pulse(1900, 0.018, 0.45, 0.3), waves.silence(0.022)),
             "tick_gap": lambda: waves.silence(0.025)}
    listing, blocks, places, at = [], [], {}, 0
    skipped = []
    for name in sorted(found):
        maker = extra.get(name) or getattr(sounds, name, None) or getattr(
            waves, name, None)
        if maker is None:
            continue
        for details in sorted(found[name], key=str) or [()]:
            other = (folder, name) in AT_44100
            waves.RATE = 44100 if other else RATE
            try:
                wave = maker(*real(details))
                if other:
                    count = round(len(wave) * RATE / 44100)
                    wave = np.interp(np.arange(count) * 44100 / RATE,
                                     np.arange(len(wave)), wave)
            except (TypeError, ValueError) as error:
                if details or "argument" not in str(
                        error) and "array" not in str(error):
                    raise
                skipped.append(name)
                continue             # it needs details, and never got none
            data = (np.clip(wave, -1, 1) * 32000).astype("<i2").tobytes()
            key = hashlib.sha256(data + bytes([wave.ndim])).digest()
            if key not in places:
                places[key] = at, wave.size, wave.ndim
                blocks.append(data)
                at += wave.size
            listing.append([name, details, *places[key]])
    if skipped:                          # does the game really not use them?
        print(f"{folder}: not made: {', '.join(skipped)}", flush=True)
    return listing, b"".join(blocks)


def pack(samples: bytes) -> bytes:
    """Smaller, for the app. SoundBank.kt does the opposite.

    Tones change slowly, so the change of the change of each sample is near
    zero. All the low bytes go first and then all the high bytes.
    """
    import numpy as np
    wave = np.frombuffer(samples, "<i2")
    for _ in range(2):
        wave = np.diff(wave, prepend=np.int16(0)).astype("<i2")
    return zlib.compress(
        wave.view(np.uint8).reshape(-1, 2).T.tobytes(), 9)


def copy(folder: str, top: str, keep_sounds: bool = False) -> None:
    source = Path(top) / folder
    target = PYTHON / "games" / folder
    for file in GAMES[folder]:
        (target / file).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / file, target / file)
    if folder in CARDS:                  # what Card Table wants to know
        shutil.copyfile(source.parent / "led-card-table/games" / folder
                        / "table.json", target / "table.json")
    if not keep_sounds:
        (target / "sounds.json").unlink(missing_ok=True)


def update(folder: str, top: str) -> str:
    source, target = Path(top) / folder, PYTHON / "games" / folder
    listing, samples = render(folder, source, wanted(folder))
    lines = ",\n".join(json.dumps(line, separators=(",", ":"))
                       for line in listing)
    (target / "sounds.json").write_text(f"[\n{lines}\n]\n", "utf-8",
                                        newline="\n")
    for kind in ("sounds", "welcome"):
        (ASSETS / kind).mkdir(parents=True, exist_ok=True)
    (ASSETS / "sounds" / f"{folder}.bin").write_bytes(pack(samples))
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i",
         str(source / "assets/welcome.wav"), "-c:a", "libvorbis", "-q:a",
         "5", "-map_metadata", "-1", str(ASSETS / "welcome" / f"{folder}.ogg")],
        check=True)
    return (f"{folder}: {len(listing)} sounds, "
            f"{len(samples) / 2 / RATE:.0f} seconds")


if __name__ == "__main__":
    keep = "--keep-sounds" in sys.argv
    if keep:
        sys.argv.remove("--keep-sounds")
    chosen = sys.argv[2:] or list(GAMES)
    for each in chosen:
        copy(each, sys.argv[1], keep)
    if keep:
        sys.exit()
    with ProcessPoolExecutor(10, max_tasks_per_child=1) as pool:
        works = {each: pool.submit(update, each, sys.argv[1])
                 for each in chosen}
        failed = []
        for each, work in works.items():
            try:
                print(work.result(), flush=True)
            except Exception as error:   # the other games go on
                failed.append(each)
                print(f"{each}: FAILED", flush=True)
                traceback.print_exception(error)
    if failed:
        sys.exit("Not updated: " + ", ".join(failed))
