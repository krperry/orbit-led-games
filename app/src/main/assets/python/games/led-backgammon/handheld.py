"""Keys, words and sounds of backgammon, and of the original."""
import pygame

from board import BAR, OFF, pips
from game import DONE, ME, MOVE, OFFER, OTHER, ROLL, Backgammon
from players import ACT, OVER, Play
from shell import plural

LEVEL_LINE = "Skill level"
DIGITS = {**{pygame.K_1 + i: i + 1 for i in range(6)},
          **{pygame.K_KP1 + i: i + 1 for i in range(6)}}
WORTH = {1: "", 2: " with a gammon", 3: " with a backgammon"}


def label(side: int, point: int) -> str:
    """The number that is printed on the board. It is the point as the
    player sees it, also for the men of the other side."""
    if point == BAR:
        return "bar"
    if point == OFF:
        return "off"
    return str(point if side == ME else 25 - point)


def steps_text(side: int, steps) -> str:
    """Like: 13 to 8, 6 to 5. A man that goes on is told in one go."""
    parts: list[list[int]] = []
    for start, die in steps:
        goal = max(OFF, start - die)
        if parts and parts[-1][-1] == start:
            parts[-1].append(goal)
        else:
            parts.append([start, goal])
    return ", ".join(" to ".join(label(side, p) for p in way)
                     for way in parts)


