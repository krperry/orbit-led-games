"""Backgammon with move help and matches, and the practice."""
import pygame

import board
from board import BAR, OFF
from drills import HIT, HOME, MAKE, SAFE, TWO, CanMove, Puzzle
from game import ME, MOVE, Backgammon
from handheld import LEVEL_LINE, PlayBoard, label, steps_text
from players import ACT, OVER, Play
from shell import plural

TARGET, HELPS, CUBE = "Match length", "Move help", "Doubling cube"
OPTIONS = {TARGET: (("3", "5", "7", "11"), "5"),
           HELPS: (("off", "on"), "off"),
           CUBE: (("on", "off"), "on")}
MORE_KEYS = [("L", "All moves from the cursor"),
             ("V", "After the game: your three costliest plays"),
             ("Home, twice", "The same dice from the start")]


class PlayModern(PlayBoard):
    TOPIC = "The new games"
    HINT = ("Space: roll, end   Left, Right: your men   1 to 6: move   "
            "L: legal moves   C: take back   X: double   F1: help")
    HELP = [
        "Backgammon by the usual rules. Here the computer makes sure that "
        "you use both dice if you can, and the higher one if only one can "
        "be used.",
        "The keys are those of the original: Space rolls and ends a turn, "
        "Left and Right Arrow choose a man, a number moves him, and C takes "
        "back. Up and Down Arrow look at every point.",
        "L tells all moves from the cursor. With the option Move help you "
        "hear them at each step of the cursor, and see them in the "
        "picture.",
        "Classic game has no cube. A match goes to 3, 5, 7 or 11 points, "
        "with the cube. When a side needs only one more point, nobody may "
        "double in the next game. This is the Crawford rule.",
        "After a game V tells your three costliest plays and what looked "
        "better. This is the opinion of this program, not of a master.",
        "Two players sit at one keyboard. The numbers of the points are "
        "always those that player 1 sees. Player 2 goes from 1 to 24.",
        "In the first practice you say if a man can move: Y or N. In the "
        "puzzles you look for a play that hits, makes a point, leaves no "
        "man alone or bears men off."]
    KEYS = [*PlayBoard.KEYS, *MORE_KEYS]
    asked = 0.0

    def setup(self, target=False, people=1, cube=True):
        chosen = self.app.chosen
        cube = cube and chosen[CUBE] == "on"
        self.game = Backgammon(
            self.seed, int(chosen[LEVEL_LINE]), cube,
            int(chosen[TARGET]) if target else 0, people, pace=self.pace)
        self.RECORD = "" if people == 2 else "match" if target else "classic"

    def questions(self):
        return {**super().questions(), pygame.K_l: self.legal_text,
                pygame.K_v: self.review_text}

    def press(self, key):
        if key == pygame.K_HOME:
            if self.asked <= 0:
                self.asked = 3.0
                self.say("Press Home again to start with the same dice.")
            else:
                self.app.start_play(self.app.line, self.seed)
            return
        super().press(key)

    def listen(self, seconds):
        self.asked = max(0.0, self.asked - seconds)

    # ---- help ------------------------------------------------------------
    def goals(self):
        """Where the man at the cursor can go: {goal: (die, hit)}."""
        g = self.game
        if g.state != MOVE or g.moving or g.who == g.computer:
            return {}
        first = board.all_first_steps(g.position, g.who, g.left)
        return {max(OFF, start - die): (die, board.move(
            g.position, g.who, start, die)[1])
            for start, die in sorted(first, key=lambda s: -s[1])
            if start == self.cursor}

    def goals_text(self):
        return ", ".join(
            f"{die} to {label(self.game.who, goal)}"
            + (" hits" if hit else "")
            for goal, (die, hit) in self.goals().items())

    def help_text(self):
        if self.app.chosen[HELPS] != "on" or self.game.state != MOVE:
            return ""
        return f" {self.goals_text() or 'No move'}."

    def legal_text(self):
        if self.game.state != MOVE:
            return self.what_to_do()
        name = label(self.game.who, self.cursor)
        text = self.goals_text()
        return f"From {name}: {text}." if text else f"No move from {name}."

    def review_text(self):
        g = self.game
        if g.state != OVER:
            return "The review comes after the game."
        worst = sorted(g.mistakes, reverse=True)[:3]
        if not worst:
            return "No play looks like a mistake."
        return " ".join(
            f"Turn {turn}, dice {dice[0]} and {dice[1]}: you played "
            f"{steps_text(ME, steps) or 'nothing'}. Better was "
            f"{steps_text(ME, better)}." for _, turn, dice, steps, better
            in worst)

    def on_won(self, side, times, value):
        super().on_won(side, times, value)
        if self.game.state == OVER and self.game.people == 1:
            self.note("V tells your costliest plays.", log=False)

    def draw(self, panel, surface):
        marks = self.goals() if self.app.chosen[HELPS] == "on" else {}
        panel.modern(surface, self.game, self.cursor, self.near, marks)


