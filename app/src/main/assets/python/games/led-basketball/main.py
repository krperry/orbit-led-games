"""LED Basketball, for blind and sighted players. Run: uv run main.py"""
import functools

import pygame

import handheld
import shell
from game import (COLUMNS, DOWN, HOOP, LEFT, LIVE, LOOSE, METER, MIDDLE,
                  MOVING, OVER, READY, RIGHT, ROWS, TEAMS, UP, ComputerPlayer,
                  Game, Rules, distance, right_power)
from gamemenu import (DRILLS, EXTENDED, HOW_EXTENDED, ORIGINAL,
                      THE_ORIGINAL, GameMenu, choices)
from handheld import GUARDS, HOW_ORIGINAL, LENGTH, LENGTHS, Handheld
from picture import Court
from shell import LEARN, ON_OFF, QUIZ, VOLUMES, Shell, plural

ARROWS = {pygame.K_UP: UP, pygame.K_DOWN: DOWN, pygame.K_LEFT: LEFT,
          pygame.K_RIGHT: RIGHT}
ONE, TWO = "one, against the computer", "two, taking turns"
FROM_YOU, FROM_MIDDLE = "from where you are", "from the middle of the court"
DELAYS = ("none", "20", "40", "60", "80", "100", "150", "200")

HELP = [
    "Move the ball up the court, get past the defenders, and shoot. The court "
    "has 7 columns and 5 rows. The hoop is at the top, just past the middle "
    "of the last row. You start in the middle of the first row.",
    "Press the Space bar to start your turn. Move with the arrow keys. Up "
    "Arrow goes toward the hoop. Hold an arrow to keep moving. Each step is a "
    "bounce, and its note is higher when you are nearer the hoop.",
    "To shoot, hold the Space bar. Notes climb, and one of them has a bell in "
    "it. That is the right power for a shot from there. Let go on the bell. "
    "The nearer you are, the sooner the bell comes.",
    "Close shots go in more often than long ones. A defender next to you "
    "makes any shot harder. No shot is ever certain.",
    "Each defender has its own buzz. Defender 1 growls, defender 2 is a "
    "double buzz, and defender 3 is a high wobble. A higher note means it is "
    "nearer the hoop than you are. Quicker buzzes mean it is closer to you.",
    "Three quick rising chirps mean that a defender next to you is reaching "
    "for the ball. Step away at once, or you may lose it.",
    "After a miss you hear the rim, then the ball bouncing. Move to it and "
    "press R when you are on it or beside it. Wait for the bouncing to start. "
    "A jump too soon wastes time. If a defender gets there first, your turn "
    "is over.",
    "You have 24 seconds to shoot. The last five seconds tick. After a score, "
    "a steal or a lost rebound, the other side has the ball.",
    "To ask during the game: S for the score, T for the shot clock, C for the "
    "game clock, D for the defenders, W for where you are, B for the hoop, G "
    "for everything, and K for shooting numbers. Backspace or Grave, the key "
    "above Tab, says the last message again.",
    "Escape stops the game and opens the game menu. F1 tells you what to do "
    "now. Press it again for the full help in your web browser.",
]
GUIDE = [
    "Start with Learn the sounds, in Help.",
    "Then open Shot meter. There are no defenders and no clock. Each time you "
    "start from a new place. Hold the Space bar, and let go on the bell. The "
    "game tells you how close you were.",
    "In Empty court, walk around. Learn the notes of the five rows. Press W "
    "to check where you are, and B to hear the hoop.",
    "In One defender standing still, walk around the defender. Listen to how "
    "its buzz moves from one ear to the other. In mono, count the ticks.",
    "In Moving defenders, practice slipping away when you hear the chirps.",
    "If your shots always seem late, your headphones may add a delay. "
    "Wireless ones often do. Set it under Sound delay in Settings.",
]


def or_original(method):
    """While the original game is played, its Handheld does this instead."""
    @functools.wraps(method)
    def run(self, *details):
        if self.original and self.game:
            return getattr(self.original, method.__name__)(*details)
        return method(self, *details)
    return run


SPEED = "Speed"