class PlayBoard(Play):
    """The board, the cursor and the words that all games share."""
    KEYS = [("Left and Right Arrow", "The cursor jumps to your next men"),
            ("1 to 6", "Move a man from the cursor by this die"),
            ("Space or Enter", "Roll, or end your turn"),
            ("C", "Take your moves of this turn back"),
            ("X", "Double, or take a double"),
            ("P", "Pass: give up after a double"),
            ("K", "The cube on or off, before the first roll"),
            ("Up and Down Arrow", "Look at all points, one by one"),
            ("G and O", "All your men, and all men of the other side"),
            ("W", "The dice, and what to do"),
            ("B", "Bar, men that are off, and the pip count"),
            ("U", "The cube, and the match")]
    cursor = 24
    eye = 24                             # for Up and Down

    def questions(self):
        return {pygame.K_g: lambda: self.men_text(self.near),
                pygame.K_o: lambda: self.men_text(1 - self.near),
                pygame.K_w: self.dice_text, pygame.K_b: self.count_text,
                pygame.K_u: self.cube_text}

    @property
    def near(self) -> int:
        """The person whose turn it is."""
        g = self.game
        if g.people == 1:
            return ME
        return 1 - g.who if g.state == OFFER else g.who

    def who(self, side: int, verb: str = "") -> str:
        """The name of a side, with a verb in the right form."""
        if self.game.people == 2:
            name, me = f"Player {side + 1}", False
        else:
            me = side == ME
            name = "You" if me else "The computer"
        if not verb:
            return name
        ends = "es" if verb.endswith(("s", "x")) else "s"
        return f"{name} {verb}" + ("" if me else ends)

    # ---- keys ------------------------------------------------------------
    def press(self, key):
        g = self.game
        if g.moving:
            return
        if key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.jump(1 if key == pygame.K_LEFT else -1)
        elif key in (pygame.K_UP, pygame.K_DOWN):
            self.look(1 if key == pygame.K_UP else -1)
        elif key in DIGITS:
            self.number(DIGITS[key])
        elif key in ACT:
            self.act()
        elif key == pygame.K_c:
            if not g.clear():
                self.app.play("keys", "refused")
        elif key == pygame.K_x:
            if g.state == OFFER:
                g.answer(True)
            else:
                g.double()
        elif key == pygame.K_p and g.state == OFFER:
            g.answer(False)
        elif key == pygame.K_k:
            self.cube_switch()

    def act(self):
        g = self.game
        self.app.be_quiet()
        if g.state == ROLL:
            g.roll()
        elif g.state == MOVE:
            g.finish()
        elif g.state == DONE:
            g.next_game()
        else:
            self.say(self.what_to_do())

    def cube_switch(self):
        g = self.game
        if not g.first or g.state != ROLL:
            self.app.play("keys", "refused")
            return
        g.use_cube = not g.use_cube
        if g.use_cube:
            self.app.play("arcade", "cube")
        self.say("The cube is " + ("on." if g.use_cube else "off."))

    def number(self, die):
        g = self.game
        if g.state != MOVE:
            self.app.play("keys", "refused")
            self.say(self.what_to_do())
            return
        self.app.be_quiet()
        start = BAR if g.position[g.who][BAR] else self.cursor
        g.step_man(start, die)

    def starts(self):
        """The points with men of the one who moves, the last man first."""
        men = self.game.position[self.near]
        return [BAR] if men[BAR] else [
            p for p in range(24, 0, -1) if men[p]]

    def home(self):
        """The cursor goes to the last man."""
        self.cursor = (self.starts() or [1])[0]

    def tone(self, point, side=ME):
        """Where a point is: the row, and from left to right."""
        spot = point if side == ME else 25 - point
        if point == BAR:
            self.app.play("keys", "mark")
            return
        x = 12 - spot if spot <= 12 else spot - 13
        self.app.play("keys", "point", int(spot > 12),
                      side=(5.5 - x) / 2.2)

    def jump(self, way):
        """To the next men: Right goes toward home, as on the handheld."""
        starts = self.starts()
        if not starts:
            return
        if self.cursor not in starts:
            self.cursor = min(starts, key=lambda p: abs(p - self.cursor))
        else:
            at = (starts.index(self.cursor) - way) % len(starts)
            self.cursor = starts[at]
        self.eye = self.cursor
        self.tone(self.cursor, self.near)
        self.say(self.cursor_text())

    def cursor_text(self):
        men = self.game.position[self.near][self.cursor]
        name = label(self.near, self.cursor)
        return f"{name.capitalize()}, {men} {'man' if men == 1 else 'men'}." \
               + self.help_text()

    def help_text(self): return ""

    def look(self, way):
        new = self.eye + way
        if not 1 <= new <= 24:
            self.app.play("keys", "edge")
            return
        self.eye = new
        self.tone(new, self.near)
        self.say(self.point_text(new))

    def point_text(self, point):
        """What stands on a point, as the one who moves counts."""
        g, me = self.game, self.near
        mine, its = g.position[me][point], g.position[1 - me][25 - point]
        name = label(me, point)
        if mine:
            return f"{name}, {mine} " + ("yours." if g.people == 1 else
                                         f"of player {me + 1}.")
        if its:
            return f"{name}, {its} " + ("computer." if g.people == 1 else
                                        f"of player {2 - me}.")
        return f"{name}, empty."

    # ---- what happened ---------------------------------------------------
    def on_new_game(self):
        self.cursor = self.eye = 24
        g = self.game
        if g.target:
            crawford = " Nobody may double in this game." if g.crawford \
                else ""
            self.note(f"A new game. {self.match_text()}{crawford}")
        self.note("Space rolls one die for each side.", log=False)

    def on_opening(self, mine, its):
        self.app.play("arcade", "roll")
        self.after = 0.6
        if mine == its:
            self.app.play("arcade", "buzz")
            self.note(f"Both have {mine}. Roll again.")
        else:
            self.note(f"{self.who(ME)} {mine}, "
                      f"{self.who(OTHER).lower()} {its}. "
                      f"{self.who(ME if mine > its else OTHER, 'begin')}.")

    def on_rolled(self, who, a, b):
        if self.game.turns > 1:
            self.app.play("arcade", "roll")
            self.after = max(self.after, 0.6)
            self.note(f"{self.who(who)} rolled {a} and {b}.")
        self.home()
        self.eye = self.cursor

    def on_no_play(self, who):
        self.app.play("arcade", "buzz")
        self.note(f"{self.who(who)} cannot move.")

    def on_turn(self, who):
        if who == self.game.computer:
            return
        self.after = max(self.after, 0.3)
        text = f"{self.who(who)}: " if self.game.people == 2 else ""
        double = ", or X to double" if self.can_double() else ""
        self.note(f"{text}Space rolls{double}.", log=False)

    def can_double(self): return self.game.may_double()

    def on_stepped(self, who, start, goal, hit):
        g = self.game
        self.app.play("arcade", "hit" if hit else "moved")
        self.app.play("keys", "off") if goal == OFF else self.tone(goal, who)
        self.after = 0.5 if hit else 0.3
        text = f"{label(who, start).capitalize()} to {label(who, goal)}" \
               + (", a hit!" if hit else ".")
        self.note(text)
        if who == g.computer or g.state != MOVE:
            return
        self.home()
        if g.more:
            left = ", ".join(map(str, g.left))
            self.note(f"Left: {left}.", log=False)
        else:
            self.note("Space ends your turn. C takes it back.", log=False,
                      short="Space.")

    def on_refused(self, why, start, die):
        self.app.play("arcade", "buzz")
        side = self.game.who
        goal = label(side, max(OFF, start - die))
        self.note({
            "no such die": f"There is no {die} left.",
            "nobody": "You have no man there.",
            "bar": "First bring your man in from the bar.",
            "blocked": f"{goal} is blocked.",
            "not home": "You cannot bear this man off now.",
            "both dice": "Then not all dice could be used. Try another "
                         "move."}.get(why, "Not now."), log=False)

    def on_cleared(self):
        self.app.play("keys", "unmark")
        self.home()
        self.note(f"Taken back. {self.left_text()}", log=False)

    def on_not_finished(self):
        self.app.play("arcade", "buzz")
        self.note(f"You can still move. {self.left_text()}", log=False)

    def on_no_double(self):
        self.app.play("keys", "refused")
        self.note("You cannot double now.", log=False)

    def on_doubles(self, who, value):
        self.app.play("arcade", "doubled")
        self.after = 0.5
        g = self.game
        text = f"{self.who(who, 'double')} to {value}."
        if g.people == 2 or who == g.computer:
            text += " X takes it, P gives the game up."
        self.note(text)

    def on_taken(self, who, value):
        self.app.play("arcade", "cube")
        self.note(f"{self.who(who, 'take')} it. The cube is at {value}.")
        if self.game.who != self.game.computer:
            self.note("Space rolls.", log=False)

    def on_dropped(self, who):
        self.note(f"{self.who(who, 'pass')}.")

    def on_won(self, side, times, value):
        g = self.game
        good = side == ME or g.people == 2
        self.app.play("arcade", "victory" if good else "defeat", times)
        self.after = 0.9 * times + 0.3
        text = f"{self.who(side, 'win')}{WORTH[times]}, " \
               f"{plural(value, 'point')}."
        if g.target:
            text += f" {self.match_text()}"
        if g.state == DONE:
            self.note(f"{text} Space for the next game.")
            return
        if g.target:
            text += f" {self.who(side, 'win')} the match!"
        best = self.keep(g.points[side] if g.target else value) \
            if side == ME and g.people == 1 else ""
        self.note(text + best)

    # ---- words -----------------------------------------------------------
    def men_text(self, side):
        men = self.game.position[side]
        parts = [f"{men[p]} on the bar" if p == BAR else
                 f"{men[p]} on {label(side, p)}"
                 for p in range(25, 0, -1) if men[p]]
        if men[OFF]:
            parts.append(f"{men[OFF]} off")
        return f"{self.who(side)}: " + ", ".join(parts) + "."

    def left_text(self):
        return f"Left: {', '.join(map(str, self.game.left)) or 'nothing'}."

    def dice_text(self):
        g = self.game
        dice = f"Dice {g.dice[0]} and {g.dice[1]}. {self.left_text()} " \
            if g.state == MOVE else ""
        return dice + self.what_to_do()

    def count_text(self):
        g = self.game
        return " ".join(
            f"{self.who(s)}: {pips(g.position[s])} pips, "
            f"{g.position[s][BAR]} on the bar, {g.position[s][OFF]} off."
            for s in (self.near, 1 - self.near))

    def match_text(self):
        g = self.game
        a, b = g.points
        return f"Match to {g.target}: {self.who(ME).lower()} {a}, " \
               f"{self.who(OTHER).lower()} {b}."

    def cube_text(self):
        g = self.game
        if not g.use_cube:
            text = "There is no doubling cube."
        elif g.crawford:
            text = "Nobody may double in this game."
        elif g.owner is None:
            text = "The cube is in the middle. Both sides may double."
        else:
            text = f"The cube is at {g.cube}. Only " \
                   f"{self.who(g.owner).lower()} may double."
        return text + (f" {self.match_text()}" if g.target else "")

    def ready_text(self): return f"{self.app.line}."

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "Press Enter for the menu."
        if g.state == DONE:
            return "Space for the next game."
        if g.moving or g.who == g.computer and g.state != OFFER:
            return "The computer plays."
        if g.state == OFFER:
            return "X takes the double, P gives the game up."
        if g.state == ROLL:
            return "Space rolls" + (", X doubles." if self.can_double()
                                    else ".")
        if g.more:
            return "Choose a man with Left and Right, and press a die."
        return "Space ends your turn. C takes it back."

    def prompt(self): return self.what_to_do()

    def score_line(self):
        g = self.game
        a, b = (pips(g.position[s]) for s in (0, 1))
        text = f"Pips {a} to {b}"
        if g.use_cube:
            text += f"   Cube {g.cube}"
        return text + (f"   {self.match_text()}" if g.target else "")

    def board_view(self):
        g = self.game
        return (*super().board_view(), g.position, self.cursor, self.eye,
                g.dice, g.left, g.cube, g.owner, g.who, g.use_cube)

    @classmethod
    def learn_items(cls):
        return [("The dice roll", "arcade", "roll", (), 0),
                ("A man moves", "arcade", "moved", (), 0),
                ("A man is hit", "arcade", "hit", (), 0),
                ("Not possible", "arcade", "buzz", (), 0),
                ("The cube is on, or a double is taken", "arcade", "cube",
                 (), 0),
                ("A double is offered", "arcade", "doubled", (), 0),
                ("You win", "arcade", "victory", (), 0),
                ("The computer wins", "arcade", "defeat", (), 0),
                ("A point in the row near you, 1 to 12", "keys", "point",
                 (0,), 0),
                ("A point in the far row, 13 to 24", "keys", "point",
                 (1,), 0),
                ("A man leaves the board", "keys", "off", (), 0),
                ("Your moves are taken back", "keys", "unmark", (), 0)]

    def try_out(self):
        self.game.first = False
        self.game.roll((6, 1))
        self.game.step_man(13, 6)
        self.game.step_man(8, 1)
        self.game.finish()


