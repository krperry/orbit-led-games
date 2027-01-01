"""LED Soccer, for blind and sighted players. Run: uv run main.py"""
import functools

import pygame

import handheld
import shell
from game import (AHEAD, ATTACK, BACK, BEST, COLUMNS, DOWN, GOAL, LIVE, LOOSE,
                  METER, MIDDLE, MOVING, OVER, READY, ROWS, SPOTS, TEAMS, UP,
                  Game, Rules, distance)
from gamemenu import (DRILLS, EXTENDED, HOW_EXTENDED, ORIGINAL,
                      THE_ORIGINAL, GameMenu, choices)
from handheld import Handheld
from picture import Pitch
from shell import LEARN, QUIZ, VOLUMES, Shell, plural

TAKE = pygame.K_f, pygame.K_p          # the left hand is free for the first one
DELAYS = ("none", "50", "100", "150", "200", "250", "300")
KEEP, QUICK = "you keep goal", "quick"
ONE, TWO = "you and the computer", "two players"
ONLY_KICKS = "penalties only"
SPOT_NAMES = {2: "low", 3: "middle", 4: "high"}

HELP = [
    "Take the ball past the defenders and shoot past the goalkeeper. The "
    "sides attack in turn. The most goals win.",
    "Press the Space bar to start an attack. The arrow keys move you. The "
    "game tells you whether you attack to the right or to the left. The "
    "sides change ends at half time.",
    "The pitch has 11 columns from left to right, and 7 rows. Each row has a "
    "note. Higher notes are higher up in the picture.",
    "To shoot, hold the Space bar and let go. The notes rise with the power. "
    "The bell on light 8 is the hardest safe shot. After that, the ball "
    "flies over the goal. A weak shot is slow, and may not get there.",
    "The goal has three parts: low, middle and high. X changes your aim. "
    "While you hold the Space bar, Up and Down Arrow change it too. You hear "
    "the note of the part you aim at.",
    "The goalkeeper is a slow wobble with the note of its row. Aim at a part "
    "where it is not. The nearer you are, the less time it has to get there.",
    "Defenders buzz, each in its own way. Three quick chirps mean that one "
    "beside you is about to take the ball. Step away at once.",
    "Tap the Space bar to push the ball ahead, the way you last moved. It "
    "rolls 3 squares and flutters. Without the ball you run faster. Run onto "
    "it, or press F, for fetch, when it is beside you.",
    "A defender who gets to the loose ball takes it. A shot that hits a "
    "defender flies off to the side. If it leaves the pitch, you get a "
    "kick-in there.",
    f"An attack may last {int(ATTACK)} seconds. The last five tick. Right in "
    "front of the goal, four quick chirps mean that the goalkeeper is coming "
    "for the ball. Shoot at once. Three squares away you are still safe.",
    "When the computer attacks, you are the goalkeeper. Its steps and the "
    "ball have the notes of the rows. A rising slide means that it is about "
    "to shoot. The kick is followed by the note of the part it flies to. "
    "Move there with Up or Down Arrow.",
    "To ask: S for the score, T for the time, G for the goal and the "
    "goalkeeper, D for the defenders, W for you and the ball, and K for "
    "numbers.",
    "Backspace or Grave, the key above Tab, says the last message again. "
    "Escape stops the game. F1 tells you what to do now.",
]
GUIDE = [
    "Start with Learn the sounds. Know the notes of the seven rows, and of "
    "the three parts of the goal: rows 3, 4 and 5.",
    "Penalties: there is nobody but the goalkeeper. Listen to its note. Hold "
    "the Space bar, choose another part with Up or Down Arrow, and let go on "
    "the bell.",
    "Empty pitch: run about and learn the notes. Try to push the ball and "
    "get it back.",
    "One defender standing still: walk around the defender. Then push the "
    "ball past it.",
    "Moving defenders: practice stepping away when you hear three chirps.",
    "Keep goal: the computer takes penalties, and you are the goalkeeper. "
    "Wait in the middle, and move when you hear the note.",
    "If your kicks always seem late, your headphones may add a delay. "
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


class App(GameMenu, Shell):
    NAME = "LED Soccer"
    VERSION = "1.6.0"                    # keep the same as pyproject.toml
    CHANNELS = {
        "player": "Player volume", "defender 0": "Defender volume",
        "defender 1": "Defender volume", "defender 2": "Defender volume",
        "keeper": "Goalkeeper volume", "warning": "Warning volume",
        "ball": "Ball volume", "clock": "Clock volume",
        "ticking": "Clock volume",
        "arcade": "Score volume"}
    ALWAYS = ("arcade", "ticking")       # what the original sounds like
    VOLUME_LINES = ("Player volume", "Defender volume", "Goalkeeper volume",
                    "Warning volume", "Ball volume", "Clock volume",
                    "Score volume")
    GAMES = {
        ORIGINAL: (THE_ORIGINAL,),
        EXTENDED: ("Play the computer", "Easy game",
                   "Challenge the computer", "Two players",
                   "Penalty shootout", "Custom game")}
    GAME_OPTIONS = {
        ORIGINAL: [*handheld.OPTIONS],
        EXTENDED: ["Difficulty", "Players", "Defenders",
                   "Minutes in a half", "Tied games",
                   "The computer's attacks", DRILLS]}
    OPTIONS = {
        **choices(GAMES), **handheld.OPTIONS,
        "Difficulty": (("easy", "standard", "challenging"), "standard"),
        "Players": ((ONE, TWO), ONE),
        "Defenders": (("1", "2", "3"), "2"),
        "Minutes in a half": (("1", "2", "3", "5", ONLY_KICKS), "3"),
        "Tied games": (("penalties", "end in a tie"), "penalties"),
        "The computer's attacks": ((KEEP, QUICK), KEEP),
        "Sound delay": (DELAYS, "none"),
        "Player volume": (VOLUMES, "80"),
        "Defender volume": (VOLUMES, "80"),
        "Goalkeeper volume": (VOLUMES, "80"),
        "Warning volume": (VOLUMES, "100"),
        "Ball volume": (VOLUMES, "100"),
        "Clock volume": (VOLUMES, "40"),
        "Score volume": (VOLUMES, "80")}
    PAGES = {
        DRILLS: ["Penalties", "Empty pitch", "One defender standing still",
                 "Moving defenders", "Keep goal", "Practice guide"],
        "Settings": ["Sound delay"],
        "Help": [LEARN, QUIZ, "How to play", HOW_EXTENDED,
                 "Full help page", "About"],
        "Game menu": ["Go on with the game", "Start this game again",
                      "Settings", "Help", "Leave the game"]}
    TEXTS = {
        "How to play": handheld.HELP, HOW_EXTENDED: HELP,
        "Practice guide": GUIDE,
        "About": [f"{NAME}, version {VERSION}. It plays like Mattel "
                  "Electronics Soccer of 1978, made again from its manual, "
                  "and has newer kinds of soccer too. It is fan-made and is "
                  "not connected with Mattel. The source code is at "
                  "github.com/krperry/led-soccer."]}
    RECORDS = {
        **handheld.RECORDS,
        "standard": "Most goals against the computer: {}",
        "easy": "Most goals in an easy game: {}",
        "challenge": "Most goals in a challenge game: {}"}
    HINT = ("Arrows: move   Hold Space: shoot   Tap: push   X: aim   "
            "F: take the ball   F1: help")
    NEW_HINT = HINT
    game: Game | None
    original: Handheld | None = None     # set while the original is played

    def __init__(self, **more):
        self.radar = [0.0, 0.0, 0.0]     # until each defender is heard
        self.radar_gap = self.keeper_wait = 0.0
        self.idle = 0.0                  # until you or the ball are heard
        self.held: list[int] = []        # arrow keys that are down
        self.result = ""                 # joined to the next message
        self.tell_score = False          # it changed since the last one
        self.record = ""
        self.restart = (Rules(), "", "")
        super().__init__(panel=Pitch, **more)

    # ---- starting --------------------------------------------------------
    def actions(self):
        c = self.chosen
        keep = c["The computer's attacks"] == KEEP

        def custom():
            minutes = c["Minutes in a half"]
            self.start(Rules(
                c["Difficulty"], int(c["Defenders"]),
                0 if minutes == ONLY_KICKS else 60.0 * int(minutes),
                c["Tied games"] == "penalties", c["Players"] == ONE, keep),
                "Custom game. ")

        def practice(drill, words, level="easy"):
            return lambda: self.start(Rules(level, drill=drill), words)
        return {
            "Play": self.play_chosen,
            THE_ORIGINAL: self.start_original,
            "Play the computer": lambda: self.start(
                Rules(solo=True, keep=keep), "You are Home. ", "standard"),
            "Easy game": lambda: self.start(
                Rules("easy", solo=True, keep=keep),
                "Easy game. You are Home. ", "easy"),
            "Challenge the computer": lambda: self.start(
                Rules("challenging", 3, solo=True, keep=keep),
                "Challenge game. You are Home. ", "challenge"),
            "Two players": lambda: self.start(Rules(), "Two players. "),
            "Penalty shootout": lambda: self.start(
                Rules(half_seconds=0, solo=True, keep=keep),
                "Penalty shootout, five kicks each. You are Home. "),
            "Custom game": custom,
            "Penalties": practice("penalties", "Penalties. "),
            "Empty pitch": practice("empty", "Empty pitch. "),
            "One defender standing still": practice(
                "one defender", "One defender standing still. "),
            "Moving defenders": practice(
                "defenders", "Moving defenders. ", c["Difficulty"]),
            "Keep goal": practice("keeper", "You are the goalkeeper. "),
            "Start this game again": lambda: (
                self.start_original() if self.original
                else self.start(*self.restart))}

    def start_original(self, seed=None):
        self.original = Handheld(self, self.rng.randrange(10 ** 9)
                                 if seed is None else seed)
        self.game, self.HINT = self.original.game, Handheld.HINT
        self.begin(self.original.ready_text())

    def start(self, rules, words="", record="", seed=None):
        self.original, self.HINT = None, self.NEW_HINT
        self.restart = (rules, words, record)
        self.record = record
        self.game = Game(rules, self.rng.randrange(10 ** 9) if seed is None
                         else seed)
        self.result, self.tell_score = "", False
        self.begin(words + self.turn_text())

    def try_out(self):
        self.start(Rules(), seed=1)
        self.game.begin()
        self.draw()
        self.start_original(seed=1)
        self.game.move((0, 1))

    # ---- keys ------------------------------------------------------------
    def ways(self):
        """What the arrow keys mean in this half."""
        right = self.game.way > 0
        return {pygame.K_UP: UP, pygame.K_DOWN: DOWN,
                pygame.K_LEFT: BACK if right else AHEAD,
                pygame.K_RIGHT: AHEAD if right else BACK}

    @or_original
    def game_key(self, key):
        g = self.game
        ask = {pygame.K_s: self.score_text, pygame.K_t: self.clock_text,
               pygame.K_g: self.goal_text, pygame.K_d: self.defenders_text,
               pygame.K_w: self.place_text,
               pygame.K_l: self.place_text, pygame.K_k: self.numbers_text}
        arrows = self.ways()
        if key in ask:
            if key == pygame.K_g:
                self.play("ball", "posts", side=self.side(GOAL), reach=10)
            self.say(ask[key]())
        elif g.state == OVER:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.leave_game()
        elif key not in (*arrows, pygame.K_SPACE, pygame.K_RETURN,
                         *TAKE, pygame.K_x):
            return
        elif g.computer_has_ball:
            self.keep_goal(key)
        elif key == pygame.K_x:
            g.next_aim()
        elif g.state == READY:
            if key in (pygame.K_SPACE, pygame.K_RETURN):
                self.be_quiet()
                g.begin()
            elif g.penalty and key in (pygame.K_UP, pygame.K_DOWN):
                g.turn_aim(arrows[key][1])
            else:
                self.play("player", "not_now")
        elif key in arrows:
            if key not in self.held:
                self.held.append(key)
            if g.state == METER:
                g.turn_aim(arrows[key][1])
                g.held = arrows[key]
            else:
                g.hold(arrows[key])
        elif key == pygame.K_SPACE:
            g.press_kick()
        elif key in TAKE:
            g.reach_ball()
        self.show_events()

    def keep_goal(self, key):
        if self.game.you_keep and key in (pygame.K_UP, pygame.K_DOWN):
            if key not in self.held:
                self.held.append(key)
            self.game.dive(1 if key == pygame.K_UP else -1)
        else:
            self.play("player", "not_now")

    @or_original
    def game_key_up(self, key):
        g = self.game
        if key in self.held:
            self.held.remove(key)
            last = self.ways()[self.held[-1]] if self.held else None
            if g.computer_has_ball:
                g.dive(last[1] if last else 0)
            else:
                g.hold(last)
        elif key == pygame.K_SPACE and not g.computer_has_ball:
            g.release(self.delay)
        self.show_events()

    @or_original
    def let_go(self):
        """A kick that was being held is taken back."""
        self.held = []
        if self.game:
            self.game.held = self.game.tapped = None
            self.game.keeper_way = 0
            if self.game.state == METER and not self.game.computer_has_ball:
                self.game.state = LIVE

    # ---- time ------------------------------------------------------------
    @or_original
    def busy(self):
        return self.game is not None and (
            self.game.state in MOVING or self.game.computer_has_ball)

    @property
    def quick_turn(self):
        """The computer attacks, and you do not want to keep goal."""
        return self.game.computer_has_ball and not self.game.you_keep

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

    def side(self, column):
        """How far to the right of the listener a column is.

        That is the player with the ball, or the goalkeeper if that is you.
        """
        g = self.game
        return g.way * (column - (GOAL if g.you_keep else g.place[0]))

    def listen_around(self, seconds):
        """The sounds that go on by themselves."""
        g = self.game
        self.radar_gap -= seconds
        self.idle -= seconds
        if self.idle <= 0:
            if g.state == LOOSE and not g.roll:
                self.idle = 0.35
                self.play("ball", "loose", g.ball[1],
                          side=self.side(g.ball[0]), reach=10)
            elif g.state == LIVE:
                self.idle = 0.6
                self.sound_player("dribble")
        if g.you_keep:                       # you know where you are
            return
        for number, defender in enumerate(g.defenders):
            self.radar[number] -= seconds
            if self.radar[number] <= 0 and self.radar_gap <= 0:
                # Never two at the same moment. Closer means more often.
                self.radar_gap = 0.1
                self.radar[number] = 0.25 + 0.12 * distance(
                    defender.place, g.place)
                self.play(f"defender {number}", "defender", number,
                          defender.place[1] - g.place[1],
                          side=self.side(defender.place[0]), reach=10)
        self.keeper_wait -= seconds
        if self.keeper_wait <= 0 and self.radar_gap <= 0:
            self.radar_gap = 0.1
            self.sound_keeper()

    def sound_keeper(self):
        g = self.game
        self.keeper_wait = 0.45 + 0.08 * (GOAL - g.place[0])
        if not g.you_keep:
            self.play("keeper", "keeper", g.keeper, side=self.side(GOAL),
                      reach=10)

    def sound_player(self, name):
        """The one with the ball, from the middle of the pitch or the goal.
        """
        g = self.game
        column, row = g.place
        if g.you_keep:
            self.play("player", name, row, side=self.side(column), reach=10)
        else:
            self.play("player", name, row, reach=5,
                      side=g.way * (column - COLUMNS // 2))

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
        self.idle, self.keeper_wait = 0.25, 0.35

    def on_step(self, place):
        self.idle = 0.6
        self.sound_player("step" if self.game.state == LIVE else "run")

    def on_edge(self):
        self.play("player", "edge")

    def on_bump(self):
        self.play("player", "bump")

    def on_defender(self, number):
        self.radar[number] = 0.0         # heard as soon as it moves

    def on_reach(self, number):
        if not self.game.you_keep:
            self.play("warning", "reach", reach=10, side=self.side(
                self.game.defenders[number].place[0]))

    def on_slip(self, number):
        if not self.game.you_keep:
            self.play("warning", "slip")

    def on_keeper(self, row):
        if self.game.you_keep:
            self.play("keeper", "keeper", row)
        else:
            self.sound_keeper()

    def on_claims(self):
        self.play("warning", "claims")

    def on_aim(self, row):
        self.play("ball", "aim", row)
        self.message = f"You aim at the {SPOT_NAMES[row]} part of the goal."

    def on_meter(self, level):
        if not self.game.computer_has_ball:
            self.play("ball", "meter", level, level == BEST)
        elif level == 1:
            self.play("warning", "draws_back")

    def on_push(self):
        self.idle = 0.35
        self.play("ball", "push")

    def on_shot(self, row, power):
        self.play("ball", "kick", row)
        self.message = f"A shot at the {SPOT_NAMES[row]} part of the goal."

    def on_ball(self, place):
        # The keeper's channel is quiet now, and the kick's note goes on.
        self.play("player", "ball", place[1], side=self.side(place[0]),
                  reach=10)

    def on_roll(self, place):
        self.idle = 0.2
        self.play("ball", "roll", place[1], side=self.side(place[0]),
                  reach=10)

    def on_weak(self):
        self.idle = 0.0
        self.message = "The shot was too weak."

    def on_block(self):
        self.idle = 0.2
        self.play("warning", "block")
        self.message = "A defender blocked the shot."

    def on_recover(self, place):
        self.play("ball", "recover")

    def on_stretch(self):
        self.play("player", "stretch")

    def on_hurry(self, left):
        self.play("clock", "hurry")

    def on_kick_in(self):
        self.play("arcade", "whistle")
        self.announce(0.3, "Off a defender, and out. "
                      + ("The computer has a kick-in."
                         if self.game.computer_has_ball else
                         f"Kick-in. {self.place_text()} Press Space to "
                         "start."), needed=True)

    # ---- how an attack ended ---------------------------------------------
    def on_goal(self):
        yours = not self.game.computer_has_ball
        self.play("arcade", "goal" if yours else "against")
        self.result += f"Goal for {self.who()}! "
        self.tell_score = not self.game.practice

    def on_save(self):
        self.play("arcade", "save")
        self.result += ("You saved it! " if self.game.you_keep else
                        "The goalkeeper saved it. ")

    def on_over(self):
        self.play("arcade", "over")
        self.result += "Too hard. The shot went over the goal. "

    def on_tackle(self, number):
        self.lose(f"Defender {number + 1} took the ball.")

    def on_cut_off(self):
        self.lose("A defender got to the ball.")

    def on_claimed(self):
        self.lose("The goalkeeper took the ball.")

    def on_too_slow(self):
        self.lose("The attack took too long.")

    def on_out(self):
        self.lose("The ball went out.", "out")

    def on_whistle(self):
        pass                             # on_half and on_game_over tell it

    def lose(self, words, sound="lost"):
        self.play("arcade", sound)
        if self.game.computer_has_ball and words != "The ball went out.":
            words = "Your side stopped the computer."
        self.result += words + " "

    def on_half(self):
        self.play("arcade", "half_time")
        self.result += "Half time. The sides change ends. "
        self.tell_score = True

    def on_shootout(self):
        self.play("arcade", "half_time")
        self.result += ("A tie after two halves. Penalties: five kicks each. "
                        )
        self.tell_score = True

    def on_next(self):
        if self.quick_turn:
            return                       # told together with how it ends
        self.held = []
        score = f"{self.score_text()} " if self.tell_score else ""
        self.announce(0.1, self.result + score + self.turn_text(),
                      needed=True)
        self.result, self.tell_score = "", False

    def on_game_over(self):
        g = self.game
        self.play("arcade", "full_time")
        winner = g.winner
        text = "A tie." if winner is None else f"{TEAMS[winner]} wins."
        if g.rules.solo and winner is not None:
            text = "You win!" if winner == 0 else "The computer wins."
        extra = (self.keep_record(self.record, g.scores[0]) if self.record
                 else "")
        self.announce(1.7, f"{self.result}Full time. {text} "
                      f"{self.score_text()}{extra} Press Enter for the menu.",
                      needed=True)

    # ---- words -----------------------------------------------------------
    def who(self):
        g = self.game
        if g.computer_has_ball:
            return "the computer"
        return "you" if g.solo or g.practice else TEAMS[g.team]

    def turn_text(self):
        g = self.game
        if g.you_keep:
            what = "shoots" if g.penalty else "attacks"
            where = "left" if g.way > 0 else "right"
            return (f"The computer {what}, from your {where}. You are the "
                    "goalkeeper. Up and Down Arrow move you.")
        if g.computer_has_ball:
            return "The computer attacks."
        whose = ("" if g.practice else "Your " if g.solo else
                 f"{TEAMS[g.team]}'s ")
        way = "right" if g.way > 0 else "left"
        if g.penalty:
            kick = f"{whose}penalty" if whose else "Penalty"
            return (f"{kick}, to the {way}. Press Space to start, then hold "
                    "it to shoot.")
        ball = f"{whose}ball. You attack" if whose else "You attack"
        return f"{ball} to the {way}. Press Space to start."

    def score_text(self):
        g = self.game
        if g.rules.drill == "keeper":
            t = g.tally[1]
            return f"{t.saved} of {plural(t.shots, 'shot')} saved."
        if g.practice:
            t = g.tally[0]
            return f"{plural(t.goals, 'goal')} from {plural(t.shots, 'shot')}."
        text = f"Home {g.scores[0]}, Visitor {g.scores[1]}."
        if g.shootout:
            text = "" if not g.rules.half_seconds else text + " "
            text += f"Penalties: Home {g.kick_goals[0]} of {g.kicks[0]}, "
            text += f"Visitor {g.kick_goals[1]} of {g.kicks[1]}."
        return text

    def clock_text(self):
        g = self.game
        if g.practice:
            return "There is no clock in practice."
        if g.shootout:
            return f"Penalties. {int(g.attack_clock + 0.99)} seconds to shoot."
        minutes, seconds = divmod(int(g.clock + 0.99), 60)
        parts = [plural(minutes, "minute")] if minutes else []
        if seconds or not minutes:
            parts.append(plural(seconds, "second"))
        return (f"Half {g.half}, {' '.join(parts)} left. "
                f"{plural(int(g.attack_clock + 0.99), 'second')} for this "
                "attack.")

    def way_text(self, place):
        """How to get from the listener to a place, as in the picture."""
        dx, dy = self.side(place[0]), place[1] - (
            self.game.keeper if self.game.you_keep else self.game.place[1])
        parts = [f"{abs(dx)} {'right' if dx > 0 else 'left'}"] if dx else []
        if dy:
            parts.append(f"{abs(dy)} {'up' if dy > 0 else 'down'}")
        return ", ".join(parts) or "right here"

    def defenders_text(self):
        parts = [f"Defender {n + 1}: {self.way_text(d.place)}."
                 for n, d in enumerate(self.game.defenders)]
        return " ".join(parts) or "No defenders."

    def goal_text(self):
        g = self.game
        where = "right" if g.way > 0 else "left"
        if g.you_keep:
            return (f"You are in the {SPOT_NAMES[g.keeper]} part of your "
                    "goal.")
        return (f"The goal is to the {where}, {GOAL - g.place[0]} away. The "
                f"goalkeeper is in the {SPOT_NAMES[g.keeper]} part. You aim "
                f"at the {SPOT_NAMES[g.aim]} part.")

    def place_text(self):
        g = self.game
        if g.you_keep:
            text = f"The attacker: {self.way_text(g.place)}."
        else:
            column = (g.place[0] if g.way > 0 else COLUMNS - 1 - g.place[0])
            text = (f"Column {column + 1} of {COLUMNS}, row "
                    f"{g.place[1] + 1} of {ROWS}.")
        if g.ball is not None:
            text += f" The ball: {self.way_text(g.ball)}."
        return text

    def numbers_text(self):
        teams = ([1] if self.game.rules.drill == "keeper" else
                 [0] if self.game.practice else [0, 1])
        return " ".join(
            f"{TEAMS[i]}: {plural(t.goals, 'goal')} from "
            f"{plural(t.shots, 'shot')}, {t.saved} saved, "
            f"{plural(t.lost, 'ball')} lost."
            for i, t in ((i, self.game.tally[i]) for i in teams))

    @or_original
    def go_on_text(self):
        return ("Press Enter for the menu." if self.game.state == OVER
                else self.turn_text())

    @or_original
    def score_line(self):
        if self.game.practice:
            return self.score_text()
        return f"{self.score_text()}   {self.clock_text()}"

    @or_original
    def prompt(self):
        g = self.game
        if g.state == OVER:
            return "Enter: menu"
        if g.you_keep:
            return "You keep goal   Up, Down: move"
        if g.computer_has_ball:
            return "The computer attacks"
        return {READY: "Space: start",
                LIVE: ("X or Up, Down: aim   Hold Space: shoot"
                       if g.penalty else
                       "Arrows: move   Hold Space: shoot"),
                METER: "Up, Down: aim   Let go on the marked light",
                LOOSE: "Run to the ball"}.get(g.state, "")

    @or_original
    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "The game is over. Press Enter for the menu."
        if g.you_keep:
            return ("You are the goalkeeper. After the kick you hear the note "
                    "of the row where the ball will go. Move there with Up "
                    "or Down Arrow.")
        if g.computer_has_ball:
            return "The computer attacks. Wait a moment."
        way = "Right" if g.way > 0 else "Left"
        return {
            READY: "Press the Space bar to start.",
            METER: "Up and Down Arrow change your aim. Let go of the Space "
                   "bar on the note with a bell in it.",
            LOOSE: "Run to the fluttering ball with the arrow keys. F takes "
                   "it when it is beside you.",
        }.get(g.state, (
            "Listen to the goalkeeper. Aim at another part of the goal with "
            "Up or Down Arrow. Then hold the Space bar, and let go on the "
            "bell." if g.penalty else
            f"Move with the arrow keys. {way} Arrow goes toward the goal. "
            "Tap the Space bar to push the ball ahead. Hold it to shoot, and "
            "let go on the bell. X changes your aim."))

    # ---- the sound lessons -----------------------------------------------
    def learn_items(self):
        """Every sound: its name, channel, maker, details and side."""
        if self.game_type == ORIGINAL:
            return Handheld.learn_items()
        items = [(f"Your step in row {row + 1}" + {
            0: ", at the bottom", MIDDLE: ", in the middle",
            ROWS - 1: ", at the top"}.get(row, ""),
            "player", "step", (row,), 0) for row in range(ROWS)]
        items += [(f"Your step in the {words}", "player", "step", (MIDDLE,),
                   (side, 5)) for side, words in (
                       (-5, "leftmost column"), (5, "rightmost column"))]
        items += [(f"The goalkeeper in the {SPOT_NAMES[row]} part, to the "
                   "right", "keeper", "keeper", (row,), (5, 10))
                  for row in SPOTS]
        items += [(f"You aim at the {SPOT_NAMES[row]} part", "ball", "aim",
                   (row,), 0) for row in SPOTS]
        items += [(f"A shot at the {SPOT_NAMES[row]} part", "ball", "kick",
                   (row,), 0) for row in SPOTS]
        for number in range(3):
            for side, above, words in (
                    (0, 2, "2 rows above you"), (0, -2, "2 rows below you"),
                    (-4, 0, "4 columns to your left"),
                    (4, 0, "4 columns to your right")):
                items.append((f"Defender {number + 1}, {words}",
                              f"defender {number}", "defender",
                              (number, above), (side, 10)))
        return items + [
            ("A defender is about to take the ball: step away", "warning",
             "reach", (), 0),
            ("The defender missed you", "warning", "slip", (), 0),
            ("The goalkeeper comes for the ball: shoot", "warning", "claims",
             (), 0),
            ("You run without the ball", "player", "run", (MIDDLE,), 0),
            ("You bump into a defender", "player", "bump", (), 0),
            ("The edge of the pitch", "player", "edge", (), 0),
            ("Power, not enough", "ball", "meter", (4, False), 0),
            ("Power, the hardest safe shot", "ball", "meter", (BEST, True),
             0),
            ("Power, too much", "ball", "meter", (10, False), 0),
            ("You push the ball ahead", "ball", "push", (), 0),
            ("The ball rolls in the middle row", "ball", "roll", (MIDDLE,),
             0),
            ("The ball lies free in the bottom row", "ball", "loose", (0,),
             0),
            ("The ball lies free in the top row", "ball", "loose",
             (ROWS - 1,), 0),
            ("You have the ball again", "ball", "recover", (), 0),
            ("The ball is too far away to take", "player", "stretch", (), 0),
            ("A defender blocks the shot", "warning", "block", (), 0),
            ("The shot flies past the middle row", "player", "ball",
             (MIDDLE,), 0),
            ("The computer is about to shoot", "warning", "draws_back", (),
             0),
            ("The goal, when you press G", "ball", "posts", (), 0),
            ("The last seconds of an attack", "clock", "hurry", (), 0),
            ("A goal", "arcade", "goal", (), 0),
            ("A goal for the computer", "arcade", "against", (), 0),
            ("The goalkeeper saves", "arcade", "save", (), 0),
            ("The shot goes over the goal", "arcade", "over", (), 0),
            ("You lose the ball", "arcade", "lost", (), 0),
            ("The ball goes out", "arcade", "out", (), 0),
            ("An attack starts", "arcade", "whistle", (), 0),
            ("Half time", "arcade", "half_time", (), 0),
            ("Full time", "arcade", "full_time", (), 0)]

    # ---- picture ---------------------------------------------------------
    @or_original
    def board_view(self):
        g = self.game
        return (g.state, g.place, g.ball, g.power, g.keeper,
                g.keeper_claim > 0, g.way, g.team, g.half, g.shootout,
                None if g.computer_has_ball and g.state == METER else g.aim,
                int(g.clock + 0.99), int(g.attack_clock + 0.99),
                tuple(g.scores), tuple(g.kick_goals), tuple(g.kicks),
                tuple((d.place, d.reach > 0) for d in g.defenders))

    @or_original
    def draw_board(self, surface):
        self.panel.draw(surface, self.game)


if __name__ == "__main__":
    shell.main(App)
