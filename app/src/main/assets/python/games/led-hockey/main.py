"""LED Hockey, for blind and sighted players. Run: uv run main.py"""
import functools

import pygame

import handheld
import shell
from game import (AHEAD, ATTACK, BACK, BEST, COLUMNS, DOWN, FACE, GOAL,
                  LIVE, LOOSE, METER, MIDDLE, MOVING, OVER, POWER_PLAY,
                  READY, ROWS, SPOTS, TEAMS, UP, Game, Rules, distance)
from gamemenu import (DRILLS, EXTENDED, HOW_EXTENDED, ORIGINAL,
                      THE_ORIGINAL, GameMenu, choices)
from handheld import (HOW_ORIGINAL, LENGTH, LENGTHS, MEN, STEALS,
                      Handheld)
from picture import Rink
from shell import LEARN, ON_OFF, QUIZ, VOLUMES, Shell, plural

TAKE = pygame.K_f, pygame.K_p          # the left hand is free for the first one
DELAYS = ("none", "50", "100", "150", "200", "250", "300")
KEEP, QUICK = "you are the goalie", "quick"
ONE, TWO = "you and the computer", "two players"
SPOT_NAMES = {2: "low", 3: "middle", 4: "high"}

HELP = [
    "Skate past the defenders and shoot past the goalie. The sides attack in "
    "turn. The most goals win after three periods.",
    "Each period starts with a face-off, and so does play after a goal. "
    "Press the Space bar. Then wait for the clack of the puck, and press "
    "Space again at once. If you are faster than the other side, you attack. "
    "Too early gives them the puck.",
    "The arrow keys skate. You get faster if you keep going the same way. "
    "The game tells you whether you attack to the right or to the left. The "
    "sides change ends after each period.",
    "The rink has 9 columns from left to right, and 7 rows. Each row has a "
    "note. Higher notes are higher up in the picture.",
    "To shoot, hold the Space bar and let go. The notes rise with the power. "
    "The bell on light 8 is the hardest shot that stays low. After that, the "
    "puck flies against the glass and comes back.",
    "The net has three parts: low, middle and high. X changes your aim. "
    "While you hold the Space bar, Up and Down Arrow change it too. If your "
    "angle to that part is too sharp, you hit the post.",
    "The goalie is a double knock with the note of its row. Aim at a part "
    "where it is not. It holds soft shots, but hard ones jump back from its "
    "pads. Then you can shoot again.",
    "B changes to a bank shot: off the upper board, then off the lower "
    "board, then straight again. The goalie cannot tell where it goes until "
    "it has hit the board. You also get around defenders that way.",
    "Defenders buzz, each in its own way. Three quick chirps mean that one "
    "beside you is about to check you. Step away, or the puck comes loose.",
    "A loose puck hisses. Run onto it, or press F, for fetch, when it is "
    "beside you. Tap the Space bar to push the puck 3 squares ahead. It "
    "bounces once from the boards. A defender who gets to it takes it.",
    "A defender may check you only from the front. From the side or from "
    f"behind it is a penalty, and you have a power play for "
    f"{int(POWER_PLAY)} seconds: one defender less.",
    "There is a way around behind the net. Skate along row 2 or row 6 until "
    "you are beside the net. Then Up or Down Arrow takes you around it, and "
    "you come out on the other side. The goalie follows you.",
    f"An attack may last {int(ATTACK)} seconds. The last five tick. Near the "
    "net, four quick chirps mean that the goalie comes for the puck. Shoot "
    "at once, or get away.",
    "When the computer attacks, you are the goalie. A rising slide means "
    "that it is about to shoot. The shot is followed by the note of the part "
    "it goes to. Move there with Up or Down Arrow. Off the boards, the note "
    "comes after the bounce.",
    "To ask: S for the score, T for the time and a power play, G for the net "
    "and the goalie, D for the defenders, W for you and the puck, and K for "
    "numbers.",
    "Backspace or Grave, the key above Tab, says the last message again. "
    "Escape stops the game. F1 tells you what to do now.",
]
GUIDE = [
    "Start with Learn the sounds. Know the notes of the seven rows, and of "
    "the three parts of the net: rows 3, 4 and 5.",
    "Reading the goalie: you stand still and shoot. Listen to the knocks. "
    "Hold the Space bar, choose another part with Up or Down Arrow, and let "
    "go on the bell.",
    "Empty ice: skate about and learn the notes. Try the way behind the net.",
    "Catching the puck: it slides already when you start. Follow its hiss "
    "and get it.",
    "Bank shots: three defenders stand in front of you. Press B, and shoot "
    "around them off a board.",
    "Moving defenders: practice stepping away when you hear three chirps.",
    "Power play: the same, with one defender in the penalty box.",
    "Face-offs: press Space, wait for the clack, and press Space again.",
    "Keep goal: the computer shoots, and you are the goalie. Wait in the "
    "middle, and move when you hear the note.",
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
    NAME = "LED Hockey"
    VERSION = "1.7.0"                    # keep the same as pyproject.toml
    CHANNELS = {
        "player": "Player volume", "defender 0": "Defender volume",
        "defender 1": "Defender volume", "defender 2": "Defender volume",
        "goalie": "Goalie volume", "warning": "Warning volume",
        "puck": "Puck volume", "clock": "Clock volume",
        "arcade": "Score volume"}
    VOLUME_LINES = ("Player volume", "Defender volume", "Goalie volume",
                    "Warning volume", "Puck volume", "Clock volume",
                    "Score volume")
    GAMES = {
        ORIGINAL: (THE_ORIGINAL,),
        EXTENDED: ("Play the computer", "Easy game",
                   "Challenge the computer", "Two players", "Custom game")}
    GAME_OPTIONS = {
        ORIGINAL: [SPEED, MEN, LENGTH, STEALS],
        EXTENDED: ["Difficulty", "Players", "Defenders",
                   "Minutes in a period", "Tied games", "Penalties",
                   "The way behind the net", DRILLS]}
    OPTIONS = {
        **choices(GAMES),
        SPEED: (("1", "2", "slow"), "1"),
        MEN: (("3", "2", "1"), "3"),
        LENGTH: (tuple(LENGTHS), "2 and a half minutes"),
        STEALS: (ON_OFF, "on"),
        "Difficulty": (("easy", "standard", "challenging"), "standard"),
        "Players": ((ONE, TWO), ONE),
        "Defenders": (("1", "2", "3"), "2"),
        "Minutes in a period": (("1", "2", "3", "5"), "2"),
        "Tied games": (("overtime", "end in a tie"), "overtime"),
        "Penalties": (ON_OFF, "on"),
        "The way behind the net": (("open", "closed"), "open"),
        "The computer's attacks": ((KEEP, QUICK), KEEP),
        "Sound delay": (DELAYS, "none"),
        "Player volume": (VOLUMES, "80"),
        "Defender volume": (VOLUMES, "80"),
        "Goalie volume": (VOLUMES, "80"),
        "Warning volume": (VOLUMES, "100"),
        "Puck volume": (VOLUMES, "100"),
        "Clock volume": (VOLUMES, "40"),
        "Score volume": (VOLUMES, "80")}
    PAGES = {
        DRILLS: [
            "Reading the goalie", "Empty ice", "Catching the puck",
            "Bank shots", "Moving defenders", "Power play", "Face-offs",
            "Keep goal", "Practice guide"],
        "Settings": ["The computer's attacks", "Sound delay"],
        "Help": [LEARN, QUIZ, HOW_ORIGINAL, HOW_EXTENDED,
                 "Full help page", "About"],
        "Game menu": ["Go on with the game", "Start this game again",
                      "Settings", "Help", "Leave the game"]}
    TEXTS = {
        HOW_ORIGINAL: handheld.HELP, HOW_EXTENDED: HELP,
        "Practice guide": GUIDE,
        "About": [f"{NAME}, version {VERSION}. Mattel Electronics Hockey "
                  "of 1978, made again from its manual, and a new hockey "
                  "game. It is fan-made and is not connected with Mattel. The "
                  "source code is at github.com/krperry/led-hockey."]}
    RECORDS = {
        "original 1": "Most goals of a team, speed 1: {}",
        "original 2": "Most goals of a team, speed 2: {}",
        "standard": "Most goals against the computer: {}",
        "easy": "Most goals in an easy game: {}",
        "challenge": "Most goals in a challenge game: {}"}
    HINT = ("Arrows: skate   Hold Space: shoot   Tap: push   X: aim   "
            "B: bank   F: take the puck   F1: help")
    NEW_HINT = HINT
    game: Game | None
    original: Handheld | None = None     # set while the original is played

    def __init__(self, **more):
        self.radar = [0.0, 0.0, 0.0]     # until each defender is heard
        self.radar_gap = self.goalie_wait = 0.0
        self.idle = 0.0                  # until you or the puck are heard
        self.held: list[int] = []        # arrow keys that are down
        self.result = ""                 # joined to the next message
        self.tell_score = False          # it changed since the last one
        self.record = ""
        self.restart = (Rules(), "", "")
        super().__init__(panel=Rink, **more)

    # ---- starting --------------------------------------------------------
    def actions(self):
        c = self.chosen
        keep = c["The computer's attacks"] == KEEP

        def custom():
            self.start(Rules(
                c["Difficulty"], int(c["Defenders"]),
                60.0 * int(c["Minutes in a period"]),
                c["Tied games"] == "overtime", c["Penalties"] == "on",
                c["The way behind the net"] == "open", c["Players"] == ONE,
                keep), "Custom game. ")

        def practice(drill, words, level="easy"):
            return lambda: self.start(Rules(level, drill=drill), words)
        return {
            "Play": self.play_chosen,
            THE_ORIGINAL: lambda: self.start_original(c[SPEED]),
            "Play the computer": lambda: self.start(
                Rules(solo=True, keep=keep), "You are Home. ", "standard"),
            "Easy game": lambda: self.start(
                Rules("easy", solo=True, keep=keep),
                "Easy game. You are Home. ", "easy"),
            "Challenge the computer": lambda: self.start(
                Rules("challenging", 3, solo=True, keep=keep),
                "Challenge game. You are Home. ", "challenge"),
            "Two players": lambda: self.start(Rules(), "Two players. "),
            "Custom game": custom,
            "Reading the goalie": practice("shots", "Reading the goalie. "),
            "Empty ice": practice("skating", "Empty ice. "),
            "Catching the puck": practice("puck", "Catching the puck. "),
            "Bank shots": practice("banks", "Bank shots. "),
            "Moving defenders": practice(
                "defenders", "Moving defenders. ", c["Difficulty"]),
            "Power play": practice("power", "Power play. ", c["Difficulty"]),
            "Face-offs": practice("draws", "Face-offs. ", c["Difficulty"]),
            "Keep goal": practice("goalie", "You are the goalie. "),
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
        self.game = Game(rules, self.rng.randrange(10 ** 9) if seed is None
                         else seed)
        self.result, self.tell_score = "", False
        self.begin(words + self.turn_text())

    def try_out(self):
        self.start(Rules(), seed=1)
        self.game.begin()

    # ---- keys ------------------------------------------------------------
    def ways(self):
        """What the arrow keys mean in this period."""
        right = self.game.way > 0
        return {pygame.K_UP: UP, pygame.K_DOWN: DOWN,
                pygame.K_LEFT: BACK if right else AHEAD,
                pygame.K_RIGHT: AHEAD if right else BACK}

    @or_original
    def game_key(self, key):
        g = self.game
        ask = {pygame.K_s: self.score_text, pygame.K_t: self.clock_and_power,
               pygame.K_g: self.net_text, pygame.K_d: self.defenders_text,
               pygame.K_w: self.place_text,
               pygame.K_l: self.place_text, pygame.K_n: self.power_text,
               pygame.K_k: self.numbers_text}
        arrows = self.ways()
        if key in ask:
            if key == pygame.K_g:
                self.play("puck", "posts", side=self.side(GOAL), reach=8)
            self.say(ask[key]())
        elif g.state == OVER:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.leave_game()
        elif g.state == FACE:
            self.face_key(key)
        elif key not in (*arrows, pygame.K_SPACE, pygame.K_RETURN,
                         *TAKE, pygame.K_x, pygame.K_b):
            return
        elif g.computer_has_puck:
            self.keep_goal(key)
        elif key == pygame.K_x:
            g.next_aim()
        elif key == pygame.K_b:
            g.next_bank()
        elif g.state == READY:
            if key in (pygame.K_SPACE, pygame.K_RETURN):
                self.be_quiet()
                g.begin()
            elif g.standing and key in (pygame.K_UP, pygame.K_DOWN):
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
            g.press_shot()
        elif key in TAKE:
            g.reach_puck()
        self.show_events()

    def face_key(self, key):
        """At a face-off two players have a key each."""
        if self.game.solo:
            if key in (pygame.K_SPACE, *TAKE):
                self.game.draw_puck(0)
        elif key in (pygame.K_q, pygame.K_p):
            self.game.draw_puck(0 if key == pygame.K_q else 1)

    def keep_goal(self, key):
        if self.game.you_keep and key in (pygame.K_UP, pygame.K_DOWN):
            if key not in self.held:
                self.held.append(key)
            self.game.keep(1 if key == pygame.K_UP else -1)
        else:
            self.play("player", "not_now")

    @or_original
    def game_key_up(self, key):
        g = self.game
        if key in self.held:
            self.held.remove(key)
            last = self.ways()[self.held[-1]] if self.held else None
            if g.computer_has_puck:
                g.keep(last[1] if last else 0)
            else:
                g.hold(last)
        elif key == pygame.K_SPACE and not g.computer_has_puck:
            g.release(self.delay)
        self.show_events()

    @or_original
    def let_go(self):
        """A shot that was being held is taken back."""
        self.held = []
        if self.game:
            self.game.held = self.game.tapped = None
            self.game.goalie_way = 0
            if self.game.state == METER and not self.game.computer_has_puck:
                self.game.state = LIVE

    # ---- time ------------------------------------------------------------
    @or_original
    def busy(self):
        return self.game is not None and (
            self.game.state in (FACE, *MOVING)
            or self.game.computer_has_puck)

    @property
    def quick_turn(self):
        """The computer attacks, and you do not want to keep goal."""
        return self.game.computer_has_puck and not self.game.you_keep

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

        That is the skater with the puck, or the goalie if that is you.
        """
        g = self.game
        return g.way * (column - (GOAL if g.you_keep else g.place[0]))

    def listen_around(self, seconds):
        """The sounds that go on by themselves."""
        g = self.game
        self.radar_gap -= seconds
        self.idle -= seconds
        if self.idle <= 0:
            if g.state == LOOSE and not g.slide:
                self.idle = 0.35
                self.play("puck", "loose", g.puck[1],
                          side=self.side(g.puck[0]), reach=8)
            elif g.state == LIVE:
                self.idle = 0.6
                self.sound_player("glide")
        if g.you_keep:                       # you know where you are
            return
        for defender in g.defenders:
            number = defender.number
            self.radar[number] -= seconds
            if self.radar[number] <= 0 and self.radar_gap <= 0:
                # Never two at the same moment. Closer means more often.
                self.radar_gap = 0.1
                self.radar[number] = 0.25 + 0.12 * distance(
                    defender.place, g.place)
                self.play(f"defender {number}", "defender", number,
                          defender.place[1] - g.place[1],
                          side=self.side(defender.place[0]), reach=8)
        self.goalie_wait -= seconds
        if self.goalie_wait <= 0 and self.radar_gap <= 0:
            self.radar_gap = 0.1
            self.sound_goalie()

    def sound_goalie(self):
        g = self.game
        self.goalie_wait = 0.45 + 0.08 * (GOAL - g.place[0])
        if not g.you_keep:
            self.play("goalie", "goalie", g.goalie, side=self.side(GOAL),
                      reach=8)

    def sound_player(self, name):
        """The one with the puck, from the middle of the rink or the net."""
        g = self.game
        column, row = g.place
        if g.you_keep:
            self.play("player", name, row, side=self.side(column), reach=8)
        else:
            self.play("player", name, row, reach=4,
                      side=g.way * (column - COLUMNS // 2))

    # ---- what happened ---------------------------------------------------
    @or_original
    def show_events(self):
        for kind, *details in self.game.take_events() if self.game else ():
            handler = getattr(self, "on_" + kind.replace(" ", "_"), None)
            if handler:
                handler(*details)

    def on_face_off(self):
        self.message = "Wait for the puck."
        self.play("arcade", "get_set")

    def on_drop(self):
        self.message = "Now!"
        self.play("arcade", "drop")

    def on_draw(self, winner, early):
        g = self.game
        mine = g.solo and winner == 0
        self.play("arcade", "lost" if g.solo and not mine else "won")
        if g.solo:
            text = ("You won the face-off. " if mine else
                    "Too early. The computer wins the face-off. " if early
                    else "The computer was faster. ")
        else:
            text = f"{TEAMS[winner]} wins the face-off. "
            if early:
                text = f"{TEAMS[1 - winner]} was too early. {text}"
        self.result += text

    def on_start(self):
        self.play("arcade", "whistle")
        self.radar = [0.3, 0.45, 0.6]
        self.idle, self.goalie_wait = 0.25, 0.35

    def on_step(self, place):
        self.idle = 0.6
        self.sound_player("step" if self.game.state == LIVE else "skate")

    def on_edge(self):
        self.play("player", "edge")

    def on_bump(self):
        self.play("player", "bump")

    def on_defender(self, number):
        self.radar[number] = 0.0         # heard as soon as it moves

    def on_reach(self, number):
        if not self.game.you_keep:
            place = next(d.place for d in self.game.defenders
                         if d.number == number)
            self.play("warning", "reach", side=self.side(place[0]), reach=8)

    def on_slip(self, number):
        if not self.game.you_keep:
            self.play("warning", "slip")

    def on_check(self, number):
        self.play("warning", "check")
        self.message = f"Defender {number + 1} checks you. The puck is loose."

    def on_penalty(self, number):
        self.play("arcade", "penalty")
        g = self.game
        whose = ("The computer has" if g.computer_has_puck else
                 f"{TEAMS[g.team]} has" if not g.solo and not g.practice
                 else "You have")
        self.held = []
        self.announce(0.8, f"Penalty for defender {number + 1}. {whose} a "
                      f"power play, {int(POWER_PLAY)} seconds."
                      + ("" if g.computer_has_puck else
                         " Press Space to go on."), needed=True)

    def on_power_ends(self):
        self.play("clock", "power_ends")

    def on_full_strength(self):
        self.play("clock", "full_strength")
        self.message = "The power play is over."

    def on_goalie(self, row):
        if self.game.you_keep:
            self.play("goalie", "goalie", row)
        else:
            self.sound_goalie()

    def on_comes_out(self):
        self.play("warning", "comes_out")

    def on_poke(self):
        self.play("warning", "poke")
        self.message = "The goalie poked the puck away."

    def on_aim(self, row):
        self.play("puck", "aim", row)
        self.message = f"You aim at the {SPOT_NAMES[row]} part of the net."

    def on_bank(self, bank):
        self.play("puck", "bank", bank)
        self.message = {0: "A straight shot.",
                        1: "A bank shot off the upper board.",
                        -1: "A bank shot off the lower board."}[bank]

    def on_no_angle(self):
        self.play("player", "not_now")
        self.message = "You cannot shoot from behind the net."

    def on_meter(self, level):
        if not self.game.computer_has_puck:
            self.play("puck", "meter", level, level == BEST)
        elif level == 1:
            self.play("warning", "winds_up")

    def on_push(self):
        self.idle = 0.35
        self.play("puck", "push")

    def on_shot(self, row, power):
        self.play("puck", "shot", row)
        self.message = ("A bank shot." if row is None else
                        f"A shot at the {SPOT_NAMES[row]} part of the net.")

    def on_banked(self, row):
        self.play("puck", "banked", row)

    def on_puck(self, place):
        # The skater's channel is quiet now, and the shot's note goes on.
        self.play("player", "puck", place[1], side=self.side(place[0]),
                  reach=8)

    def on_slide(self, place):
        self.idle = 0.2
        self.play("puck", "glassy", place[1], side=self.side(place[0]),
                  reach=8)

    def on_boards(self, place):
        self.play("warning", "boards", side=self.side(place[0]), reach=8)

    def on_rebound(self, place):
        self.idle = 0.12

    def on_weak(self):
        self.idle = 0.0
        self.message = "The shot was too weak."

    def on_block(self):
        self.idle = 0.2
        self.play("warning", "block")
        self.message = "A defender blocked the shot."

    def on_glass(self):
        self.play("arcade", "glass")
        self.message = "Too hard. It hit the glass."

    def on_post(self):
        self.play("arcade", "post")
        self.message = "The angle was too sharp. It hit the post."

    def on_pads(self):
        self.play("arcade", "pads")
        self.message = "Off the pads! The puck is loose."

    def on_recover(self, place):
        self.play("puck", "recover")

    def on_stretch(self):
        self.play("player", "stretch")

    def on_hurry(self, left):
        self.play("clock", "hurry")

    # ---- how an attack ended ---------------------------------------------
    def on_goal(self):
        yours = not self.game.computer_has_puck
        self.play("arcade", "goal" if yours else "against")
        self.result += f"Goal for {self.who()}! "
        self.tell_score = not self.game.practice

    def on_save(self):
        self.play("arcade", "save")
        self.result += ("You saved it! " if self.game.you_keep else
                        "The goalie held it. ")

    def on_missed(self):
        """In practice: the shot jumped back, or never got there."""
        text = self.message
        if self.game.you_keep and "pads" in text:
            text = "You saved it!"
        self.result += f"{text.replace(' The puck is loose.', '')} "

    def on_cut_off(self):
        self.lose("A defender has the puck.")

    def on_too_slow(self):
        self.lose("The attack took too long.")

    def on_horn(self):
        self.play("arcade", "horn")

    def lose(self, words):
        self.play("arcade", "lost")
        if self.game.computer_has_puck:
            words = "Your side stopped the computer."
        self.result += words + " "

    def on_period(self, number):
        name = "Overtime! The next goal wins." if number > 3 else (
            f"Period {number}.")
        self.result += ("End of the period. The sides change ends. "
                        f"{name} ")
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
        self.play("arcade", "horn")
        winner = g.winner
        text = "A tie." if winner is None else f"{TEAMS[winner]} wins."
        if g.rules.solo and winner is not None:
            text = "You win!" if winner == 0 else "The computer wins."
        extra = (self.keep_record(self.record, g.scores[0]) if self.record
                 else "")
        self.announce(1.2, f"{self.result}The game is over. {text} "
                      f"{self.score_text()}{extra} Press Enter for the menu.",
                      needed=True)

    # ---- words -----------------------------------------------------------
    def who(self):
        g = self.game
        if g.computer_has_puck:
            return "the computer"
        return "you" if g.solo or g.practice else TEAMS[g.team]

    def turn_text(self):
        g = self.game
        if g.face:
            if g.solo:
                return ("Face-off. Press Space. When the puck drops, press "
                        "it again.")
            return ("Face-off. Press Space. When the puck drops, Home "
                    "presses Q and Visitor presses P.")
        if g.you_keep:
            what = "shoots" if g.only_shots else "attacks"
            where = "left" if g.way > 0 else "right"
            return (f"The computer {what}, from your {where}. You are the "
                    "goalie. Up and Down Arrow move you.")
        if g.computer_has_puck:
            return "The computer attacks."
        way = "right" if g.way > 0 else "left"
        extra = (" You have a power play." if g.power_play > 0 else "")
        if g.standing:
            return (f"{self.place_text()} The net is to the {way}. Press "
                    "Space to start, then hold it to shoot.")
        whose = ("" if g.practice else "Your puck. " if g.solo else
                 f"{TEAMS[g.team]}'s puck. ")
        return (f"{whose}You attack to the {way}.{extra} Press Space to "
                "start.")

    def score_text(self):
        g = self.game
        if g.rules.drill == "draws":
            won, lost = g.tally[0].draws, g.tally[1].draws
            return f"{won} of {plural(won + lost, 'face-off')} won."
        if g.rules.drill == "goalie":
            t = g.tally[1]
            return f"{t.saved} of {plural(t.shots, 'shot')} saved."
        if g.practice:
            t = g.tally[0]
            return f"{plural(t.goals, 'goal')} from {plural(t.shots, 'shot')}."
        return f"Home {g.scores[0]}, Visitor {g.scores[1]}."

    def clock_text(self):
        g = self.game
        if g.practice:
            return "There is no clock in practice."
        minutes, seconds = divmod(int(g.clock + 0.99), 60)
        parts = [plural(minutes, "minute")] if minutes else []
        if seconds or not minutes:
            parts.append(plural(seconds, "second"))
        name = f"Period {g.period}" if g.period < 4 else "Overtime"
        text = f"{name}, {' '.join(parts)} left."
        if not g.face:
            text += (f" {plural(int(g.attack_clock + 0.99), 'second')} for "
                     "this attack.")
        return text

    def clock_and_power(self):
        """The time, and any power play that is left."""
        return (f"{self.clock_text()} {self.power_text()}"
                if any(left > 0 for left in self.game.power)
                else self.clock_text())

    def power_text(self):
        """Every power play that is left, whoever attacks now."""
        g = self.game
        names = ("You have", "The computer has") if g.solo else (
            ("You have", "") if g.practice else
            ("Home has", "Visitor has"))
        texts = [f"{names[team]} {plural(int(left + 0.99), 'second')} of "
                 "power play left." for team, left in enumerate(g.power)
                 if left > 0]
        return " ".join(texts) or "No power play."

    def way_text(self, place):
        """How to get from the listener to a place, as in the picture."""
        dx, dy = self.side(place[0]), place[1] - (
            self.game.goalie if self.game.you_keep else self.game.place[1])
        parts = [f"{abs(dx)} {'right' if dx > 0 else 'left'}"] if dx else []
        if dy:
            parts.append(f"{abs(dy)} {'up' if dy > 0 else 'down'}")
        return ", ".join(parts) or "right here"

    def defenders_text(self):
        parts = [f"Defender {d.number + 1}: {self.way_text(d.place)}."
                 for d in self.game.defenders]
        if self.game.boxed:
            parts.append(f"Defender {self.game.boxed.number + 1} is in the "
                         "penalty box.")
        return " ".join(parts) or "No defenders."

    def net_text(self):
        g = self.game
        where = "right" if g.way > 0 else "left"
        if g.you_keep:
            return (f"You are in the {SPOT_NAMES[g.goalie]} part of your "
                    "net.")
        how = {0: "", 1: ", off the upper board",
               -1: ", off the lower board"}[g.bank]
        return (f"The net is to the {where}, {GOAL - g.place[0]} away. The "
                f"goalie is in the {SPOT_NAMES[g.goalie]} part. You aim at "
                f"the {SPOT_NAMES[g.aim]} part{how}.")

    def place_text(self):
        g = self.game
        if g.you_keep:
            text = f"The attacker: {self.way_text(g.place)}."
        else:
            column = (g.place[0] if g.way > 0 else COLUMNS - 1 - g.place[0])
            text = (f"Column {column + 1} of {COLUMNS}, row "
                    f"{g.place[1] + 1} of {ROWS}.")
            if g.place[0] == GOAL:
                text += " You are beside the net, behind the line."
        if g.puck is not None:
            text += f" The puck: {self.way_text(g.puck)}."
        return text

    def numbers_text(self):
        teams = ([1] if self.game.rules.drill == "goalie" else
                 [0] if self.game.practice else [0, 1])
        return " ".join(
            f"{TEAMS[i]}: {plural(t.goals, 'goal')} from "
            f"{plural(t.shots, 'shot')}, {t.saved} saved, "
            f"{plural(t.lost, 'puck')} lost, "
            f"{plural(t.draws, 'face-off')} won."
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
        if g.state == FACE:
            keys = "Space" if g.solo else "Home: Q   Visitor: P"
            return f"NOW!   {keys}" if g.dropped else "Wait for the puck"
        if g.you_keep:
            return "You are the goalie   Up, Down: move"
        if g.computer_has_puck:
            return "The computer attacks"
        return {READY: "Space: start",
                LIVE: ("X or Up, Down: aim   Hold Space: shoot"
                       if g.standing else
                       "Arrows: skate   Hold Space: shoot"),
                METER: "Up, Down: aim   Let go on the marked light",
                LOOSE: "Skate to the puck"}.get(g.state, "")

    @or_original
    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "The game is over. Press Enter for the menu."
        if g.state == FACE or g.face:
            return self.turn_text()
        if g.you_keep:
            return ("You are the goalie. After the shot you hear the note of "
                    "the row where the puck will go. Move there with Up or "
                    "Down Arrow.")
        if g.computer_has_puck:
            return "The computer attacks. Wait a moment."
        way = "Right" if g.way > 0 else "Left"
        return {
            READY: "Press the Space bar to start.",
            METER: "Up and Down Arrow change your aim. Let go of the Space "
                   "bar on the note with a bell in it.",
            LOOSE: "Skate to the hissing puck with the arrow keys. F takes it "
                   "when it is beside you.",
        }.get(g.state, (
            "Press B for a bank shot off the upper or the lower board. Then "
            "hold the Space bar, and let go on the bell."
            if g.rules.drill == "banks" else
            "Listen to the goalie. Aim at another part of the net with Up or "
            "Down Arrow. Then hold the Space bar, and let go on the bell."
            if g.standing else
            f"Skate with the arrow keys. {way} Arrow goes toward the net. "
            "Tap the Space bar to push the puck ahead. Hold it to shoot, and "
            "let go on the bell. X changes your aim, and B makes it a bank "
            "shot."))

    # ---- the sound lessons -----------------------------------------------
    def learn_items(self):
        """Every sound: its name, channel, maker, details and side."""
        items = [(f"Your stride in row {row + 1}" + {
            0: ", at the bottom", MIDDLE: ", in the middle",
            ROWS - 1: ", at the top"}.get(row, ""),
            "player", "step", (row,), 0) for row in range(ROWS)]
        items += [(f"Your stride in the {words}", "player", "step",
                   (MIDDLE,), (side, 4)) for side, words in (
                       (-4, "leftmost column"), (4, "rightmost column"))]
        items += [(f"The goalie in the {SPOT_NAMES[row]} part, to the right",
                   "goalie", "goalie", (row,), (4, 8)) for row in SPOTS]
        items += [(f"You aim at the {SPOT_NAMES[row]} part", "puck", "aim",
                   (row,), 0) for row in SPOTS]
        items += [(f"A shot at the {SPOT_NAMES[row]} part", "puck", "shot",
                   (row,), 0) for row in SPOTS]
        items += [
            ("Bank shot off the upper board, chosen with B", "puck", "bank",
             (1,), 0),
            ("Bank shot off the lower board, chosen with B", "puck", "bank",
             (-1,), 0),
            ("Straight shot, chosen with B", "puck", "bank", (0,), 0),
            ("A bank shot leaves the stick", "puck", "shot", (None,), 0),
            ("The bank shot is off the board, to the high part", "puck",
             "banked", (4,), 0)]
        for number in range(3):
            for side, above, words in (
                    (0, 2, "2 rows above you"), (0, -2, "2 rows below you"),
                    (-3, 0, "3 columns to your left"),
                    (3, 0, "3 columns to your right")):
                items.append((f"Defender {number + 1}, {words}",
                              f"defender {number}", "defender",
                              (number, above), (side, 8)))
        return items + [
            ("A defender is about to check you: step away", "warning",
             "reach", (), 0),
            ("The defender missed you", "warning", "slip", (), 0),
            ("A check: the puck comes loose", "warning", "check", (), 0),
            ("The goalie comes for the puck: shoot", "warning", "comes_out",
             (), 0),
            ("The goalie pokes the puck away", "warning", "poke", (), 0),
            ("You skate without the puck", "player", "skate", (MIDDLE,), 0),
            ("You bump into a defender", "player", "bump", (), 0),
            ("You skate into the boards", "player", "edge", (), 0),
            ("Power, not enough", "puck", "meter", (4, False), 0),
            ("Power, the hardest safe shot", "puck", "meter", (BEST, True),
             0),
            ("Power, too much", "puck", "meter", (10, False), 0),
            ("You push the puck ahead", "puck", "push", (), 0),
            ("The puck slides in the middle row", "puck", "glassy",
             (MIDDLE,), 0),
            ("The puck lies free in the bottom row", "puck", "loose", (0,),
             0),
            ("The puck lies free in the top row", "puck", "loose",
             (ROWS - 1,), 0),
            ("The puck hits the boards", "warning", "boards", (), 0),
            ("You have the puck again", "puck", "recover", (), 0),
            ("The puck is too far away to take", "player", "stretch", (), 0),
            ("A defender blocks the shot", "warning", "block", (), 0),
            ("The shot flies past the middle row", "player", "puck",
             (MIDDLE,), 0),
            ("The computer is about to shoot", "warning", "winds_up", (), 0),
            ("The net, when you press G", "puck", "posts", (), 0),
            ("The last seconds of an attack", "clock", "hurry", (), 0),
            ("Get ready for a face-off", "arcade", "get_set", (), 0),
            ("The puck drops: press now", "arcade", "drop", (), 0),
            ("You won the face-off", "arcade", "won", (), 0),
            ("A penalty, and a power play", "arcade", "penalty", (), 0),
            ("Five seconds of the power play are left", "clock",
             "power_ends", (), 0),
            ("The power play is over", "clock", "full_strength", (), 0),
            ("A goal", "arcade", "goal", (), 0),
            ("A goal for the computer", "arcade", "against", (), 0),
            ("The goalie holds the puck", "arcade", "save", (), 0),
            ("Off the pads: the puck jumps back", "arcade", "pads", (), 0),
            ("The post", "arcade", "post", (), 0),
            ("Too hard: against the glass", "arcade", "glass", (), 0),
            ("You lose the puck", "arcade", "lost", (), 0),
            ("An attack starts", "arcade", "whistle", (), 0),
            ("The end of a period", "arcade", "horn", (), 0),
            ("Original game: a step to a place to shoot from", "player",
             "spot_step", (4,), 0),
            ("Original game: the way to the net is clear", "warning",
             "open_way", (), 0),
            ("Original game: your free bump", "warning", "free_bump", (), 0),
            ("Original game: a shot is blocked", "arcade", "one_beep", (),
             0),
            ("Original game: a defender knocks the puck loose", "arcade",
             "two_beeps", (), 0),
            ("Original game: a goal", "arcade", "sirens", (4,), 0),
            ("Original game: you lose the puck", "arcade", "referee", (), 0),
            ("Original game: a penalty", "arcade", "two_whistles", (), 0),
            ("Original game: the ticking", "clock", "clock_tick", (), 0)]

    # ---- picture ---------------------------------------------------------
    @or_original
    def board_view(self):
        g = self.game
        hidden = g.computer_has_puck and not (g.shot and g.shot.seen)
        return (g.state, g.dropped, g.face, g.place, g.puck, g.goalie,
                0 if g.computer_has_puck else g.meter_level,
                None if hidden else (g.aim, g.bank), g.goalie_poke > 0,
                g.way, g.team, g.period, int(g.clock + 0.99),
                int(g.attack_clock + 0.99), int(g.power_play + 0.99),
                tuple(g.scores),
                tuple((d.number, d.place, d.reach > 0)
                      for d in g.defenders))

    @or_original
    def draw_board(self, surface):
        self.panel.draw(surface, self.game)


if __name__ == "__main__":
    shell.main(App)