class PlayOriginal(PlayBoard):
    TOPIC, RECORD = "The original game", "original"
    HINT = ("Space: roll, move   Left, Right: your men   1 to 6: move   "
            "C: clear   X: double   D: dice   F1: help")
    HELP = [
        "This plays like Mattel's Computer Backgammon. The points are "
        "numbered 1 to 24. Your 15 men go from 24 down to 1 and then off "
        "the board, and the computer's men go the other way. Your home is "
        "1 to 6, at the left of the row near you.",
        "Space rolls. First each side rolls one die, and the higher one "
        "begins with both dice. Then you move one man by each die. Doubles "
        "count four times.",
        "Left and Right Arrow jump from one of your points to the next. "
        "Right goes toward your home. Press the number of a die to move a "
        "man from there. Two short beeps mean that he moved, and a buzz "
        "means no.",
        "You may not go to a point with two or more men of the computer. "
        "One man alone is hit and goes to the bar. He must come in again "
        "before you move others.",
        "When all your men are at home you may bear them off. The first "
        "with all men off wins. It counts double if the other side has "
        "none off, and three times if it also has a man on the bar or in "
        "the winner's home.",
        "C takes your moves back, and Space ends the turn. As on the "
        "handheld, nobody makes sure that you use both dice, though the "
        "rules demand it.",
        "The cube is on. Before you roll, X doubles the value of the game, "
        "if the cube is in the middle or yours. If the computer doubles, "
        "X takes it and P gives the game up. K turns the cube off before "
        "the first roll.",
        "D and two numbers set your dice, before you roll. After your "
        "moves they set the next dice of the computer. A game with such "
        "dice is not kept as a high score."]
    KEYS = [*PlayBoard.KEYS,
            ("D and two numbers", "Set the dice, as on the handheld")]
    setting: list | None = None          # the dice that are typed in

    def setup(self):
        self.game = Backgammon(self.seed, int(self.app.chosen[LEVEL_LINE]),
                               strict=False, pace=self.pace)

    def press(self, key):
        g = self.game
        if key == pygame.K_d and not g.moving:
            after = g.state == MOVE and not g.left
            if g.state == ROLL or after:
                self.setting = []
                self.app.play("keys", "mark")
                self.say("Two dice for the computer." if after else
                         "The computer's die, and yours." if g.first
                         else "Your two dice.")
            else:
                self.app.play("keys", "refused")
        elif self.setting is not None and key in DIGITS:
            self.setting.append(DIGITS[key])
            self.app.play("arcade", "moved")
            if len(self.setting) == 2:
                self.use_dice(tuple(self.setting))
        else:
            self.setting = None
            super().press(key)

    def use_dice(self, dice):
        g = self.game
        self.setting, self.RECORD = None, ""
        if g.state == ROLL:
            g.roll(dice)
        else:
            g.forced = dice
            g.finish()

    def draw(self, panel, surface):
        panel.handheld(surface, self.game, self.cursor)
