"""LED Gravity, for blind and sighted players. Run: uv run main.py"""
import pygame

import classic
import handheld
import shell
from game import (DOCK, LEVELS, MODES, OVER, PLAY, POD, READY, RELAY, ROUND,
                  SORT, Game, Rules)
from gamemenu import DRILLS, EXTENDED, HOW_EXTENDED, ORIGINAL, choices
from original import (SPEED_OPTION, OriginalFirst, lessons, newer,
                      or_original)
from picture import Tracks
from shell import LEARN, QUIZ, VOLUMES, Shell, plural

SIDES = (-0.9, -0.3, 0.3, 0.9)           # where each track is heard
KEYS = "ASDF"
TRACK_KEYS = {pygame.K_a: 0, pygame.K_s: 1, pygame.K_d: 2, pygame.K_f: 3}
DELAYS = ("none", "50", "100", "150", "200", "250", "300")

HELP = [
    "There are four tracks. Their keys are A, S, D and F, from left to right. "
    "Each track has its own note, low on the left and high on the right.",
    "Things fall down eight rows in a steady beat. Near the bottom the beat "
    "gets quicker: one, one, one-two, one-two, one-two-three, NOW. Press on "
    "the now. A little before or after is fine too.",
    "Cell sorter: cells fall. A round cell has a round tone and goes left. A "
    "square cell has a buzzing tone and goes right. Choose its track with A, "
    "S, D or F, then press Left or Right Arrow when it is at the bottom.",
    "Bounce relay: orbs fall, and the key of the track throws them up again. "
    "You hear where the orb goes. In standard and hard, more orbs join in.",
    "Docking rings: a pod comes down, and a ring moves along the bottom. "
    "Move the pod with Left and Right Arrow, or with A, S, D and F. A quick "
    "double tick means that it is above the ring. At the bottom, press Space "
    "while it is above the ring.",
    "A key that comes too early locks that track for a third of a second and "
    "ends your row. Five misses end the game.",
    "A catch is 10 points, or 15 exactly on the beat. A pod is 20 or 30. "
    "Every fifth catch in a row gives a bonus. After every 8 catches it gets "
    "faster.",
    "G tells the score and the misses, W what is falling and where, and "
    "Backspace or Grave, the key above Tab, the last message. Escape stops "
    "the game. F1 tells you what to do now.",
]
GUIDE = [
    "Practice is slow, has no limit of misses, and ends after 12 things. "
    "Begin with Relay, one track. You need one key only: A.",
    "Do not wait for the last beat and then press. Feel the rhythm, and "
    "press with it.",
    "After a catch, a bright chord means exactly on the beat. If the second "
    "note is higher, you were a little early. If it is lower, a little late.",
    "If you always seem late, your headphones may add a delay. Wireless ones "
    "often do. Set it under Sound delay in Settings.",
    "Then take two tracks, A and F, and then all four. In the sorter, put "
    "your left hand on A, S, D and F, and your right hand on the arrows.",
    "For the docking rings, start with the ring at rest. Then listen to the "
    "moving ring: a slide up means it went right, and down means left.",
]


