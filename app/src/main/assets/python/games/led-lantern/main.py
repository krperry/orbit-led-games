"""LED Lantern, for blind and sighted players. Run: uv run main.py"""
import math

import pygame

import shell
from game import (BRAKE, FIRE, FULL_HULL, GEODE, LEFT, LEVELS, LIVE, MOTH,
                  OVER, READY, RIGHT, SET, SHARD, SPARK, THRUST, TRACK, Game,
                  Rules)
from gamemenu import DRILLS, EXTENDED, GameMenu, choices
from gamepad import CONTROLLERS, SWITCH
from pad import Pads
from picture import Field
from shell import LEARN, QUIZ, VOLUMES, Shell, plural
from sounds import NEAREST

HOLD = {pygame.K_LEFT: LEFT, pygame.K_RIGHT: RIGHT, pygame.K_UP: THRUST,
        pygame.K_DOWN: BRAKE, pygame.K_SPACE: FIRE, pygame.K_f: TRACK}
AGAIN, TWO = "Start this game again", "Two players, one after the other"
SIDE = 6                             # steps from the middle to one side
HEARD = 4                            # only the nearest few make a sound

HELP = [
    "You fly the Lantern, a small salvage tug in a dark field of drifting "
    "things. Shoot everything in a sector to clear it. Then comes the next "
    "one, with more to do.",
    "Press the Space bar to start a sector. Left and Right Arrow turn you. "
    "Up Arrow pushes you the way you face, and you keep drifting. Down Arrow "
    "brakes.",
    "The Space bar shoots straight ahead. Hold it to go on shooting. A shot "
    "flies for less than a second.",
    "All sound is heard from the pilot's seat. The left ear is your left, "
    "and the right ear is your right. Bright sounds are ahead of you. Dull, "
    "low sounds are behind you.",
    "Louder and faster means closer. Only the four nearest things sound, and "
    "they take turns.",
    "Fast high ticks mean that a shot would hit now. Shoot!",
    "Hold F to turn toward the nearest target by itself. Then wait for the "
    "ticks.",
    "A buzzing double beep means that something is about to hit you. Shoot "
    "it, or push away. If the beep is dull, it comes from behind.",
    "Geodes hum low. Each breaks into two shards. Shards are short, high and "
    "quick. Some leave a spark.",
    "Sparks ring like small bells. Fly into them, and they mend your hull. "
    "They fade after 20 seconds.",
    "Moths buzz, and come to your light. Shoot them, or outrun them. You "
    "hear three rising buzzes when one arrives.",
    "Your hull has 4 parts. A crash takes one, and afterward you hear one "
    "low note for each that is left. Then nothing can hit you for 3 seconds. "
    "With only one part left, you hear your heart.",
    "The field wraps around. If you fly out at one edge, you come back at "
    "the other.",
    "While you turn, you hear a click for each hour of a clock.",
    "To ask: D for what is near, G for sparks, W for how you fly, E for the "
    "hull, S for the score, and K for numbers. Places are told like a clock: "
    "12 o'clock is ahead, and 3 is to your right.",
    "Points: a geode 10, a shard 25, a moth 60, and a spark 5. A clear "
    "sector gives 50, times its number.",
    "If you play by sight, you can turn off Sounds for blind players in "
    "Settings. Then you hear only the game sounds: the bells, and what "
    "breaks, crashes or is caught. Nothing is spoken during a game. Game "
    "sounds, also in Settings, turns those off too.",
    "Difficulty is in Options. It changes how fast everything drifts, and "
    "how exactly you must aim.",
    "A game controller works too. The left stick turns, the right trigger "
    "pushes, and the left trigger brakes. A shoots, X turns to the nearest "
    "target, Y tells what is near, Back tells the score, and Start opens the "
    "game menu.",
    "Backspace or Grave, the key above Tab, says the last message again. "
    "Escape stops the game. F1 tells you what to do now.",
]
GUIDE = [
    "Start with Learn the sounds. Know the geode ahead and behind, and the "
    "ticks.",
    "Aiming: one geode that stands still. Turn until you hear the fast "
    "ticks, and shoot. Short taps turn you a little.",
    "Catching sparks: turn to the bells until they are bright and in the "
    "middle, or hold F. Then push with Up Arrow. Nothing can hurt you.",
    "Dodging: a geode comes straight at you, and you cannot shoot. When you "
    "hear the double beep, push to one side. If it is right ahead of you or "
    "right behind you, turn first.",
    "Moths: they come one at a time. Turn to the buzz, and shoot when you "
    "hear the ticks.",
    "Practice goes on until you leave it. Your hull cannot break. S tells "
    "how you do.",
]