class App(GameMenu, Shell):
    NAME = "LED Basketball"
    VERSION = "1.7.0"                    # keep the same as pyproject.toml
    CHANNELS = {
        "player": "Player volume", "defender 0": "Defender volume",
        "defender 1": "Defender volume", "defender 2": "Defender volume",
        "warning": "Warning volume", "ball": "Ball volume",
        "clock": "Clock volume", "arcade": "Score volume"}
    VOLUME_LINES = ("Player volume", "Defender volume", "Warning volume",
                    "Ball volume", "Clock volume", "Score volume")
    GAMES = {
        ORIGINAL: (THE_ORIGINAL,),
        EXTENDED: ("Play the computer", "Challenge the computer",
                   "Two players", "Custom game")}
    GAME_OPTIONS = {
        ORIGINAL: [SPEED, GUARDS, LENGTH],
        EXTENDED: ["Difficulty", "Players", "Defenders", "Quarters",
                   "Seconds in a quarter", "Three-point shots",
                   "Tied games", DRILLS]}
    OPTIONS = {
        **choices(GAMES),
        SPEED: (("1", "2", "slow"), "1"),
        GUARDS: (("5", "4", "3", "2"), "5"),
        LENGTH: (tuple(LENGTHS), "2 and a half minutes"),
        "Difficulty": (("easy", "standard", "challenging"), "standard"),
        "Players": ((ONE, TWO), ONE),
        "Defenders": (("2", "3"), "2"),
        "Quarters": (("1", "2", "4"), "4"),
        "Seconds in a quarter": (("60", "90", "120", "180"), "90"),
        "Three-point shots": (ON_OFF, "off"),
        "Tied games": (("overtime", "end in a tie"), "overtime"),
        "The computer's turns": (("quick", "played out"), "quick"),
        "Defender sounds": ((FROM_YOU, FROM_MIDDLE), FROM_YOU),
        "Sound delay": (DELAYS, "none"),
        "Player volume": (VOLUMES, "80"),
        "Defender volume": (VOLUMES, "80"),
        "Warning volume": (VOLUMES, "100"),
        "Ball volume": (VOLUMES, "100"),
        "Clock volume": (VOLUMES, "40"),
        "Score volume": (VOLUMES, "80")}
    PAGES = {
        DRILLS: ["Shot meter", "Empty court", "One defender standing still",
                 "Moving defenders", "Practice guide"],
        "Settings": ["The computer's turns", "Defender sounds",
                     "Sound delay"],
        "Help": [LEARN, QUIZ, HOW_ORIGINAL, HOW_EXTENDED,
                 "Full help page", "About"],
        "Game menu": ["Go on with the game", "Start this game again",
                      "Settings", "Help", "Leave the game"]}
    TEXTS = {
        HOW_ORIGINAL: handheld.HELP, HOW_EXTENDED: HELP,
        "Practice guide": GUIDE,
        "About": [f"{NAME}, version {VERSION}. Mattel Electronics "
                  "Basketball of 1978, made again from its manual, and a new "
                  "basketball game. It is fan-made and is not connected with "
                  "Mattel. The source code is at "
                  "github.com/krperry/led-basketball."]}
    RECORDS = {
        "original 1": "Most points of a team, speed 1: {}",
        "original 2": "Most points of a team, speed 2: {}",
        "standard": "Most points against the computer: {}",
        "challenge": "Most points in a challenge game: {}"}
    HINT = ("Arrows: move   Hold Space: shoot   R: rebound   G: game   "
            "F1: help   Esc: menu")
    NEW_HINT = HINT
    game: Game | None
    original: Handheld | None = None     # set while the original is played

    def __init__(self, **more):
        self.radar = [0.0, 0.0, 0.0]     # until each defender is heard
        self.radar_gap = 0.0
        self.idle = 0.0                  # until you or the ball are heard
        self.held: list[int] = []        # arrow keys that are down
        self.result = ""                 # joined to the next message
        self.tell_score = False          # it changed since the last one
        self.horned = False
        self.record = ""
        self.restart = (Rules(), "", "")
        super().__init__(panel=Court, **more)

    # ---- starting --------------------------------------------------------
    def actions(self):
        c = self.chosen
        return {
            "Play": self.play_chosen,
            THE_ORIGINAL: lambda: self.start_original(c[SPEED]),
            "Play the computer": lambda: self.start(
                Rules(solo=True), "You are Home. ", "standard"),
            "Challenge the computer": lambda: self.start(
                Rules("challenging", 3, three_points=True, solo=True),
                "Challenge game. You are Home. ", "challenge"),
            "Two players": lambda: self.start(Rules(), "Two players. "),
            "Custom game": lambda: self.start(Rules(
                c["Difficulty"], int(c["Defenders"]), int(c["Quarters"]),
                float(c["Seconds in a quarter"]),
                c["Three-point shots"] == "on",
                c["Tied games"] == "overtime", c["Players"] == ONE),
                "Custom game. "),
            "Shot meter": lambda: self.start(
                Rules(defenders=0, endless=True, spots=True),
                "Shot meter practice. "),
            "Empty court": lambda: self.start(
                Rules(defenders=0, endless=True), "Empty court. "),
            "One defender standing still": lambda: self.start(
                Rules(defenders=1, endless=True, still=True),
                "One defender standing still. "),
            "Moving defenders": lambda: self.start(
                Rules(c["Difficulty"], endless=True), "Moving defenders. "),
            "Start this game again": lambda: (
                self.start_original(self.original.speed) if self.original
                else self.start(*self.restart))}

    def start_original(self, speed, seed=None):
        self.original = Handheld(self, speed, self.rng.randrange(10 ** 9)
                                 if seed is None else seed)
        self.game, self.HINT = self.original.game, Handheld.HINT
        self.begin(self.original.ready_text())

    def start(self, rules, words="", record="", seed=None):
        self.original, self.HINT = None, self.NEW_HINT
        self.restart = (rules, words, record)
        self.record = record
        seed = self.rng.randrange(10 ** 9) if seed is None else seed
        self.game = Game(rules, seed)
        if rules.solo:
            self.game.pilot = ComputerPlayer(self.game, seed)
        self.result, self.tell_score, self.horned = "", False, False
        self.begin(words + self.turn_text())

    def try_out(self):
        self.start(Rules(), seed=1)
        self.game.begin()

    # ---- keys ------------------------------------------------------------
    @or_original
    def game_key(self, key):
        g = self.game
        ask = {pygame.K_s: self.score_text, pygame.K_t: self.shot_clock_text,
               pygame.K_c: self.clock_text, pygame.K_d: self.defenders_text,
               pygame.K_w: self.place_text,
               pygame.K_l: self.place_text, pygame.K_b: self.hoop_text,
               pygame.K_g: self.everything_text,
               pygame.K_k: self.numbers_text}
        if key in ask:
            if key == pygame.K_b:
                self.play("ball", "hoop", side=HOOP[0] - g.place[0], reach=6)
            self.say(ask[key]())
        elif g.state == OVER:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.leave_game()
        elif key not in (*ARROWS, pygame.K_SPACE, pygame.K_RETURN,
                         pygame.K_r):
            return
        elif g.computer_has_ball or (g.state == READY and key not in (
                pygame.K_SPACE, pygame.K_RETURN)):
            self.play("player", "not_now")
        elif g.state == READY:
            self.be_quiet()
            g.begin()
        elif key in ARROWS:
            if key not in self.held:
                self.held.append(key)
            g.hold(ARROWS[key])
        elif key == pygame.K_SPACE:
            g.press_shot()
        elif key == pygame.K_r:
            g.rebound()
        self.show_events()

    @or_original
    def game_key_up(self, key):
        g = self.game
        if key in self.held:
            self.held.remove(key)
            g.hold(ARROWS[self.held[-1]] if self.held else None)
        elif key == pygame.K_SPACE and not g.computer_has_ball:
            g.release(self.delay)
        self.show_events()

    @or_original
    def let_go(self):
        """A shot that was being held is taken back, not thrown."""
        self.held = []
        if self.game and not self.game.computer_has_ball:
            self.game.held = self.game.tapped = None
            if self.game.state == METER:
                self.game.state = LIVE

    # ---- time ------------------------------------------------------------
    @or_original
    def busy(self):
        return self.game is not None and (
            self.game.state in MOVING or self.game.computer_has_ball)

    @property
    def quick_turn(self):
        """The computer has the ball, and nobody wants to wait for it."""
        return (self.game.computer_has_ball
                and self.chosen["The computer's turns"] == "quick")

    @or_original
    def advance(self, seconds):
        g = self.game
        if self.quick_turn and g.state in (READY, *MOVING):
            while g.state in (READY, *MOVING):
                g.tick()
            g.events = g.events[-1:]     # only how it ended
        g.update(seconds)
        self.show_events()
        if g.state in (LIVE, METER, LOOSE):
            self.listen_around(seconds)

    def listen_around(self, seconds):
        """The sounds that go on by themselves: defenders and the ball."""
        g = self.game
        self.radar_gap -= seconds
        for number, defender in enumerate(g.defenders):
            self.radar[number] -= seconds
            if self.radar[number] <= 0 and self.radar_gap <= 0:
                # Never two at the same moment. Closer means more often.
                self.radar_gap = 0.1
                self.radar[number] = 0.2 + 0.12 * distance(
                    defender.place, g.place)
                self.play_defender(number)
        self.idle -= seconds
        if self.idle <= 0:
            if g.state == LOOSE:
                self.idle = 0.35
                self.play("ball", "loose", g.ball[1],
                          side=g.ball[0] - g.place[0], reach=6)
            elif g.state == LIVE:
                self.idle = 0.6
                self.play("player", "dribble", g.place[1],
                          side=g.place[0] - MIDDLE)

    def play_defender(self, number):
        g = self.game
        x, y = g.defenders[number].place
        if self.chosen["Defender sounds"] == FROM_YOU:
            side, ahead, reach = x - g.place[0], y - g.place[1], 6
        else:
            side, ahead, reach = x - MIDDLE, y - ROWS // 2, 3
        self.play(f"defender {number}", "defender", number, ahead, side=side,
                  reach=reach)

    # ---- what happened ---------------------------------------------------
    @or_original
    def show_events(self):
        for kind, *details in self.game.take_events() if self.game else ():
            handler = getattr(self, "on_" + kind.replace(" ", "_"), None)
            if handler:
                handler(*details)

    def on_start(self):
        self.play("arcade", "whistle")
        self.radar = [0.3, 0.45, 0.6]
        self.idle = 0.25

    def on_step(self, place):
        self.idle = 0.6
        self.play("player", "step", place[1], side=place[0] - MIDDLE)

    def on_edge(self):
        self.play("player", "edge")

    def on_bump(self):
        self.play("player", "bump")

    def on_defender(self, number):
        self.radar[number] = 0.0         # heard as soon as it moves

    def on_reach(self, number):
        self.play("warning", "reach",
                  side=self.game.defenders[number].place[0]
                  - self.game.place[0], reach=6)

    def on_slip(self, number):
        self.play("warning", "slip")

    def on_meter(self, level):
        self.play("ball", "meter", level,
                  level == right_power(self.game.place))

    def on_shot(self, steps, power):
        self.play("ball", "let_go")

    def on_ball(self, beat, steps):
        self.play("ball", "arc", beat, steps)

    def on_miss(self, error, lands):
        self.idle = 0.3
        self.play("ball", "rim")
        if self.game.rules.endless and not self.brief:
            self.message = self.aim_text(error)

    def on_rebound(self, place):
        self.play("ball", "rebound")

    def on_jump(self):
        self.play("player", "jump")

    def on_hurry(self, left):
        self.play("clock", "hurry")

    # ---- how a turn ended ------------------------------------------------
    def on_score(self, points):
        self.play("ball", "swish")
        self.play("arcade", "points", points)
        if self.game.rules.endless:
            self.result = f"Good! {self.aim_text(self.game.shot.error)} "
        else:
            self.result += (f"{self.who()} "
                            f"{'score' if self.you else 'scores'} {points}. ")
            self.tell_score = True

    def on_steal(self, number):
        self.lose(f"Defender {number + 1} stole the ball.")

    def on_shot_clock(self):
        self.lose("The shot clock ran out.")

    def on_lost_rebound(self):
        self.lose("The defense got the rebound.")

    def on_horn(self):
        self.horned = True
        self.play("arcade", "horn")

    def lose(self, words):
        self.play("arcade", "lost")
        if self.game.computer_has_ball:
            words = {"The shot clock ran out.": "The computer ran out of "
                     "time."}.get(words, "You stopped the computer.")
        self.result += words + " "

    def on_quarter(self, number):
        if not self.horned:
            self.play("arcade", "horn")
        self.horned = False
        name = (f"Quarter {number}." if number <= self.game.rules.quarters
                else "Overtime!")
        self.result += f"End of the quarter. {name} "
        self.tell_score = True

    def on_next(self):
        if self.quick_turn:
            return                       # told together with how it ends
        score = f"{self.score_text()} " if self.tell_score else ""
        self.announce(0.1, self.result + score + self.turn_text(),
                      needed=True)
        self.result, self.tell_score = "", False

    def on_game_over(self):
        self.play("arcade", "final_horn")
        home, visitor = self.game.scores
        text = ("A tie." if home == visitor else
                f"{TEAMS[visitor > home]} wins.")
        if self.game.rules.solo and home != visitor:
            text = "You win!" if home > visitor else "The computer wins."
        extra = (self.keep_record(self.record, home) if self.record else "")
        self.announce(1.7, f"{self.result}Game over. {text} "
                      f"{self.score_text()}{extra} Press Enter for the menu.",
                      needed=True)

    # ---- words -----------------------------------------------------------
    @property
    def you(self):
        return self.game.rules.solo and self.game.team == 0

    def who(self):
        return "You" if self.you else (
            "The computer" if self.game.rules.solo else
            TEAMS[self.game.team])

    def turn_text(self):
        g = self.game
        if g.rules.endless:
            place = self.place_text() + " " if g.rules.spots else ""
            return place + "Press Space to start."
        if g.computer_has_ball:
            return "The computer has the ball."
        whose = "Your" if g.rules.solo else f"{TEAMS[g.team]}'s"
        return f"{whose} ball. Press Space to start."

    @staticmethod
    def aim_text(error):
        if error == 0:
            return "Just the right power."
        how = "too strong" if error > 0 else "too weak"
        return f"{plural(abs(error), 'light')} {how}."

    def score_text(self):
        g = self.game
        if g.rules.endless:
            tally = g.tally[0]
            return f"{tally.made} of {plural(tally.shots, 'shot')} went in."
        return f"Home {g.scores[0]}, Visitor {g.scores[1]}."

    def shot_clock_text(self):
        if self.game.rules.endless:
            return "There is no clock in practice."
        left = int(self.game.shot_clock + 0.99)
        return f"{plural(left, 'second')} to shoot."

    def clock_text(self):
        g = self.game
        if g.rules.endless:
            return "There is no clock in practice."
        minutes, seconds = divmod(int(g.clock + 0.99), 60)
        parts = [plural(minutes, "minute")] if minutes else []
        if seconds or not minutes:
            parts.append(plural(seconds, "second"))
        return f"Quarter {g.quarter}, {' '.join(parts)} left."

    def way_text(self, place):
        """How to get from the player to a place."""
        dx, dy = (place[i] - self.game.place[i] for i in (0, 1))
        parts = [f"{abs(dy)} {'up' if dy > 0 else 'down'}"] if dy else []
        if dx:
            parts.append(f"{abs(dx)} {'right' if dx > 0 else 'left'}")
        return ", ".join(parts) or "right here"

    def defenders_text(self):
        parts = [f"Defender {n + 1}: {self.way_text(d.place)}."
                 for n, d in enumerate(self.game.defenders)]
        return " ".join(parts) or "No defenders."

    def place_text(self):
        x, y = self.game.place
        return (f"Column {x + 1} of {COLUMNS}, row {y + 1} of {ROWS}. "
                f"Power {right_power(self.game.place)}.")

    def hoop_text(self):
        return f"Hoop: {self.way_text(HOOP)}."

    def everything_text(self):
        g = self.game
        texts = [self.score_text()]
        if not g.rules.endless:
            texts += [self.clock_text(), f"{self.who()} "
                      f"{'have' if self.you else 'has'} the ball.",
                      self.shot_clock_text()]
        return " ".join(texts + [self.place_text(), self.defenders_text()])

    def numbers_text(self):
        teams = 1 if self.game.rules.endless else 2
        return " ".join(
            f"{TEAMS[i]}: {t.made} of {plural(t.shots, 'shot')}, "
            f"{plural(t.rebounds, 'rebound')}, "
            f"{plural(t.steals, 'ball')} lost to steals."
            for i, t in enumerate(self.game.tally[:teams]))

    @or_original
    def go_on_text(self):
        return ("Press Enter for the menu." if self.game.state == OVER
                else self.turn_text())

    @or_original
    def score_line(self):
        g = self.game
        if g.rules.endless:
            return self.score_text()
        return (f"{self.score_text()}   {self.clock_text()}   "
                f"{self.shot_clock_text()}")

    @or_original
    def prompt(self):
        g = self.game
        if g.state == OVER:
            return "Enter: menu"
        if g.computer_has_ball:
            return "The computer has the ball"
        return {READY: "Space: start",
                LIVE: "Arrows: move   Hold Space: shoot",
                METER: "Let go on the marked light",
                LOOSE: "Get to the ball and press R"}.get(g.state, "")

    @or_original
    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "The game is over. Press Enter for the menu."
        if g.computer_has_ball:
            return ("The computer has the ball. Listen, or press S for the "
                    "score.")
        return {
            READY: "Press the Space bar to start your turn.",
            METER: "Let go of the Space bar on the note with a bell in it.",
            LOOSE: "Move to the bouncing ball with the arrow keys. Press R "
                   "when you are on it or beside it.",
        }.get(g.state, "Move with the arrow keys. Up Arrow goes toward the "
              "hoop. Hold the Space bar and let go on the bell to shoot.")

    # ---- the sound lessons -----------------------------------------------
    def learn_items(self):
        """Every sound: its name, channel, maker, details and side."""
        items = [(f"Your step in row {row + 1}"
                  + (", nearest the hoop" if row == ROWS - 1 else ""),
                  "player", "step", (row,), 0) for row in range(ROWS)]
        items += [(f"Your step in column {x + 1}, {where}", "player", "step",
                   (0,), x - MIDDLE)
                  for x, where in ((0, "far left"), (2, "left of the middle"),
                                   (4, "right of the middle"),
                                   (6, "far right"))]
        for number in range(3):
            for side, ahead, words in (
                    (0, 2, "2 rows ahead of you"), (0, -2, "2 rows behind"),
                    (-3, 0, "3 columns to your left"),
                    (3, 0, "3 columns to your right")):
                items.append((f"Defender {number + 1}, {words}",
                              f"defender {number}", "defender",
                              (number, ahead), (side, 6)))
        items += [
            ("A defender reaches for the ball: step away", "warning",
             "reach", (), 0),
            ("The defender missed the ball", "warning", "slip", (), 0),
            ("You bump into a defender", "player", "bump", (), 0),
            ("The edge of the court", "player", "edge", (), 0),
            ("Shot meter, not enough power", "ball", "meter", (3, False), 0),
            ("Shot meter, the right power", "ball", "meter", (4, True), 0),
            ("Shot meter, too much power", "ball", "meter", (7, False), 0),
            ("The shot leaves your hand", "ball", "let_go", (), 0),
            ("A short shot in the air", "ball", "whole_shot", (2,), 0),
            ("A long shot in the air", "ball", "whole_shot", (6,), 0),
            ("The shot goes in", "ball", "swish", (), 0),
            ("The shot misses", "ball", "rim", (), 0)]
        items += [(f"Loose ball in row {row + 1}", "ball", "loose", (row,),
                   0) for row in (1, 4)]
        return items + [
            ("You get the rebound", "ball", "rebound", (), 0),
            ("You jump and miss the ball", "player", "jump", (), 0),
            ("The hoop, when you press B", "ball", "hoop", (), 0),
            ("The last seconds of the shot clock", "clock", "hurry", (), 0),
            ("Original game: a step to a place to shoot from", "player",
             "spot_step", (3,), 0),
            ("Original game: the way to the basket is clear", "warning",
             "open_way", (), 0),
            ("Original game: your shot is blocked", "arcade", "blocked", (),
             0),
            ("Original game: a basket", "arcade", "basket", (), 0),
            ("Original game: the whistle, you lose the ball", "arcade",
             "referee", (), 0),
            ("Original game: the end of a quarter", "arcade", "buzzer", (),
             0),
            ("Original game: the ticking", "clock", "clock_tick", (),
             0),
            ("Two points", "arcade", "points", (2,), 0),
            ("Three points", "arcade", "points", (3,), 0),
            ("You lose the ball", "arcade", "lost", (), 0),
            ("A turn starts", "arcade", "whistle", (), 0),
            ("End of a quarter", "arcade", "horn", (), 0),
            ("End of the game", "arcade", "final_horn", (), 0)]

    # ---- picture ---------------------------------------------------------
    @or_original
    def board_view(self):
        g = self.game
        return (g.state, g.place, g.ball, g.power, int(g.timer * 30),
                int(g.clock + 0.99), int(g.shot_clock + 0.99), g.team,
                g.quarter, tuple(g.scores),
                tuple((d.place, d.reach > 0) for d in g.defenders))

    @or_original
    def draw_board(self, surface):
        self.panel.draw(surface, self.game)


if __name__ == "__main__":
    shell.main(App)
