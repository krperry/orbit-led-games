"""LED Ski Slalom, for blind and sighted players. Run: uv run main.py"""
import pygame

import handheld
import shell
from game import (FALLEN, GATE, LANES, LEVELS, LIVE, OVER, READY, ROUGH,
                  ROUGH_LONG, SNOWS, TREE, Game, Rules)
from gamemenu import (DRILLS, EXTENDED, HOW_EXTENDED, ORIGINAL,
                      THE_ORIGINAL, choices)
from original import (SPEED_OPTION, OriginalFirst, lessons, newer,
                      or_original)
from picture import Slope
from shell import LEARN, ON_OFF, QUIZ, VOLUMES, Shell, plural

HELP = [
    "Ski down a slope with five lanes. Go through every gate, miss the trees, "
    "and reach the finish as fast as you can.",
    "Press the Space bar to start. You glide down by yourself. Left and "
    "Right Arrow turn into the next lane. Hold Up Arrow to go faster, and "
    "Down Arrow to brake.",
    "Each lane has its own note, from low in lane 1 on the left to high in "
    "lane 5 on the right. You hear it when you turn, and in every gate, tree "
    "and rough patch in that lane.",
    "The next gate is a bell. If it is to your right, a slide goes up after "
    "it. If it is to your left, the slide goes down. When you are in its "
    "lane, you hear two bells. Stay there.",
    "The quicker a sound repeats, the nearer the thing is. You must be in the "
    "lane of the gate at the moment you reach it.",
    "A tree is a buzzing knock. Rough snow is a crunch. Both growl if they "
    "are in your lane. Quick high beeps mean that you hit a tree in less "
    "than a second.",
    "Fast skis turn slowly. At 10 miles an hour you can turn almost six "
    "times a second, and at 50 less than three times. So go fast when the "
    "next gate is straight ahead, and brake when it is far to the side.",
    "A missed gate adds 3 seconds, or 2 if it is easy and 4 if it is "
    "challenging. If you hit a tree, you lie in the snow for 2 seconds and "
    "lose your speed. Rough snow slows you down.",
    "In a time trial the shortest time wins. In the endless downhill you "
    "have 30 seconds, and each gate gives you more, but less and less.",
    "Before you start a time trial, press P to look at the course. Up and "
    "Down Arrow go through all its gates, trees and rough patches. Take as "
    "long as you like.",
    "To ask: G for the gate and everything else in sight, S for the score and "
    "time, W for your lane, V for your speed, and K for numbers.",
    "Backspace or Grave, the key above Tab, says the last message again. "
    "Escape stops the game. F1 tells you what to do now.",
]
GUIDE = [
    "Start with Learn the sounds. Know the notes of the five lanes before "
    "you go on.",
    "Slow gates: there is nothing but gates, and you cannot go fast. Turn "
    "the way the slide goes, until you hear two bells.",
    "Gates: the same at full speed. Try Up Arrow when you hear two bells, "
    "and let go when the next gate is far away to the side.",
    "Trees and rough snow: there are no gates. When something growls, turn "
    "into a lane that is silent.",
    "Everything, slowly: a real course at a slow speed. After that, try the "
    "easy time trial. There is no clock in practice.",
]
LANE_NAMES = [f"lane {n + 1}" for n in range(LANES)]
LOOK = "Look at the course"
NEW = "a new one each time"
TRIALS = ("trial", "easy")               # in these records less is better
shell.HOW[LOOK] = " Up and Down Arrow go through it. Escape goes back."


def time_words(seconds: float) -> str:
    minutes, rest = divmod(round(seconds, 1), 60)
    return ((plural(int(minutes), "minute") + " " if minutes else "")
            + f"{rest:.1f} seconds")