class App(GameMenu, Shell):
    NAME, VERSION = "LED Lantern", "1.2.0"
    CHANNELS = {
        "around": "Drifting things volume", "aim": "Aiming volume",
        "warning": "Warning volume", "ship": "Ship volume",
        "engine": "Engine volume", "result": "Result volume",
        "heart": "Hull volume", "arcade": "Bell volume"}
    GAMES = {EXTENDED: ("Endless drift", "Eight sectors", TWO)}
    GAME_OPTIONS = {EXTENDED: ["Difficulty", DRILLS]}
    OPTIONS = {
        **choices(GAMES),
        "Difficulty": (tuple(LEVELS), "standard"),
        "Drifting things volume": (VOLUMES, "100"),
        "Aiming volume": (VOLUMES, "80"),
        "Warning volume": (VOLUMES, "100"),
        "Ship volume": (VOLUMES, "60"),
        "Engine volume": (VOLUMES, "60"),
        "Result volume": (VOLUMES, "80"),
        "Hull volume": (VOLUMES, "80"),
        "Bell volume": (VOLUMES, "80")}
    ALWAYS = ("arcade", "result")
    PAGES = {
        DRILLS: ["Aiming", "Catching sparks", "Dodging", "Moths",
                 "Practice guide"],
        "Help": [LEARN, QUIZ, "How to play", "Full help page", "About"],
        "Game menu": ["Go on with the game", AGAIN, "Settings", "Help",
                      "Leave the game"]}
    VOLUME_LINES = tuple(CHANNELS.values())
    TEXTS = {
        "How to play": HELP, "Practice guide": GUIDE,
        "About": [f"{NAME}, version {VERSION}. A new game in the style of "
                  "old LED handhelds, made from Ken Perry's game Lantern "
                  "Drift. It is not a copy of any handheld, and is not "
                  "connected with any maker. The source code is at "
                  "github.com/krperry/led-lantern."]}
    RECORDS = {
        f"{name} {level}": f"Best {words}, {level}: {{}} points"
        for name, words in (("endless", "endless drift"),
                            ("eight", "flight through eight sectors"))
        for level in LEVELS}
    HINT = ("Left, Right: turn   Up: push   Down: brake   Space: shoot   "
            "F: face a target   D: what is near   F1: help")

    def __init__(self, **more):
        self.now = 0.0                   # seconds of play, for the sounds
        self.heard: dict[int, float] = {}    # when each thing last sounded
        self.quiet = self.aim = self.warn = self.beat = 0.0
        self.turns: list | None = None   # scores, when two take turns
        self.record = ""
        self.restart = (None, "", "", None)
        super().__init__(panel=Field, **more)
        self.pads = Pads()

    # ---- starting --------------------------------------------------------
    def start(self, rules, words="", record="", turns=None, seed=None):
        self.restart = rules, words, record, turns
        self.record = record and f"{record} {rules.level}"
        if seed is None:
            seed = self.rng.randrange(10 ** 9)
        self.turns = turns if turns is None else list(turns)
        self.game = Game(rules, seed)
        self.calm()
        self.begin(words + self.sector_text())

    def calm(self):
        self.now, self.heard, self.quiet = 0.0, {}, 0.3
        self.aim = self.warn = self.beat = 0.3

    def start_again(self):
        rules, words, record, turns = self.restart
        self.start(rules, words, record, turns and [])

    def try_out(self):
        self.start(Rules(), seed=1)
        self.game.begin()

    def actions(self):
        level = self.chosen["Difficulty"]

        def drill(name, words):
            return lambda: self.start(Rules(level, drill=name), words)
        return {
            "Play": self.play_chosen,
            "Endless drift": lambda: self.start(
                Rules(level), f"Endless drift, {level}. ", "endless"),
            "Eight sectors": lambda: self.start(
                Rules(level, 8), f"Eight sectors, {level}. ", "eight"),
            TWO: lambda: self.start(
                Rules(level), f"Two players, {level}. Both start in the same "
                "field, one after the other. Player 1 begins. ", turns=[]),
            "Aiming": drill("aim", "Aiming. One geode at a time stands still "
                            "somewhere around you. "),
            "Catching sparks": drill(
                "sparks", "Catching sparks. Fly into the bells. "),
            "Dodging": drill("dodge", "Dodging. A geode comes at you. You "
                             "cannot shoot. Push away in time. "),
            "Moths": drill("moths", "Moths, one at a time. "),
            AGAIN: self.start_again}

    # ---- keys ------------------------------------------------------------
    def game_key(self, key):
        g = self.game
        ask = {pygame.K_d: self.near_text, pygame.K_g: self.sparks_text,
               pygame.K_w: self.flight_text,
               pygame.K_l: self.flight_text, pygame.K_e: self.hull_text,
               pygame.K_s: self.score_text, pygame.K_k: self.numbers_text}
        if key in ask:
            self.say(ask[key]())
        elif g.state == OVER:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.after_flight()
                return
        elif g.state == READY:
            if key in (pygame.K_SPACE, pygame.K_RETURN):
                self.be_quiet()
                g.begin()
            elif key in HOLD:
                self.play("ship", "empty")
        elif key in HOLD:
            g.press(HOLD[key])
            if key == pygame.K_SPACE and not g.armed:
                self.play("ship", "empty")
        self.show_events()

    def game_key_up(self, key):
        if key in HOLD:
            self.game.release(HOLD[key])

    def let_go(self):
        self.channels["engine"].stop()
        if self.game:
            self.game.let_go()

    # ---- game controllers ------------------------------------------------
    def handle(self, event):
        words = self.pads.event(event)
        self.hear_pads(words, event)

    def hear_pads(self, words, event=None):
        if not words:
            if event:
                super().handle(event)
        elif self.page == "game" and self.busy():
            if "disconnected" in words and self.extras_on(CONTROLLERS):
                self.open_game_menu(silent=True)
                self.say(f"{words} The game is stopped. Game menu. "
                         f"{self.page_items()[0]}")
        elif not self.welcoming and not self.pending:
            self.say(words)

    def update(self, seconds):
        if self.pads.lost:
            self.pads.lost = False
            self.hear_pads("Controller disconnected.")
        if not self.extras_on(CONTROLLERS):
            self.pads.all.clear()
        if self.pads.all:
            down, up, steer = self.pads.poll(self.page == "game")
            for key in up:
                self.key_up(key)
            for key in down:
                self.key(key)
            if self.game and self.page == "game":
                self.game.steer = steer
        super().update(seconds)

    # ---- time, and sounds that go on by themselves -----------------------
    def busy(self):
        return self.game is not None and self.game.state in (LIVE, SET)

    def advance(self, seconds):
        self.game.update(seconds)
        self.show_events()
        g = self.game
        if g and g.state == LIVE:
            self.now += seconds
            self.rumble()
            self.listen_around(seconds)
            self.guide(seconds)
        else:
            self.channels["engine"].stop()

    def rumble(self):
        """The engine sounds as long as it pushes."""
        on, channel = self.game.doing(THRUST), self.channels["engine"]
        if on and not channel.get_busy():
            self.play("engine", "engine", loops=-1)
        elif not on and channel.get_busy():
            channel.stop()

    def listen_around(self, seconds):
        """The nearest things take turns, so two never sound at once.

        Each wants to sound more often as it gets closer. The one that has
        waited longest for its turn comes first.
        """
        self.quiet -= seconds
        if self.quiet > 0:
            return
        self.quiet = 0.02
        late, chosen = 1.0, None
        for far, angle, thing in self.game.nearby()[:HEARD]:
            wait = 0.18 + 0.9 * min(1.0, far / 600)
            waited = (self.now - self.heard.get(thing.number, -99)) / wait
            if waited >= late:
                late, chosen = waited, (far, angle, thing)
        if chosen:
            far, angle, thing = chosen
            self.heard[thing.number] = self.now
            details = thing.kind, self.behind(angle), self.near(far)
            side = self.side(angle)
            self.play("around", "voice", *details, side=side, reach=SIDE)
            self.quiet = 0.03 + self.sound(
                "voice", *details, side=side, reach=SIDE).get_length()

    def guide(self, seconds):
        """The ticks, the crash warning, and the heart."""
        g = self.game
        self.aim -= seconds
        if self.aim <= 0:
            self.aim = 0.03
            if g.on_target():
                self.aim = 0.11
                self.play("aim", "on_target")
        self.warn -= seconds
        if self.warn <= 0:
            self.warn = 0.03
            thing = g.danger()
            if thing:
                self.warn = 0.22
                angle = g.bearing(thing)[1]
                self.play("warning", "warning", self.behind(angle),
                          side=self.side(angle), reach=SIDE)
        self.beat -= seconds
        if self.beat <= 0:
            self.beat = 1.0
            if g.hull == 1:
                self.play("heart", "heart")

    @staticmethod
    def side(angle):
        return round(math.sin(angle) * SIDE)

    @staticmethod
    def behind(angle):
        return abs(angle) > math.pi / 2

    @staticmethod
    def near(far):
        """How loud: 0 is far away."""
        return round((1 - min(1.0, far / 600)) ** 1.5 * NEAREST)

    # ---- what happened ---------------------------------------------------
    def show_events(self):
        for name, *details in self.game.take_events() if self.game else ():
            handler = getattr(self, "on_" + name, None)
            if handler:
                handler(*details)

    def on_set(self):
        self.play("arcade", "get_set")

    def on_go(self):
        self.play("arcade", "go")
        self.calm()

    def on_shot(self):
        self.play("ship", "shot")

    def on_click(self, way):
        if not self.channels["ship"].get_busy():     # a shot matters more
            self.play("ship", "click", side=way * 2, reach=SIDE)

    def on_moth(self, angle):
        self.play("around", "moth_comes", side=self.side(angle), reach=SIDE)
        self.quiet = 0.45
        self.message = "A moth comes."

    def on_broken(self, kind, angle):
        self.play("result", "broken", kind, side=self.side(angle),
                  reach=SIDE)

    def on_crash(self, hull):
        self.play("result", "crash", hull)
        if self.extras_on(SWITCH):
            self.pads.rumble()
        self.message = f"Crash! Hull {hull}."

    def on_caught(self, hull):
        self.play("result", "caught", hull)
        self.message = f"A spark. Hull {hull}."

    def on_faded(self):
        self.play("ship", "faded")

    def on_judged(self, dodged):
        if dodged:
            self.play("result", "dodged")
        self.message = "It missed you." if dodged else "It hit you."

    def on_sector_done(self, bonus):
        self.stop_play()
        self.play("arcade", "sector_done")
        if self.game.state != OVER:
            self.announce(1.0, f"Sector clear, {bonus} points. Score "
                          f"{self.game.score}. {self.sector_text()}",
                          needed=True)

    def on_over(self, won):
        g = self.game
        self.stop_play()
        self.play("arcade", "victory" if won else "defeat")
        text = ("You flew through all eight sectors!" if won else
                f"Your hull is broken, in sector {g.sector}.")
        self.announce(1.6, f"{text} Your score is {g.score}."
                      f"{self.after_words()}", needed=True)

    def stop_play(self):
        for name in ("around", "aim", "warning", "engine", "heart"):
            self.channels[name].stop()
        self.game.let_go()

    def after_words(self):
        if self.turns is not None:
            self.turns.append(self.game.score)
            if len(self.turns) == 1:
                return " Player 2, press Enter to fly."
            one, two = self.turns
            who = ("It is a tie." if one == two else
                   f"Player {1 if one > two else 2} wins, {max(one, two)} to "
                   f"{min(one, two)}.")
            return f" {who} Press Enter for the menu."
        extra = (self.keep_record(self.record, self.game.score)
                 if self.record and self.game.score else "")
        return f"{extra} Press Enter for the menu."

    def after_flight(self):
        if self.turns is not None and len(self.turns) == 1:
            rules, seed, turns = self.restart[0], self.game.seed, self.turns
            self.start(rules, "Player 2. ", turns=turns, seed=seed)
        else:
            self.leave_game()

    # ---- words -----------------------------------------------------------
    def sector_text(self):
        g = self.game
        if g.practice:
            return "Press Space to start."
        total = f" of {g.rules.sectors}" if g.rules.sectors else ""
        moths = f" and {plural(g.moths_left, 'moth')}" if g.moths_left else ""
        return (f"Sector {g.sector}{total}: {g.title}. "
                f"{plural(len(g.targets()), 'geode')}{moths}. Press Space to "
                "start.")

    @staticmethod
    def clock(angle):
        """A direction, as an hour of a clock around you."""
        return f"{round(math.degrees(angle) / 30) % 12 or 12} o'clock"

    def where(self, far, angle):
        word = "close" if far < 150 else "near" if far < 300 else "far"
        return f"{self.clock(angle)} {word}"

    def near_text(self):
        parts = [f"{thing.kind} {self.where(far, angle)}"
                 for far, angle, thing in self.game.nearby()[:3]]
        return ", ".join(parts).capitalize() + "." if parts else (
            "Nothing is near.")

    def sparks_text(self):
        parts = [self.where(far, angle)
                 for far, angle, thing in self.game.nearby()
                 if thing.kind == SPARK]
        return (f"{plural(len(parts), 'spark')}: {', '.join(parts)}."
                if parts else "No sparks.")

    def flight_text(self):
        g = self.game
        speed = math.hypot(g.vx, g.vy)
        if speed < 10:
            return "You stand still."
        word = "slowly" if speed < 80 else "fast" if speed > 180 else ""
        way = self.clock(math.atan2(g.vx, -g.vy) - g.heading)
        return f"You drift {word + ' ' if word else ''}toward {way}."

    def hull_text(self):
        return f"Hull {self.game.hull} of {FULL_HULL}."

    def score_text(self):
        g = self.game
        t = g.tally
        if g.practice:
            return {
                "aim": f"Practice. {plural(t.hits, 'geode')} broken with "
                       f"{plural(t.shots, 'shot')}.",
                "sparks": f"Practice. {plural(t.sparks, 'spark')} caught.",
                "dodge": f"Practice. {t.good} dodged, and "
                         f"{plural(t.crashes, 'crash')}.",
                "moths": f"Practice. {plural(t.hits, 'moth')} shot, and "
                         f"{plural(t.crashes, 'crash')}."
                }[g.rules.drill].replace("crashs", "crashes")
        total = f" of {g.rules.sectors}" if g.rules.sectors else ""
        return (f"Score {g.score}. Sector {g.sector}{total}, {g.title}. "
                f"{plural(len(g.targets()), 'target')} left.")

    def numbers_text(self):
        t = self.game.tally
        return (f"{t.hits} of {plural(t.shots, 'shot')} hit. "
                f"{plural(t.sparks, 'spark')} caught. "
                f"{plural(t.crashes, 'crash')}.".replace("crashs", "crashes"))

    def go_on_text(self):
        return ("Press Enter to go on." if self.game.state == OVER
                else "Press Space.")

    def score_line(self):
        if self.game.practice:
            return self.score_text()
        return f"{self.score_text()}   {self.hull_text()}"

    def prompt(self):
        return {READY: "Space: start", SET: "Get ready",
                OVER: "Enter: go on"}.get(self.game.state, "")

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "The game is over. Press Enter to go on."
        if g.state == READY:
            return "Press the Space bar to start."
        if g.rules.drill == "sparks":
            return ("Hold F to face the bells. Then hold Up Arrow to fly to "
                    "them.")
        if g.rules.drill == "dodge":
            return ("When you hear the double beep, hold Up Arrow to push "
                    "away. If it is ahead of you or behind you, turn first.")
        return ("Hold F to turn toward the nearest target. When you hear "
                "fast ticks, press Space to shoot. When you hear a double "
                "beep, hold Up Arrow to push away.")

    # ---- the sound lessons -----------------------------------------------
    def learn_items(self):
        items = []
        for kind in (GEODE, SHARD, MOTH, SPARK):
            name = "spark, fly into it" if kind == SPARK else kind
            items += [
                (f"A {name}: close, ahead", "around", "voice",
                 (kind, False, 3), 0),
                (f"A {name}: close, behind you", "around", "voice",
                 (kind, True, 3), 0)]
        items += [
            ("A geode to your left", "around", "voice", (GEODE, False, 3),
             (-SIDE, SIDE)),
            ("A geode to your right", "around", "voice", (GEODE, False, 3),
             (SIDE, SIDE)),
            ("A geode far ahead", "around", "voice", (GEODE, False, 1), 0),
            ("A moth arrives", "around", "moth_comes", (), 0),
            ("A shot will hit: shoot now", "aim", "on_target", (), 0),
            ("Crash warning, from ahead", "warning", "warning", (False,), 0),
            ("Crash warning, from behind", "warning", "warning", (True,), 0),
            ("Your engine", "engine", "engine", (), 0),
            ("You turn by one hour to the left", "ship", "click", (),
             (-2, SIDE)),
            ("You turn by one hour to the right", "ship", "click", (),
             (2, SIDE)),
            ("Your shot", "ship", "shot", (), 0),
            ("You cannot do that now", "ship", "empty", (), 0),
            ("A geode breaks", "result", "broken", (GEODE,), 0),
            ("A shard shatters", "result", "broken", (SHARD,), 0),
            ("A moth is gone", "result", "broken", (MOTH,), 0)]
        items += [(f"You catch a spark, and the hull is {hull}", "result",
                   "caught", (hull,), 0) for hull in range(2, FULL_HULL + 1)]
        items += [(f"You crash, and the hull is {hull}", "result", "crash",
                   (hull,), 0) for hull in range(FULL_HULL - 1, 0, -1)]
        return items + [
            ("Your hull is at 1", "heart", "heart", (), 0),
            ("A spark fades away", "ship", "faded", (), 0),
            ("Practice: you dodged it", "result", "dodged", (), 0),
            ("Get ready", "arcade", "get_set", (), 0),
            ("Go", "arcade", "go", (), 0),
            ("The sector is clear", "arcade", "sector_done", (), 0),
            ("You flew through all eight sectors", "arcade", "victory", (),
             0),
            ("Your hull is broken", "arcade", "defeat", (), 0)]

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (g.state, g.score, g.sector, g.hull, round(g.safe * 8),
                round(g.x), round(g.y), round(math.degrees(g.heading)),
                *((t.number, round(t.x), round(t.y))
                  for t in (*g.things, *g.shots)))

    def draw_board(self, surface):
        self.panel.draw(surface, self.game)


if __name__ == "__main__":
    shell.main(App)