class App(OriginalFirst, Shell):
    NAME = "LED Gravity"
    VERSION = "1.6.0"                    # keep the same as pyproject.toml
    CHANNELS = {
        "ticking": "Result volume",
        "track0": "Track volume", "track1": "Track volume",
        "track2": "Track volume", "track3": "Track volume",
        "ring": "Ring volume", "keys": "Key volume",
        "arcade": "Result volume", "bonus": "Bonus volume",
        "cue": "Bonus volume"}
    ALWAYS = ("arcade", "ticking", "bonus")   # the game sounds
    VOLUME_LINES = ("Track volume", "Ring volume", "Key volume",
                    "Result volume", "Bonus volume")
    HANDHELD = handheld.Handheld
    GAMES = {
        ORIGINAL: tuple(classic.MODES),
        EXTENDED: tuple(MODES)}
    GAME_OPTIONS = {
        ORIGINAL: [*SPEED_OPTION, *handheld.OPTIONS],
        EXTENDED: ["Level", DRILLS]}
    AGAIN = ("Start again",)
    OPTIONS = {
        **choices(GAMES), **SPEED_OPTION,
        **handheld.OPTIONS,
        "Level": (tuple(LEVELS), "standard"),
        "Sound delay": (DELAYS, "none"),
        "Track volume": (VOLUMES, "80"),
        "Ring volume": (VOLUMES, "60"),
        "Key volume": (VOLUMES, "60"),
        "Result volume": (VOLUMES, "80"),
        "Bonus volume": (VOLUMES, "40")}
    PAGES = {
        DRILLS: [
            "Relay, one track", "Relay, two tracks", "Relay, four tracks",
            "Sorter, one track", "Sorter, two tracks",
            "Sorter, four tracks", "Docking, ring at rest",
            "Docking, moving ring", "Practice guide"],
        "Settings": ["Sound delay"],
        "Help": [
            LEARN, QUIZ, "How to play", HOW_EXTENDED,
            "Full help page", "About"],
        "Game menu": ["Go on with the game", "Start again", "Settings",
                      "Help", "Leave the game"]}
    TEXTS = {
        "How to play": handheld.HELP, HOW_EXTENDED: HELP,
        "Practice guide": GUIDE,
        "About": [f"{NAME}, version {VERSION}. It plays like Mattel "
                  "Electronics Gravity of 1980, made again from its "
                  "manual and a video, and has newer games too. It is "
                  "fan-made and is not connected with its makers. The "
                  "source code is at github.com/krperry/led-gravity."]}
    RECORDS = {**handheld.RECORDS, **{
               f"{mode} {level}": f"{mode}, {level}: {{}} points"
               for mode in MODES for level in LEVELS}}
    HINT = ("A S D F: tracks   Arrows   Space: dock   G: score   "
            "W: places   F1: help")
    game: Game | None

    def __init__(self, **more):
        self.restart = (Rules(), "", "")
        self.record = ""
        super().__init__(panel=Tracks, **more)

    # ---- starting --------------------------------------------------------
    def newer_actions(self):
        level = self.chosen["Level"]

        def drill(mode, tracks, words, **more):
            return lambda: self.start(Rules(
                mode, "easy", 0, tracks, 12, **more), words)
        one, two, four = (0,), (0, 3), (0, 1, 2, 3)
        games = {mode: lambda mode=mode: self.start(
            Rules(mode, level), f"{mode}, {level}. ", f"{mode} {level}")
            for mode in MODES}
        return {
            **games,
            "Relay, one track": drill(RELAY, one, "Relay with the key A. "),
            "Relay, two tracks": drill(RELAY, two,
                                       "Relay with the keys A and F. "),
            "Relay, four tracks": drill(RELAY, four,
                                        "Relay with A, S, D and F. "),
            "Sorter, one track": drill(
                SORT, one, "All cells come on track A. It is chosen. "),
            "Sorter, two tracks": drill(SORT, two,
                                        "Cells come on A and F. "),
            "Sorter, four tracks": drill(SORT, four,
                                         "Cells come on A, S, D and F. "),
            "Docking, ring at rest": drill(
                DOCK, four, "The ring rests on track F. ", ring_rests=True),
            "Docking, moving ring": drill(DOCK, four, "The ring moves. "),
            "Start again": lambda: self.start(*self.restart)}

    @newer
    def start(self, rules, words="", record="", seed=None):
        self.restart = (rules, words, record)
        self.record = record
        self.game = Game(rules, self.rng.randrange(10 ** 9)
                         if seed is None else seed, self.delay)
        self.begin(f"{words}{self.ready_text()}")

    def try_newer(self):
        self.start(Rules(), seed=1)
        self.game.go_on()
        self.game.take_events()

    # ---- keys ------------------------------------------------------------
    @or_original
    def game_key(self, key):
        g = self.game
        if key in TRACK_KEYS:
            if TRACK_KEYS[key] in g.rules.tracks:
                g.select(TRACK_KEYS[key])
            else:
                self.play("keys", "edge")
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            g.side(-1 if key == pygame.K_LEFT else 1)
        elif key == pygame.K_SPACE and g.state == PLAY:
            g.release()
        elif key in (pygame.K_RETURN, pygame.K_SPACE) and g.state == READY:
            self.be_quiet()
            g.late = round(self.delay * 100)
            g.go_on()
        elif key == pygame.K_RETURN and g.state == OVER:
            self.leave_game()
            return
        elif key == pygame.K_g:
            self.say(f"{self.score_text()} {self.miss_text()}")
        elif key == pygame.K_m:
            self.say(self.miss_text())
        elif key in (pygame.K_w, pygame.K_p):
            self.say(self.place_text())
        self.show_events()

    # ---- time ------------------------------------------------------------
    @or_original
    def busy(self):
        return self.game is not None and self.game.state == PLAY

    @or_original
    def advance(self, seconds):
        self.game.update(seconds)
        self.show_events()

    # ---- what happened ---------------------------------------------------
    @or_original
    def show_events(self):
        for kind, *details in self.game.take_events() if self.game else ():
            getattr(self, "on_" + kind.replace(" ", "_"))(*details)

    def play_at(self, group, name, track, *details):
        """The note tells the track. In stereo its place does so too."""
        self.play(group, name, *details,
                  side=0 if self.mono else SIDES[track], reach=1)

    def on_started(self):
        self.play("arcade", "start")
        self.message = self.prompt()

    def on_row(self, track, kind, row, ticks):
        """Each track has a channel of its own, so none hides another."""
        self.play_at(f"track{track}", "lane", track, track, kind, row, ticks)

    def on_selected(self, track):
        self.play_at("keys", "select", track, track)

    def on_steered(self, track):
        self.play_at("keys", "select", track, track)

    def on_edge(self, track):
        self.play_at("keys", "edge", track)

    def on_hit(self, track, timing, way):
        g = self.game
        self.channels[f"track{track}"].stop()
        name = "docked" if g.rules.mode == DOCK else "hit"
        self.play_at("arcade", name, track, track, timing)
        when = {0: "exactly on the beat", -1: "a little early",
                1: "a little late"}[timing]
        self.message = f"Caught, {when}."

    def on_bounced(self, start, end, ticks):
        self.play_at(f"track{end}", "rise", end, start, end, ticks)

    def on_combo(self, count, bonus):
        self.play("bonus", "combo", count // 5)
        self.message = f"{count} in a row: {bonus} more points."

    def on_faster(self, speed):
        self.play("bonus", "faster")
        self.message = f"Speed {speed}."

    def on_early(self, track):
        self.play_at("arcade", "early", track)
        self.message = "Too early."

    def on_locked(self, track):
        self.play_at("keys", "edge", track)

    def on_late(self, track):
        self.play_at("arcade", "late", track)
        self.message = "Too late."

    def on_empty(self, track):
        self.play_at("keys", "empty", track)
        self.message = f"Nothing falls on {KEYS[track]}."

    def on_bump(self, track):
        self.play_at("arcade", "bump", track)
        self.message = "Not above the ring."

    def on_miss(self, why, track, count):
        self.channels[f"track{track}"].stop()
        if why == "wrong bin":
            self.play_at("arcade", "wrong_bin", track)
        else:
            self.play_at("arcade", "missed", track, track)
        most = self.game.rules.misses
        self.message = ("The wrong bin." if why == "wrong bin"
                        else "Missed.") + (
                            f" {count} of {most}." if most else "")

    def on_ring(self, before, now):
        self.play_at("ring", "ring", now, before, now)

    def on_aligned(self, track):
        self.play_at("cue", "aligned", track)

    def on_game_over(self):
        g = self.game
        self.play("bonus", "over")
        if g.rules.count:
            text = (f"Practice is over. {g.hits} of {g.rules.count} caught, "
                    f"{g.perfects} exactly on the beat.")
        else:
            text = (f"Game over. {plural(g.score, 'point')}. "
                    f"{g.hits} caught, {g.perfects} exactly on the beat. The "
                    f"longest row was {g.best_combo}.")
            if self.record:
                text += self.keep_record(self.record, g.score)
        self.announce(1.4, f"{text} Press Enter for the menu.", needed=True)

    # ---- words -----------------------------------------------------------
    def ready_text(self):
        g = self.game
        text = {
            SORT: "Round cells go left, square ones right.",
            RELAY: "Throw each orb up again with the key of its track.",
            DOCK: "Bring each pod above the ring, and press Space at the "
                  "bottom."}[g.rules.mode]
        return ("" if self.brief else f"{text} ") + "Press Enter to start."

    def score_text(self):
        g = self.game
        return (f"{plural(g.score, 'point')}. {g.combo} in a row. "
                f"Speed {g.speed}.")

    def miss_text(self):
        g = self.game
        if not g.rules.misses:
            return f"{g.misses} missed. No limit."
        return f"{g.misses} of {g.rules.misses} misses."

    def place_text(self):
        """All that can be seen: what falls, on which track and row."""
        g = self.game
        names = {ROUND: "Round", "square": "Square", "orb": "Orb",
                 POD: "Pod"}
        words = []
        for thing in sorted(g.things, key=lambda t: -t.off()):
            row = max(0, min(7, round(thing.height)))
            where = ("going up to" if thing.age < 0 else "on")
            words.append(f"{names[thing.kind]} {where} {KEYS[thing.track]}"
                         + ("" if thing.age < 0 else f", row {row}"))
        if g.rules.mode == DOCK:
            words.append(f"Ring on {KEYS[g.ring]}")
        if g.rules.mode == SORT:
            words.append(f"Your gate is {KEYS[g.selected]}")
        return ". ".join(words or ["Nothing falls now"]) + "."

    @or_original
    def go_on_text(self):
        return self.what_to_do()

    @or_original
    def score_line(self):
        g = self.game
        level = "practice" if g.rules.count else g.rules.level
        return f"{g.rules.mode}, {level}"

    @or_original
    def prompt(self):
        g = self.game
        if g.state != PLAY:
            return {READY: "Enter: start", OVER: "Enter: menu"}[g.state]
        return {SORT: "A S D F: track   Left: round   Right: square",
                RELAY: "A S D F: throw the orb up",
                DOCK: "Left, Right: pod   Space: dock"}[g.rules.mode]

    @or_original
    def what_to_do(self):
        g = self.game
        if g.state == READY:
            return "Press Enter to start."
        if g.state == OVER:
            return "The game is over. Press Enter for the menu."
        return {
            SORT: "Choose the track of a cell with A, S, D or F. When it is "
                  "at the bottom, press Left Arrow for a round one, or Right "
                  "Arrow for a buzzing square one.",
            RELAY: "When an orb is at the bottom, press the key of its "
                   "track: A, S, D or F.",
            DOCK: "Move the pod above the ring with Left and Right Arrow. "
                  "When it is at the bottom, press Space."}[g.rules.mode]

    # ---- the sound lessons -----------------------------------------------
    @lessons
    def learn_items(self):
        """Every sound: its name, channel, maker, details and side."""
        def at(track):
            return (0 if self.mono else SIDES[track], 1)
        names = ("A, far left", "S, left", "D, right", "F, far right")
        items = [(f"Something round on track {name}", f"track{i}", "lane",
                  (i, "round", 5, 45), at(i)) for i, name in enumerate(names)]
        items += [
            (text, "track1", "lane", (1, kind, 5, 45), at(1))
            for text, kind in (("A square cell on S", "square"),
                               ("An orb on S", "orb"), ("A pod on S", "pod"))]
        items += [
            (text, "track1", "lane", (1, "round", row, 45), at(1))
            for text, row in (("Getting near, two beats", 2),
                              ("Almost there, three beats", 1),
                              ("Now! Press on this beat", 0))]
        items += [
            ("You choose track D", "keys", "select", (2,), at(2)),
            ("Caught exactly on the beat", "arcade", "hit", (1, 0), at(1)),
            ("Caught a little early", "arcade", "hit", (1, -1), at(1)),
            ("Caught a little late", "arcade", "hit", (1, 1), at(1)),
            ("Too early, and the track is locked", "arcade", "early", (),
             at(1)),
            ("Too late", "arcade", "late", (), at(1)),
            ("Nothing to catch there", "keys", "empty", (), at(1)),
            ("Missed, it fell through", "arcade", "missed", (1,), at(1)),
            ("The wrong bin", "arcade", "wrong_bin", (), at(1)),
            ("An orb goes up from A to F", "track3", "rise", (0, 3, 60),
             at(3)),
            ("The ring moves right, to D", "ring", "ring", (1, 2), at(2)),
            ("The ring moves left, to S", "ring", "ring", (2, 1), at(1)),
            ("The pod is above the ring", "cue", "aligned", (), at(1)),
            ("The pod is docked", "arcade", "docked", (1, 0), at(1)),
            ("The pod bumps against the ring", "arcade", "bump", (), at(1)),
            ("You cannot go there", "keys", "edge", (), 0),
            ("Ten in a row", "bonus", "combo", (2,), 0),
            ("It gets faster", "bonus", "faster", (), 0),
            ("The game starts", "arcade", "start", (), 0),
            ("The game is over", "bonus", "over", (), 0)]
        return items

    # ---- picture ---------------------------------------------------------
    @or_original
    def board_view(self):
        g = self.game
        return (g.state, g.score, g.combo, g.misses, g.done, g.selected,
                g.ring, g.ring_before, tuple(
                    (t.kind, t.track, round(t.height * 8))
                    for t in g.things))

    @or_original
    def draw_board(self, surface):
        self.panel.draw(surface, self.game)


if __name__ == "__main__":
    shell.main(App)
