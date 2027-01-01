"""LED Space Defense, for blind and sighted players. Run: uv run main.py"""
import pygame

import handheld
import shell
from game import (DRONE, LEVELS, METEOR, OVER, PLAY, POD, READY, REACH, Game,
                  Rules)
from gamemenu import (DRILLS, EXTENDED, HOW_EXTENDED, ORIGINAL,
                      THE_ORIGINAL, choices)
from original import (SPEED_OPTION, OriginalFirst, lessons, newer,
                      or_original)
from picture import Field
from shell import LEARN, QUIZ, VOLUMES, Shell, plural

SIDES = (-0.95, -0.5, 0.0, 0.5, 0.95)    # where each sector is heard
SECTOR_NAMES = ("far left", "left", "middle", "right", "far right")
SHIELD_KEYS = (pygame.K_LSHIFT, pygame.K_RSHIFT)

HELP = [
    "Your station has five sectors, from far left to far right. Each has its "
    "own note, low on the left and high on the right. Things come down "
    "through ten bands and ping in the note of their sector. Quicker pings "
    "mean nearer.",
    "Meteors make a rough knock and fall straight. Drones trill, and may "
    "drift to the next sector while they are far away. Stop both.",
    "Rescue pods ring two soft bells. Let them land! A pod that gets home is "
    "30 points. If you hit one, you lose 30.",
    "Left and Right Arrow move your interceptor. You hear the note of its "
    "sector. Two quick high ticks mean that a meteor or drone is straight "
    "above you and near enough.",
    "Space sends a pulse up. It gets four bands far and stops the first "
    "thing that it meets. Each pulse uses one energy, which comes back "
    "slowly.",
    "Shift or Up Arrow raises the shield for three seconds. It covers all "
    "five sectors and lets pods in. You have only a few shields, and get one "
    "more after each wave.",
    "A fast double beep warns that something is about to hit. Each hit costs "
    "one integrity. At zero the station is lost.",
    "A mission has eight waves. Between waves you rest, one hit is repaired, "
    "and nothing comes until you press Enter.",
    "S tells score and wave, E energy, shields and integrity, D what is "
    "coming and where, and Backspace or Grave, the key above Tab, the last "
    "message. Escape stops the game. F1 tells you what to do now.",
]
GUIDE = [
    "In Practice nothing can destroy the station. Start with One at a time.",
    "First find the sector. Move until the note of your interceptor is the "
    "note of the ping. Then wait for the high ticks, and press Space.",
    "With two at a time, take the one with the quicker pings first.",
    "In Pods and hazards, listen before you shoot. Soft bells: hands off. If "
    "a meteor is above a pod in the same sector, let the pod land first.",
    "In Save your energy, you have three pulses only. Do not shoot into the "
    "empty sky. If you run out, raise the shield.",
]