GOALS = {HIT: "Hit a man.", TWO: "Hit two men.",
         SAFE: "Leave no man alone.", HOME: "Bear two men off."}


class PlayPuzzle(PlayModern):
    def setup(self):
        self.game = Puzzle(5, self.seed)
        self.RECORD = ""

    @property
    def near(self): return ME

    def who(self, side, verb=""):
        name = "You" if side == ME else "The other side"
        return f"{name} {verb}".strip()

    def point_text(self, point):
        g = self.game
        mine, its = g.position[ME][point], g.position[1][25 - point]
        return f"{point}, " + (f"{mine} yours." if mine else
                               f"{its} of the other side." if its
                               else "empty.")

    def goal_text(self):
        kind, point = self.game.goal
        return f"Make point {point}: two of your men on it." \
            if kind == MAKE else GOALS[kind]

    def on_puzzle(self, goal, a, b):
        self.home()
        self.eye = self.cursor
        g = self.game
        self.note(f"Puzzle {g.asked}. {self.goal_text()} Dice {a} and {b}.",
                  log=False)

    def on_solved(self, right, best):
        self.app.play("keys", "win" if right else "lose")
        self.after = 0.9
        self.note("Right!" if right else
                  f"No. One way is {steps_text(ME, best)}.")

    def on_game_over(self, good):
        self.note(f"You solved {good} of {self.game.count}.")

    def dice_text(self):
        return f"{self.goal_text()} {super().dice_text()}"

    def score_line(self):
        g = self.game
        return f"Puzzle {g.asked} of {g.count}   {self.goal_text()}   " \
               f"Solved {g.good}"

    def try_out(self): ...


class PlayCan(PlayPuzzle):
    """Yes or no: can this man move so far?"""
    KEYS = [("Y or Enter", "In the first practice: yes"),
            ("N", "In the first practice: no")]
    HINT = ("Y: yes   N: no   Up, Down: look at the points   G, O: all men"
            "   W: the question again   F1: help")

    def setup(self):
        self.game = CanMove(10, self.seed)
        self.RECORD = ""

    def questions(self):
        found = super().questions()
        return {key: found[key] for key in (pygame.K_g, pygame.K_o,
                                            pygame.K_b)} | {
            pygame.K_w: self.question_text}

    def press(self, key):
        if key in (pygame.K_UP, pygame.K_DOWN):
            self.look(1 if key == pygame.K_UP else -1)
        elif key == pygame.K_y or key in ACT:
            self.game.reply(True)
        elif key == pygame.K_n:
            self.game.reply(False)

    def question_text(self):
        g = self.game
        men = g.position[ME]
        bar = f" {men[BAR]} on the bar." if men[BAR] else ""
        home = " All your men are at home." if board.last(men) <= 6 else ""
        return f"Can your man on {label(ME, g.start)} move {g.die}?" \
               f"{bar}{home}"

    def on_asked(self, start, die):
        self.eye = min(24, start)
        self.cursor = start
        g = self.game
        goal = start - die
        there = f" On {self.point_text(goal)}" if goal > 0 else ""
        self.note(f"{g.asked}. {self.question_text()}{there}", log=False)

    def on_checked(self, right, answer, why):
        self.app.play("arcade", "moved" if right else "buzz")
        reason = {"bar": "a man on the bar must come in first",
                  "blocked": "the point is blocked",
                  "not home": "he cannot be borne off yet"}.get(why, "")
        self.note(("Right" if right else "No")
                  + (f": {reason}." if reason else
                     ". He can move." if answer else "."))

    def on_game_over(self):
        g = self.game
        self.app.play("keys", "win")
        self.after = 0.9
        self.note(f"{plural(g.good, 'right answer')} of {g.count}.")

    def what_to_do(self):
        return "Press Enter for the menu." if self.game.state == OVER \
            else "Y for yes, N for no."

    def score_line(self):
        g = self.game
        return f"Question {g.asked} of {g.count}   Right {g.good}"

    def board_view(self):
        g = self.game
        return (*Play.board_view(self), g.position, g.start, self.eye)

    def draw(self, panel, surface):
        panel.modern(surface, self.game, self.cursor, ME, {})