class App(OriginalFirst, Shell):
    NAME = "LED Ski Slalom"
    VERSION = "1.6.0"                    # keep the same as pyproject.toml
    CHANNELS = {
        "motor": "Wind volume",
        "steer": "Turning volume",
        "steer row": "Turning volume",
        "other 0": "Tree and rough snow volume",
        "other 1": "Tree and rough snow volume",
        "danger": "Warning volume", "gate": "Gate volume",
        **{f"lane {n}": "Tree and rough snow volume" for n in range(LANES)},
        "skis": "Turning volume", "snow": "Turning volume",
        "wind": "Wind volume", "clock": "Clock volume",
        "arcade": "Score volume"}
    ALWAYS = ("arcade", "motor",)       # what the original sounds like
    VOLUME_LINES = ("Warning volume", "Gate volume",
                    "Tree and rough snow volume", "Turning volume",
                    "Wind volume", "Clock volume", "Score volume")
    HANDHELD = handheld.Handheld
    GAMES = {
        ORIGINAL: (THE_ORIGINAL,),
        EXTENDED: ("Slalom time trial", "Easy time trial",
                   "Endless downhill", "Custom run")}
    GAME_OPTIONS = {
        ORIGINAL: [*SPEED_OPTION, *handheld.OPTIONS],
        EXTENDED: ["Difficulty", "Gates", "Snow", "Course", DRILLS]}
    AGAIN = ("Ski this course again", "Ski a new course",)
    OPTIONS = {
        **choices(GAMES), **SPEED_OPTION,
        **handheld.OPTIONS,
        "Difficulty": (tuple(LEVELS), "standard"),
        "Gates": (("15", "25", "40", "until the time is up"), "25"),
        "Snow": (tuple(SNOWS), "packed"),
        "Course": ((NEW, *(f"number {n}" for n in range(1, 6))), NEW),
        "Direction in the gate sound": (ON_OFF, "on"),
        "Warning volume": (VOLUMES, "80"),
        "Gate volume": (VOLUMES, "100"),
        "Tree and rough snow volume": (VOLUMES, "80"),
        "Turning volume": (VOLUMES, "60"),
        "Wind volume": (VOLUMES, "20"),
        "Clock volume": (VOLUMES, "40"),
        "Score volume": (VOLUMES, "60")}
    PAGES = {
        DRILLS: [
            "Slow gates", "Gates only", "Trees and rough snow",
            "Everything, slowly", "Practice guide"],
        "Settings": ["Direction in the gate sound"],
        "Help": [
            LEARN, QUIZ, "How to play", HOW_EXTENDED,
            "Full help page", "About"],
        "Game menu": ["Go on with the game", "Ski this course again",
                      "Ski a new course", "Settings", "Help",
                      "Leave the game"]}
    TEXTS = {
        "How to play": handheld.HELP, HOW_EXTENDED: HELP,
        "Practice guide": GUIDE,
        "About": [f"{NAME}, version {VERSION}. It plays like Mattel "
                  "Electronics Ski Slalom of 1980, made again from its "
                  "manual, and has newer runs too. It is fan-made and is "
                  "not connected with its makers. The source code is at "
                  "github.com/krperry/led-ski-slalom."]}
    RECORDS = {**handheld.RECORDS,
               "endless": "Endless downhill: {} points",
               "trial": "Slalom time trial: {:.1f} seconds",
               "easy": "Easy time trial: {:.1f} seconds"}
    HINT = ("Left, Right: turn   Up: faster   Down: brake   G: gate   "
            "S: score   F1: help")
    game: Game | None

    def __init__(self, **more):
        self.held: list[int] = []        # arrow keys that are down
        self.radar = [0.0] * LANES       # until each lane is heard
        self.gate_wait = self.radar_gap = self.alarm = 0.0
        self.air = None                  # what the wind sounds like now
        self.record = ""
        self.restart = (Rules(), "", "")
        super().__init__(panel=Slope, **more)

    # ---- starting --------------------------------------------------------
    def newer_actions(self):
        c = self.chosen

        def practice(drill, words):
            return lambda: self.start(Rules("easy", 0, drill=drill), words)

        def custom():
            seed = None if c["Course"] == NEW else int(c["Course"][-1])
            self.start(Rules(
                c["Difficulty"], int(c["Gates"]) if c["Gates"].isdigit()
                else 0, c["Snow"]), "Custom run. ", seed=seed)
        return {
            "Slalom time trial": lambda: self.start(
                Rules(), "Slalom time trial, 25 gates. ", "trial"),
            "Easy time trial": lambda: self.start(
                Rules("easy"), "Easy time trial, 25 gates. ", "easy"),
            "Endless downhill": lambda: self.start(
                Rules(gates=0), "Endless downhill. ", "endless"),
            "Custom run": custom,
            "Slow gates": practice("slow gates", "Slow gates. "),
            "Gates only": practice("gates", "Gates only. "),
            "Trees and rough snow": practice("hazards",
                                             "Trees and rough snow. "),
            "Everything, slowly": practice("slowly", "Everything, slowly. "),
            "Ski this course again": self.again,
            "Ski a new course": lambda: self.start(*self.restart)}

    @newer
    def start(self, rules, words="", record="", seed=None):
        self.restart = (rules, words, record)
        self.record, self.held, self.air = record, [], None
        self.game = Game(rules, self.rng.randrange(6, 10 ** 9)
                         if seed is None else seed)
        look = ("" if self.game.course.finish is None else
                " P looks at the course first.")
        self.begin(f"{words}You are in lane 3, in the middle. Press Space to "
                   f"start.{look}")

    def again(self):
        self.start(*self.restart, seed=self.game.seed)

    def try_newer(self):
        self.start(Rules(), seed=1)
        self.game.begin()

    # ---- looking at the course -------------------------------------------
    def course_line(self, thing):
        lane = f"lane {thing.lane + 1}"
        if thing.kind == GATE:
            number = self.game.course.gates.index(thing) + 1
            return f"Gate {number}: {lane}, at {thing.at}"
        if thing.kind == TREE:
            return f"Tree: {lane}, at {thing.at}"
        return f"Rough snow: {lane}, at {thing.at} to {thing.at + ROUGH_LONG}"

    def page_items(self):
        if self.page == LOOK:
            course = self.game.course
            return [self.course_line(t) for t in course.everything()] + [
                f"Finish: at {course.finish}"]
        return super().page_items()

    def show_page(self, page, line=None):
        super().show_page(page, line)
        if page == LOOK:
            self.play_place()

    def play_place(self):
        """The sound of the gate or tree that the list is on."""
        things = self.game.course.everything()
        if self.choice < len(things):
            thing = things[self.choice]
            more = () if thing.kind == GATE else (False,)
            self.play_item(("", "gate", thing.kind, (thing.lane, *more),
                            self.side(thing.lane)))
        else:
            self.play_item(("", "arcade", "finish", (), 0))

    def menu_key(self, key):
        before = self.choice
        super().menu_key(key)
        if self.page == LOOK and self.choice != before:
            self.play_place()

    def choose(self):
        if self.page == LOOK:
            self.play_place()
        else:
            super().choose()

    def go_back(self):
        if self.page == LOOK:                # to the start of the run
            self.channels["menu"].stop()
            self.page, self.back = "game", []
            self.say(f"Back at the start. {self.go_on_text()}")
        else:
            super().go_back()

    # ---- keys ------------------------------------------------------------
    @or_original
    def game_key(self, key):
        g = self.game
        ask = {pygame.K_s: self.score_text, pygame.K_w: self.lane_text,
               pygame.K_l: self.lane_text,
               pygame.K_v: self.speed_text, pygame.K_g: self.sight_text,
               pygame.K_k: self.numbers_text}
        if key in ask:
            self.say(ask[key]())
        elif g.state == OVER:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.leave_game()
            elif key == pygame.K_r:
                self.again()
        elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP,
                     pygame.K_DOWN):
            if key not in self.held:
                self.held.append(key)
            self.use_keys()
        elif key == pygame.K_p:
            if g.state != READY:
                self.say("You can look at the course only before the start.")
            elif g.course.finish is None:
                self.say("This course has no end, so you cannot look at it "
                         "first.")
            else:
                self.open_page(LOOK)
        elif g.state == READY and key in (pygame.K_RETURN, pygame.K_SPACE):
            self.be_quiet()
            g.begin()
        self.show_events()

    @or_original
    def game_key_up(self, key):
        if key in self.held:
            self.held.remove(key)
            self.use_keys(pressed=False)
        self.show_events()

    def use_keys(self, pressed=True):
        """Tell the game which keys are down. The newest arrow counts."""
        self.game.lean(pygame.K_UP in self.held, pygame.K_DOWN in self.held)
        sides = [key for key in self.held
                 if key in (pygame.K_LEFT, pygame.K_RIGHT)]
        way = 0 if not sides else -1 if sides[-1] == pygame.K_LEFT else 1
        if not pressed:
            self.game.way = way
        elif self.held[-1] in sides:
            self.game.steer(way)

    @or_original
    def let_go(self):
        self.held, self.air = [], None
        if self.game:
            self.game.lean(False, False)
            self.game.steer(0)
            self.game.tapped = 0

    # ---- time ------------------------------------------------------------
    @or_original
    def busy(self):
        return self.game is not None and self.game.state in (LIVE, FALLEN)

    @or_original
    def advance(self, seconds):
        self.game.update(seconds)
        self.show_events()
        self.blow()
        if self.busy():
            self.listen_around(seconds)

    def blow(self):
        """The wind follows your speed."""
        g = self.game
        now = int(g.speed / 5) if g.state == LIVE else None
        if now != self.air:
            self.air = now
            if now is None:
                self.channels["wind"].stop()
            else:
                self.play("wind", "wind", now, loops=-1)

    def listen_around(self, seconds):
        """The next gate, the nearest hazard in each lane, and the warning.
        """
        g = self.game
        self.radar_gap -= seconds
        self.gate_wait -= seconds
        self.alarm -= seconds
        self.radar = [wait - seconds for wait in self.radar]
        if g.state == FALLEN:
            return                           # nothing comes nearer now
        if g.danger and self.alarm <= 0:
            self.alarm = 0.22
            self.play("danger", "warning")
        if self.radar_gap > 0:               # never two at the same moment
            return
        gate = g.next_gate()
        if gate and self.gate_wait <= 0:
            self.radar_gap = 0.09
            self.gate_wait = 0.2 + 0.05 * max(0.0, gate.at - g.far)
            self.across("gate", "gate", gate.lane, self.gate_way(gate))
            return
        # Your own lane goes first when two are due.
        for lane in sorted(range(LANES), key=lambda n: n != g.lane):
            thing = g.hazard(lane)
            if thing and self.radar[lane] <= 0:
                self.radar_gap = 0.09
                self.radar[lane] = 0.24 + 0.07 * max(0.0, thing.at - g.far)
                self.across(f"lane {lane}", thing.kind, lane, lane == g.lane)
                return

    def gate_way(self, gate):
        if not self.is_on("Direction in the gate sound"):
            return None
        return (gate.lane > self.game.lane) - (gate.lane < self.game.lane)

    def side(self, lane):
        """Where a lane sounds. In mono its note is enough."""
        return (0 if self.mono else lane - 2, 2)

    def across(self, group, name, lane, *details):
        side, reach = self.side(lane)
        self.play(group, name, lane, *details, side=side, reach=reach)

    # ---- what happened ---------------------------------------------------
    @or_original
    def show_events(self):
        for kind, *details in self.game.take_events() if self.game else ():
            getattr(self, "on_" + kind.replace(" ", "_"))(*details)

    def on_start(self):
        self.message = "Go!"
        self.radar, self.alarm = [0.4] * LANES, 0.0
        self.gate_wait = 0.3
        self.play("arcade", "start")

    def on_lane(self, lane, way):
        self.across("skis", "lane", lane)
        self.gate_wait = min(self.gate_wait, 0.12)   # which way now?

    def on_edge(self, way):
        self.play("skis", "edge")

    def on_passed(self, lane):
        self.play("arcade", "passed")
        self.message = "You passed the gate."
        self.gate_wait = 0.15

    def on_missed(self, way):
        self.play("arcade", "missed", way)
        self.message = ("You missed a gate on your "
                        f"{'right' if way > 0 else 'left'}.")
        self.gate_wait = 0.3

    def on_fall(self):
        self.play("danger", "fall")
        self.announce(0.6, "You hit a tree.")
        self.message = "You hit a tree."

    def on_up_again(self, lane):
        self.across("skis", "lane", lane)
        self.play("danger", "up_again")
        self.message = f"Go on. You are in lane {lane + 1}."

    def on_rough(self):
        self.play("snow", "in_rough")
        self.message = "Rough snow slows you down."

    def on_smooth(self):
        self.play("snow", "smooth")

    def on_time(self, left):
        self.play("clock", "time_left")

    def on_game_over(self):
        g, t = self.game, self.game.tally
        self.channels["wind"].stop()
        self.air = None
        finished = g.why == "finish"
        self.play("arcade", "finish" if finished else "over")
        falls = f" {plural(t.falls, 'fall')}." if t.falls else ""
        if finished:
            worse = (f", with {int(g.penalty)} seconds added for missed gates"
                     if g.penalty else "")
            clean = " A clean run!" if not (t.missed or t.falls) else ""
            text = (f"You finished in {time_words(g.total)}{worse}. "
                    f"{t.passed} of {plural(g.rules.gates, 'gate')}.{falls}"
                    f"{clean}")
            value = round(g.total, 1)
        else:
            text = (f"Time is up. {plural(g.points, 'point')}, "
                    f"{plural(t.passed, 'gate')} passed, {t.missed} "
                    f"missed.{falls}")
            value = g.points
        extra = self.keep_record(self.record, value) if self.record else ""
        self.announce(1.2, f"{text}{extra} Press Enter for the menu, or R to "
                      "ski the course again.", needed=True)

    def keep_record(self, name, value):
        if name not in TRIALS:
            return super().keep_record(name, value)
        if value >= self.records.get(name, float("inf")):
            return ""
        self.records[name] = value
        shell.save(self.folder / "scores.json", self.records)
        return " A new best time!"

    # ---- words -----------------------------------------------------------
    def lane_text(self):
        return f"Lane {self.game.lane + 1}."

    def speed_text(self):
        return f"{int(self.game.speed)} miles an hour."

    def score_text(self):
        g, t = self.game, self.game.tally
        if g.practice:
            return (f"{plural(t.passed, 'gate')} passed, {t.missed} missed. "
                    f"{plural(t.falls, 'fall')}.")
        if g.endless:
            left = ("" if g.state == OVER else
                    f" {plural(int(g.clock + 0.99), 'second')} left.")
            return (f"{plural(g.points, 'point')}.{left} "
                    f"{plural(t.passed, 'gate')} passed.")
        worse = (f", {int(g.penalty)} of them added" if g.penalty else "")
        return (f"{t.passed} of {g.rules.gates} gates passed, {t.missed} "
                f"missed. {time_words(g.total)}{worse}.")

    def sight_text(self):
        """Everything in the picture, the nearest first."""
        g = self.game
        texts = [self.lane_text()]
        for thing in g.in_sight():
            what = {GATE: "Gate", TREE: "Tree", ROUGH: "Rough snow"}[
                thing.kind]
            steps = thing.lane - g.lane
            where = ("straight ahead" if not steps else
                     f"{abs(steps)} to your {'right' if steps > 0 else 'left'}"
                     )
            away = round(thing.at - g.far)
            texts.append(f"{what} in lane {thing.lane + 1}, {where}, " + (
                f"in {plural(away, 'square')}." if away > 0 else "here."))
        finish = g.course.finish
        if finish and 0 <= finish - g.far <= 12:
            texts.append(f"The finish in "
                         f"{plural(round(finish - g.far), 'square')}.")
        elif len(texts) == 1:
            texts.append("Nothing else in sight.")
        return " ".join(texts)

    def numbers_text(self):
        t = self.game.tally
        return (f"{plural(t.passed, 'gate')} passed, {t.missed} missed. Best "
                f"row: {t.best_row}. Falls: {t.falls}. Top speed "
                f"{int(t.top)}.")

    @or_original
    def go_on_text(self):
        return ("Press Enter for the menu, or R to ski the course again."
                if self.game.state == OVER else "Press Space to start.")

    @or_original
    def score_line(self):
        return f"{self.score_text()}   {self.lane_text()}"

    @or_original
    def prompt(self):
        g = self.game
        if g.state == OVER:
            return "Enter: menu   R: again"
        if g.state == READY:
            return ("Space: start   P: look at the course"
                    if g.course.finish else "Space: start")
        if g.state == FALLEN:
            return "You fell. Wait a moment"
        gate = g.next_gate()
        if g.danger:
            return "A tree! Turn!"
        if gate is None:
            return ""
        return ("Stay in this lane" if gate.lane == g.lane else
                "Turn right" if gate.lane > g.lane else "Turn left")

    @or_original
    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "The run is over. " + self.go_on_text()
        if g.state == READY:
            return ("Press the Space bar to start." + (
                " Or press P to look at the course first."
                if g.course.finish else ""))
        if g.rules.drill == "hazards":
            return ("Turn with Left and Right Arrow. When something growls "
                    "in your lane, go to a silent one.")
        return ("Turn with Left and Right Arrow to the lane of the next "
                "gate. The slide after its bell goes up if it is to your "
                "right, and down if it is to your left. Two bells mean that "
                "you are in its lane. Up Arrow is faster and Down Arrow "
                "brakes.")

    # ---- the sound lessons -----------------------------------------------
    @lessons
    def learn_items(self):
        """Every sound: its name, channel, maker, details and side."""
        side = self.side
        lanes = list(enumerate(LANE_NAMES))
        items = [(f"You turn into {name}", "skis", "lane", (n,), side(n))
                 for n, name in lanes]
        if self.is_on("Direction in the gate sound"):
            items += [(f"The next gate is in {name}, to your right", "gate",
                       GATE, (n, 1), side(n)) for n, name in lanes[1:]]
            items += [(f"The next gate is in {name}, to your left", "gate",
                       GATE, (n, -1), side(n)) for n, name in lanes[:-1]]
            items += [(f"The next gate is in {name}, and so are you", "gate",
                       GATE, (n, 0), side(n)) for n, name in lanes]
        else:
            items += [(f"The next gate is in {name}", "gate", GATE, (n, None),
                       side(n)) for n, name in lanes]
        items += [(f"A tree in {name}", f"lane {n}", TREE, (n, False),
                   side(n)) for n, name in lanes]
        items += [(f"Rough snow in {name}", f"lane {n}", ROUGH, (n, False),
                   side(n)) for n, name in lanes]
        return items + [
            ("A tree in lane 3, and you are in lane 3", "lane 2", TREE,
             (2, True), side(2)),
            ("Rough snow in lane 3, and you are in lane 3", "lane 2", ROUGH,
             (2, True), side(2)),
            ("You will hit a tree", "danger", "warning", (), 0),
            ("You fall", "danger", "fall", (), 0),
            ("You are up again", "danger", "up_again", (), 0),
            ("You are in rough snow", "snow", "in_rough", (), 0),
            ("The snow is smooth again", "snow", "smooth", (), 0),
            ("No lane on that side", "skis", "edge", (), 0),
            ("You passed a gate", "arcade", "passed", (), 0),
            ("You missed a gate on your left", "arcade", "missed", (-1,), 0),
            ("You missed a gate on your right", "arcade", "missed", (1,), 0),
            ("The wind at 15", "wind", "wind", (3,), 0),
            ("The wind at 50", "wind", "wind", (10,), 0),
            ("The clock: 10 seconds left, and the last 5", "clock",
             "time_left", (), 0),
            ("The run starts", "arcade", "start", (), 0),
            ("The finish", "arcade", "finish", (), 0),
            ("The time is up", "arcade", "over", (), 0)]

    # ---- picture ---------------------------------------------------------
    @or_original
    def board_view(self):
        g = self.game
        return (g.state, g.lane, int(g.speed), g.points, g.tally.missed,
                g.tally.falls, int(g.clock + 0.99), int(g.total), g.danger,
                tuple((t.kind, t.lane, round(t.at - g.far))
                      for t in g.in_sight()), round(g.far))

    @or_original
    def draw_board(self, surface):
        self.panel.draw(surface, self.game)


if __name__ == "__main__":
    shell.main(App)