class App(OriginalFirst, Shell):
    NAME = "LED Space Defense"
    VERSION = "1.6.0"                    # keep the same as pyproject.toml
    CHANNELS = {
        "thing0": "Approach volume", "thing1": "Approach volume",
        "thing2": "Approach volume", "thing3": "Approach volume",
        "alarm": "Warning volume", "you": "Interceptor volume",
        "pulse": "Interceptor volume", "shield": "Interceptor volume",
        "arcade": "Result volume", "bonus": "Bonus volume",
        "cue": "Bonus volume"}
    ALWAYS = ("arcade", "bonus")   # the game sounds
    VOLUME_LINES = ("Approach volume", "Warning volume",
                    "Interceptor volume", "Result volume", "Bonus volume")
    HANDHELD = handheld.Handheld
    GAMES = {
        ORIGINAL: (THE_ORIGINAL,),
        EXTENDED: ("Mission, eight waves", "Endless watch")}
    GAME_OPTIONS = {
        ORIGINAL: [*SPEED_OPTION, *handheld.OPTIONS],
        EXTENDED: ["Level", DRILLS]}
    AGAIN = ("Start again",)
    OPTIONS = {
        **choices(GAMES), **SPEED_OPTION,
        **handheld.OPTIONS,
        "Level": (tuple(LEVELS), "standard"),
        "Approach volume": (VOLUMES, "80"),
        "Warning volume": (VOLUMES, "60"),
        "Interceptor volume": (VOLUMES, "60"),
        "Result volume": (VOLUMES, "80"),
        "Bonus volume": (VOLUMES, "40")}
    PAGES = {
        DRILLS: [
            "One at a time", "Two together", "Pods and hazards",
            "Save your energy", "Practice guide"],
        "Settings": [],
        "Help": [
            LEARN, QUIZ, "How to play", HOW_EXTENDED,
            "Full help page", "About"],
        "Game menu": ["Go on with the game", "Start again", "Settings",
                      "Help", "Leave the game"]}
    TEXTS = {
        "How to play": handheld.HELP, HOW_EXTENDED: HELP,
        "Practice guide": GUIDE,
        "About": [f"{NAME}, version {VERSION}. It plays like the Mattel "
                  "Electronics game Missile Attack of 1977, also sold as "
                  "Space Alert, made again from its manual and a video, "
                  "and has newer missions too. It is fan-made and is not "
                  "connected with its makers. The source code is at "
                  "github.com/krperry/led-space-defense."]}
    RECORDS = {**handheld.RECORDS, **{
               f"{mode} {level}": f"{words}, {level}: {{}} points"
               for mode, words in (("mission", "Mission"),
                                   ("endless", "Endless watch"))
               for level in LEVELS}}
    HINT = ("Arrows: move   Space: pulse   Shift: shield   S: score   "
            "E: energy and integrity   D: scan   F1: help")
    game: Game | None

    def __init__(self, **more):
        self.restart = (Rules(), "", "")
        self.record = ""
        super().__init__(panel=Field, **more)

    # ---- starting --------------------------------------------------------
    def newer_actions(self):
        level = self.chosen["Level"]

        def drill(words, things, live, energy=0):
            return lambda: self.start(Rules(
                "easy", 1, things, live, energy), f"{words} ")
        return {
            "Mission, eight waves": lambda: self.start(
                Rules(level), f"Mission, {level}. ", f"mission {level}"),
            "Endless watch": lambda: self.start(
                Rules(level, 0), f"Endless watch, {level}. ",
                f"endless {level}"),
            "One at a time": drill("Ten meteors, one at a time.",
                                   (METEOR,) * 10, 1),
            "Two together": drill("Meteors and drones, two at a time.",
                                   (METEOR, DRONE) * 6, 2),
            "Pods and hazards": drill(
                "Stop the meteors and drones. Let the pods land.",
                (METEOR, POD, DRONE, POD, POD, METEOR, METEOR, POD, DRONE,
                 POD), 1),
            "Save your energy": drill(
                "You have only three pulses, and they come back slowly.",
                (METEOR, DRONE, METEOR) * 4, 2, 3),
            "Start again": lambda: self.start(*self.restart)}

    @newer
    def start(self, rules, words="", record="", seed=None):
        self.restart = (rules, words, record)
        self.record = record
        self.game = Game(rules, self.rng.randrange(10 ** 9)
                         if seed is None else seed)
        self.begin(f"{words}{self.ready_text()}")

    def try_newer(self):
        self.start(Rules(), seed=1)
        self.game.go_on()
        self.game.take_events()

    # ---- keys ------------------------------------------------------------
    def key(self, key):
        """Shift is the shield, but only while a wave is on."""
        if (key in SHIELD_KEYS and self.page == "game" and self.deaf <= 0
                and self.busy()):
            if self.count_in <= 0:
                self.game_key(pygame.K_UP)
            return
        super().key(key)

    @or_original
    def game_key(self, key):
        g = self.game
        if key in (pygame.K_LEFT, pygame.K_RIGHT):
            g.move(-1 if key == pygame.K_LEFT else 1)
        elif key == pygame.K_UP:
            g.raise_shield()
        elif key == pygame.K_SPACE and g.state == PLAY:
            g.fire()
        elif key == pygame.K_RETURN and g.state == READY:
            self.be_quiet()
            g.go_on()
        elif key == pygame.K_RETURN and g.state == OVER:
            self.leave_game()
            return
        elif key in (pygame.K_s, pygame.K_e, pygame.K_h, pygame.K_d,
                     pygame.K_l):
            self.say({pygame.K_s: self.score_text,
                      pygame.K_e: self.power_text,
                      pygame.K_h: self.integrity_text,
                      pygame.K_d: self.scan_text,
                      pygame.K_l: self.scan_text}[key]())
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

    def play_at(self, group, name, sector, *details):
        """The note tells the sector. In stereo its place does so too."""
        self.play(group, name, *details,
                  side=0 if self.mono else SIDES[sector], reach=1)

    def on_wave(self, wave):
        self.play("arcade", "wave_start")
        self.message = f"Wave {wave}."

    def on_ping(self, slot, kind, sector, band):
        """Each thing has a channel of its own, so none hides another."""
        self.play_at(f"thing{slot}", "ping", sector, kind, sector,
                     band < REACH)

    def on_drifted(self, slot, before, now):
        self.play_at(f"thing{slot}", "drifted", now, before, now)

    def on_warning(self, sector):
        self.play_at("alarm", "warning", sector, sector)

    def on_moved(self, sector):
        self.play_at("you", "moved", sector, sector)

    def on_edge(self, sector):
        self.play_at("you", "edge", sector)

    def on_lined_up(self, sector):
        self.play_at("cue", "lined_up", sector)

    def on_pulse(self, sector):
        self.play_at("pulse", "beam", sector, sector)

    def on_not_ready(self):
        self.play("pulse", "not_ready")

    def on_no_energy(self):
        self.play("pulse", "no_energy")
        self.message = "No energy. It comes back slowly."

    def on_no_shield(self):
        self.play("shield", "no_energy")
        self.message = "No shield left. The next wave brings one."

    def on_energy_back(self):
        self.play("shield", "energy_back")

    def on_nothing_hit(self, sector):
        self.play_at("pulse", "nothing_hit", sector)
        self.message = "Nothing hit."

    def on_stopped(self, sector, kind, slot):
        self.channels[f"thing{slot}"].stop()
        self.play_at("arcade", "stopped", sector, kind, sector)
        self.message = f"{kind.capitalize()} stopped."

    def on_impact(self, sector, integrity):
        self.play_at("arcade", "impact", sector)
        self.message = ("The station would be hit." if
                        self.game.rules.practice else
                        f"The station is hit. Integrity {integrity}.")

    def on_absorbed(self, sector):
        self.play_at("arcade", "absorbed", sector)
        self.message = "The shield held."

    def on_pod_safe(self, sector):
        self.play_at("arcade", "pod_safe", sector)
        self.message = "A pod is home."

    def on_pod_lost(self, sector):
        self.play_at("arcade", "pod_lost", sector)
        self.message = "You hit a rescue pod."

    def on_shield_on(self):
        self.play("shield", "shield_on")
        self.message = "Shield up."

    def on_shield_off(self):
        self.play("shield", "shield_off")
        self.message = "The shield is off."

    def on_combo(self, count, bonus):
        self.play("bonus", "combo", count // 5)
        self.message = f"{count} in a row: {bonus} more points."

    def on_wave_over(self, wave, repaired):
        self.play("bonus", "wave_over")
        g = self.game
        text = (f"Wave {wave} is over. {plural(g.score, 'point')}. "
                f"Integrity {g.integrity} of {g.level.integrity}"
                f"{', one hit repaired' if repaired else ''}. "
                f"Press Enter for wave {g.wave}.")
        self.announce(0.7, text, needed=True)

    def on_game_over(self, won):
        g = self.game
        self.play("bonus", "won" if won else "wave_over"
                  if g.rules.practice else "lost")
        if g.rules.practice:
            text = (f"Practice is over. {g.stopped} stopped, "
                    f"{g.hits} got through.")
            if POD in g.rules.practice:
                text += (f" {plural(g.pods_safe, 'pod')} safe, "
                         f"{g.pods_lost} hit by you.")
        else:
            text = ("The station is saved!" if won else
                    f"The station is lost in wave {g.wave}.")
            text += (f" {plural(g.score, 'point')}. {g.stopped} stopped, "
                     f"{plural(g.pods_safe, 'pod')} safe. The longest row "
                     f"was {g.best_combo}.")
            if self.record:
                text += self.keep_record(self.record, g.score)
        self.announce(1.6, f"{text} Press Enter for the menu.", needed=True)

    # ---- words -----------------------------------------------------------
    def ready_text(self):
        g = self.game
        first = "" if self.brief or g.wave > 1 or g.rules.practice else (
            "Stop meteors and drones, and let rescue pods land. ")
        return f"{first}Press Enter to start" + (
            "." if g.rules.practice else f" wave {g.wave}.")

    def score_text(self):
        g = self.game
        of = f" of {g.rules.waves}" if g.rules.waves > 1 else ""
        wave = "" if g.rules.practice else f" Wave {g.wave}{of}."
        left = len(g.coming) + len(g.things)
        return (f"{plural(g.score, 'point')}.{wave} {left} to come. "
                f"{g.combo} in a row.")

    def energy_text(self):
        g = self.game
        shield = ("The shield is up." if g.shield else
                  f"{plural(g.shields, 'shield')}.")
        return f"Energy {g.energy} of {g.most_energy}. {shield}"

    def power_text(self):
        return f"{self.energy_text()} {self.integrity_text()}"

    def integrity_text(self):
        g = self.game
        if g.rules.practice:
            return "Nothing can harm the station in practice."
        return f"Integrity {g.integrity} of {g.level.integrity}."

    def scan_text(self):
        """All that can be seen: the nearest first."""
        g = self.game
        words = [f"{t.kind.capitalize()} {SECTOR_NAMES[t.sector]}, band "
                 f"{t.band}" for t in sorted(g.things, key=lambda t: t.left)]
        return ". ".join([*(words or ["Nothing in sight"]),
                          f"You are {SECTOR_NAMES[g.sector]}"]) + "."

    @or_original
    def go_on_text(self):
        return self.what_to_do()

    @or_original
    def score_line(self):
        g = self.game
        if g.rules.practice:
            return "Practice"
        of = f" of {g.rules.waves}" if g.rules.waves else ""
        return f"Wave {g.wave}{of}, {g.rules.level}"

    @or_original
    def prompt(self):
        return {READY: "Enter: start", OVER: "Enter: menu",
                PLAY: "Arrows: move   Space: pulse   Shift: shield"
                }[self.game.state]

    @or_original
    def what_to_do(self):
        g = self.game
        if g.state == READY:
            return ("Press Enter to start." if g.rules.practice else
                    f"Take a rest. Press Enter to start wave {g.wave}.")
        if g.state == OVER:
            return "The game is over. Press Enter for the menu."
        return ("Move with Left and Right Arrow until you are under a meteor "
                "or a drone. When you hear two high ticks, press Space. Let "
                "pods land. Shift raises the shield.")

    # ---- the sound lessons -----------------------------------------------
    @lessons
    def learn_items(self):
        """Every sound: its name, channel, maker, details and side."""
        def at(sector):
            return (0 if self.mono else SIDES[sector], 1)
        items = [(f"You move to the sector {name}", "you", "moved", (i,),
                  at(i)) for i, name in enumerate(SECTOR_NAMES)]
        items += [(f"A meteor, {name}", "thing0", "ping",
                   (METEOR, i, False), at(i))
                  for i, name in enumerate(SECTOR_NAMES)]
        return items + [
            ("A drone, in the middle", "thing1", "ping", (DRONE, 2, False),
             at(2)),
            ("A rescue pod, in the middle", "thing2", "ping",
             (POD, 2, False), at(2)),
            ("A meteor in reach, in the middle", "thing0", "ping",
             (METEOR, 2, True), at(2)),
            ("A drone drifts from left to middle", "thing1", "drifted",
             (1, 2), at(2)),
            ("A hazard in reach is above you", "cue", "lined_up", (),
             at(2)),
            ("Warning: a hit is near, on the right", "alarm", "warning",
             (3,), at(3)),
            ("Your pulse, in the middle", "pulse", "beam", (2,), at(2)),
            ("A meteor is stopped", "arcade", "stopped", (METEOR, 2), at(2)),
            ("A drone is stopped", "arcade", "stopped", (DRONE, 2), at(2)),
            ("The pulse hit nothing", "pulse", "nothing_hit", (), at(2)),
            ("The pulse or shield is not ready", "pulse", "not_ready", (),
             0),
            ("No energy or no shield left", "pulse", "no_energy", (), 0),
            ("The first energy is back", "shield", "energy_back", (), 0),
            ("The shield goes up", "shield", "shield_on", (), 0),
            ("The shield takes a hit", "arcade", "absorbed", (), at(2)),
            ("The shield goes off", "shield", "shield_off", (), 0),
            ("The station is hit", "arcade", "impact", (), at(2)),
            ("A pod is home", "arcade", "pod_safe", (), at(2)),
            ("You hit a pod", "arcade", "pod_lost", (), at(2)),
            ("You cannot go farther", "you", "edge", (), 0),
            ("Ten in a row", "bonus", "combo", (2,), 0),
            ("A wave starts", "arcade", "wave_start", (), 0),
            ("A wave is over", "bonus", "wave_over", (), 0),
            ("The station is saved", "bonus", "won", (), 0),
            ("The station is lost", "bonus", "lost", (), 0)]

    # ---- picture ---------------------------------------------------------
    @or_original
    def board_view(self):
        g = self.game
        return (g.state, g.wave, g.score, g.sector, g.integrity, g.energy,
                g.shields, bool(g.shield), g.pulse and g.pulse[0],
                bool(g.cool), g.lined_up, tuple(
                    (t.kind, t.sector, round(t.height * 8), t.near)
                    for t in g.things))

    @or_original
    def draw_board(self, surface):
        self.panel.draw(surface, self.game)


if __name__ == "__main__":
    shell.main(App)
