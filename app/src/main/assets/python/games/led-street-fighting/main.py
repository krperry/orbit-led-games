"""LED Street Fighting, for blind and sighted players. Run: uv run main.py"""
import pygame

import shell
from game import (DOWN, FULL, LEFT, LEVELS, LIVE, LOW, OVER, PULSE, READY,
                  RIGHT, ROWS, SET, SHOW, STRIKE, TAG, UP, WINDUP, Game,
                  Rules)
from gamemenu import DRILLS, EXTENDED, GameMenu, choices
from picture import Street
from shell import LEARN, ON_OFF, QUIZ, VOLUMES, Shell, plural

ARROWS = {pygame.K_UP: UP, pygame.K_DOWN: DOWN,
          pygame.K_LEFT: LEFT, pygame.K_RIGHT: RIGHT}
WAY_NAMES = {RIGHT: "Right", LEFT: "Left", UP: "Up", DOWN: "Down"}
WHY = {"": "free", "edge": "the edge", "blocker": "a blocker",
       "fence": "a closed fence"}
AGAIN, TWO = "Start this game again", "Two players, one after the other"
SIDE = 6                             # columns that count as far away

HELP = [
    "Walk through sectors made of lights. Collect the tokens, tag the "
    "challengers who come to you, and find the exit. A whole walk has five "
    "sectors.",
    "Press the Space bar to start a sector. You begin on the left. The exit "
    "is at the right end.",
    "The arrow keys walk. A sector has 5 rows. You can see and hear 12 "
    "columns of it at a time, and they move along with you.",
    "Your step has the note of its row: low at the bottom, high at the top. "
    "A splash means that this square is slow.",
    "The nearest token sparkles. The side tells left or right. If it bends "
    "up, the token is higher up, and if it bends down, lower down. It "
    "sparkles faster as you get closer. Walk onto it to take it.",
    "If nothing is in sight, three soft notes tell you which way to walk. "
    "Rising means right, and falling means left.",
    "With enough tokens, the exit opens. When it is in sight, it hums, and "
    "the hum bends up or down like the tokens.",
    "Blockers stand in the way. You hear a quiet knock when the next square "
    "is blocked, and a loud one if you walk into it. Go around, one row up "
    "or down.",
    "A fence of light fills a whole column. It opens and closes. When it is "
    "closed, it crackles. Wait for the rising sound, then walk through.",
    "Challenger 1 is one rough buzz. Challenger 2 is two thin quick ones. "
    "They bend up and down too. One bell after the buzz means that your "
    "pulse reaches them. Two bells mean that your tag does.",
    "The Space bar is a tag. It reaches 1 square and scores 1 point. Z is a "
    "pulse. It reaches 2 squares and scores 2 points, but takes longer.",
    "Challengers do the same. Before that, you hear a rising sound: smooth "
    "for a tag, and in beats for a pulse. It ends at the moment of the tag. "
    "Only one of them does this at a time.",
    "Hold X to guard. A guard lasts three quarters of a second. Press it "
    "just before the rising sound ends. C is a quick step away.",
    "A tag takes some of your charge. When you hear your heart, there is "
    "little left. Tokens bring some back. Without charge you lose a try, "
    "and go back to the start or to the middle of the sector. You have three "
    "tries.",
    "Tagged challengers lose sparks. Without sparks they go home.",
    "At the end of a sector you get 5 points, and 1 more for every 10 "
    "seconds that are left.",
    "With the advanced moves, a second tag within 5 seconds of the last one "
    "scores 1 point more, as long as nobody tags you in between.",
    "To ask: G for tokens and the exit, D for challengers, B for what is "
    "around you, W for where you are, S for the score, E for charge and "
    "energy, T for the time, and K for numbers.",
    "Backspace or Grave, the key above Tab, says the last message again. "
    "Escape stops the game. F1 tells you what to do now.",
]
GUIDE = [
    "Start with Learn the sounds. Know the sparkle, the hum, and the two "
    "challengers.",
    "Walking: a floor with a few blockers and a fence. Go to the exit on the "
    "right. Press B to hear what is around you.",
    "Finding tokens: the same with tokens, and nobody else.",
    "Reading windups: a challenger tags three times, then pulses three "
    "times, and so on. Guard with X, just before the sound ends.",
    "One challenger: find tokens while somebody is about.",
    "Two challengers: now listen to who is who.",
    "There is no clock in practice, and no try can be lost.",
]


class App(GameMenu, Shell):
    NAME, VERSION = "LED Street Fighting", "1.5.0"
    CHANNELS = {
        "player": "Player volume", "rival": "Challenger volume",
        "warning": "Windup volume", "goal": "Token volume",
        "floor": "Obstacle volume", "result": "Result volume",
        "heart": "Charge volume", "clock": "Clock volume",
        "arcade": "Bell volume"}
    GAMES = {EXTENDED: ("Walk the five sectors", "Easy walk",
                        "Challenging walk", "Endless walk", TWO,
                        "Custom walk")}
    GAME_OPTIONS = {EXTENDED: ["Difficulty", "Sectors", "Moves",
                               "Challengers at once", "Time limit", DRILLS]}
    OPTIONS = {
        **choices(GAMES),
        "Difficulty": (tuple(LEVELS), "easy"),
        "Sectors": (("1", "3", "5"), "5"),
        "Moves": (("simple", "advanced"), "simple"),
        "Challengers at once": (("none", "1", "2"), "2"),
        "Time limit": (ON_OFF, "on"),
        "Player volume": (VOLUMES, "60"),
        "Challenger volume": (VOLUMES, "80"),
        "Windup volume": (VOLUMES, "100"),
        "Token volume": (VOLUMES, "60"),
        "Obstacle volume": (VOLUMES, "80"),
        "Result volume": (VOLUMES, "100"),
        "Charge volume": (VOLUMES, "80"),
        "Clock volume": (VOLUMES, "40"),
        "Bell volume": (VOLUMES, "80"),
        "Sparkle of tokens": (ON_OFF, "on")}
    ALWAYS = ("arcade", "result")
    PAGES = {
        DRILLS: ["Walking", "Finding tokens", "Reading windups",
                 "One challenger", "Two challengers", "Practice guide"],
        "Settings": ["Sparkle of tokens"],
        "Help": [LEARN, QUIZ, "How to play", "Full help page", "About"],
        "Game menu": ["Go on with the game", AGAIN, "Settings", "Help",
                      "Leave the game"]}
    VOLUME_LINES = tuple(CHANNELS.values())
    TEXTS = {
        "How to play": HELP, "Practice guide": GUIDE,
        "About": [f"{NAME}, version {VERSION}. A new arcade game in the "
                  "style of old LED handhelds. Its places and challengers "
                  "are made up. It is not a copy of any game, and is not "
                  "connected with any maker. The source code is at "
                  "github.com/krperry/led-street-fighting."]}
    RECORDS = {
        "endless": "Best endless walk: {} points",
        "easy": "Best easy walk: {} points",
        "standard": "Best walk through the five sectors: {} points",
        "challenge": "Best challenging walk: {} points"}
    HINT = ("Arrows: walk   Space: tag   Z: pulse   X: guard   C: step away   "
            "G: tokens   F1: help")

    def __init__(self, **more):
        self.held: list[int] = []
        self.due: dict = {}              # seconds until each thing sounds
        self.quiet = 0.0                 # until anything may sound
        self.beat = 0.0
        self.turns: list | None = None   # scores, when two take turns
        self.record = ""
        self.restart = (None, "", "", None)
        super().__init__(panel=Street, **more)

    # ---- starting --------------------------------------------------------
    def start(self, rules, words="", record="", turns=None, seed=None):
        self.restart = rules, words, record, turns
        self.record = record
        if seed is None:
            seed = self.rng.randrange(10 ** 9)
        self.turns = turns if turns is None else list(turns)
        self.game = Game(rules, seed)
        self.calm()
        self.begin(words + self.sector_text())

    def calm(self):
        self.due, self.quiet, self.beat = {}, 0.3, 0.4

    def start_again(self):
        rules, words, record, turns = self.restart
        self.start(rules, words, record, turns and [])

    def custom_rules(self):
        c = self.chosen
        return Rules(
            c["Difficulty"], int(c["Sectors"]), c["Moves"] == "advanced",
            c["Time limit"] == "on",
            {"none": 0, "1": 1, "2": 2}[c["Challengers at once"]])

    def try_out(self):
        self.start(Rules(), seed=1)
        self.game.begin()

    def actions(self):
        def drill(name, words):
            return lambda: self.start(
                Rules(self.chosen["Difficulty"], drill=name), words)
        return {
            "Play": self.play_chosen,
            "Walk the five sectors": lambda: self.start(
                Rules(), "", "standard"),
            "Easy walk": lambda: self.start(
                Rules("easy"), "Easy walk. ", "easy"),
            "Challenging walk": lambda: self.start(
                Rules("challenging", advanced=True),
                "Challenging walk, with the advanced moves. ", "challenge"),
            "Endless walk": lambda: self.start(
                Rules(endless=True), "Endless walk. It starts easy, and gets "
                "harder. ", "endless"),
            TWO: lambda: self.start(
                self.custom_rules(), "Two players. Both walk through the "
                "same sectors, one after the other. Player 1 begins. ",
                turns=[]),
            "Custom walk": lambda: self.start(
                self.custom_rules(), "Custom walk. "),
            "Walking": drill("walk", "Walking. The exit on the right is "
                             "open. "),
            "Finding tokens": drill("tokens", "Finding tokens. "),
            "Reading windups": drill(
                "windup", "Reading windups. A challenger stands to your "
                "right. Guard with X, just before each rising sound ends. "),
            "One challenger": drill("one", "One challenger. "),
            "Two challengers": drill("two", "Two challengers. "),
            AGAIN: self.start_again}

    # ---- keys ------------------------------------------------------------
    def game_key(self, key):
        g = self.game
        ask = {pygame.K_g: self.goal_text, pygame.K_d: self.rivals_text,
               pygame.K_b: self.around_text, pygame.K_w: self.place_text,
               pygame.K_l: self.place_text,
               pygame.K_s: self.score_text, pygame.K_e: self.energy_text,
               pygame.K_t: self.clock_text, pygame.K_k: self.numbers_text}
        actions = (pygame.K_z, pygame.K_x, pygame.K_c)
        if key in ask:
            self.say(ask[key]())
        elif g.state == OVER:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.after_walk()
                return
        elif g.state == READY:
            if key in (pygame.K_SPACE, pygame.K_RETURN):
                self.be_quiet()
                g.begin()
            elif key in ARROWS or key in actions:
                self.play("player", "not_now")
        elif key in ARROWS:
            if key not in self.held:
                self.held.append(key)
            g.hold(ARROWS[key])
        elif g.state != LIVE:
            pass
        elif key == pygame.K_SPACE:
            g.act(g.you, TAG)
        elif key == pygame.K_z:
            g.act(g.you, PULSE)
        elif key == pygame.K_x:
            g.set_guard(True)
        elif key == pygame.K_c:
            g.dash()
        self.show_events()

    def game_key_up(self, key):
        if key in self.held:
            self.held.remove(key)
            self.game.held = ARROWS[self.held[-1]] if self.held else None
        elif key == pygame.K_x:
            self.game.set_guard(False)
        self.show_events()

    def let_go(self):
        self.held = []
        if self.game:
            self.game.held = self.game.tapped = None
            self.game.set_guard(False)

    # ---- time, and sounds that go on by themselves -----------------------
    def busy(self):
        return self.game is not None and self.game.state in (LIVE, SET, SHOW)

    def advance(self, seconds):
        self.game.update(seconds)
        self.show_events()
        if self.game and self.game.state == LIVE:
            self.beat -= seconds
            if self.game.charge < LOW and self.beat <= 0:
                self.beat = 0.55 + self.game.charge / 60
                self.play("heart", "heart")
            self.listen_around(seconds)

    def reach_of(self, rival):
        far = self.game.distance(rival)
        return 2 if far <= TAG.far else 1 if far <= PULSE.far else 0

    def listen_around(self, seconds):
        """Challengers and the goal take turns, so two never sound at once.

        The nearest challenger comes first. During a windup all of them wait,
        so nothing hides it.
        """
        g = self.game
        self.quiet -= seconds
        for name in self.due:
            self.due[name] -= seconds
        if any(r.phase in (WINDUP, STRIKE) and g.visible(r.place)
               for r in g.rivals):
            self.quiet = max(self.quiet, 0.12)
            return
        if self.quiet > 0:
            return
        for rival in sorted(g.rivals, key=g.distance):
            if g.visible(rival.place) and self.due.get(
                    rival.slot, 0) <= 0:
                self.due[rival.slot] = 0.45 + 0.09 * g.distance(rival)
                self.quiet = 0.24
                self.at("rival", rival.place, "rival_here", rival.slot,
                        self.above(rival.place), self.reach_of(rival))
                return
        if self.due.get("goal", 0) > 0:
            return
        goal, way = g.goal(), g.way_on()
        self.quiet = 0.2
        if way:
            self.due["goal"] = 1.8
            self.play("goal", "way_on", way, side=way * SIDE, reach=SIDE)
        elif goal and self.chosen["Sparkle of tokens"] == "on":
            x, y = g.you.place
            far = abs(goal[0] - x) + abs(goal[1] - y)
            self.due["goal"] = 0.45 + 0.08 * far
            self.at("goal", goal, "exit_here" if goal == g.floor.exit
                    else "token_here", self.above(goal))

    def above(self, place):
        return place[1] - self.game.you.place[1]

    def at(self, group, place, name, *details):
        """Play a sound from its place, seen from yours."""
        self.play(group, name, *details,
                  side=place[0] - self.game.you.place[0], reach=SIDE)

    # ---- what happened ---------------------------------------------------
    def show_events(self):
        for name, *details in self.game.take_events() if self.game else ():
            handler = getattr(self, "on_" + name.replace(" ", "_"), None)
            if handler:
                handler(*details)

    def rival(self, slot):
        return next((r for r in self.game.rivals if r.slot == slot), None)

    def from_rival(self, group, slot, name, *details):
        rival = self.rival(slot)
        place = rival.place if rival else self.game.you.place
        self.at(group, place, name, *details)

    def on_set(self):
        self.play("arcade", "get_set")

    def on_go(self):
        self.play("arcade", "go")
        self.calm()
        if self.held:                    # an arrow that is down already
            self.game.held = ARROWS[self.held[-1]]

    def on_step(self, place):
        self.play("player", "step", place[1],
                  place in self.game.floor.slow,
                  side=place[0] - self.game.camera - 5.5, reach=SIDE)

    def on_dash(self, place):
        self.play("player", "my_dash")

    def on_bump(self, why):
        self.play("floor", "bump", why)

    def on_ahead(self, why):
        self.play("floor", "ahead", why)

    def on_fence(self, column, is_open):
        place = column, self.game.you.place[1]
        if self.game.visible(place):
            self.at("floor", place, "fence", is_open)

    def on_token(self, number):
        self.play("result", "got_token", number)
        self.due["goal"] = 0.6

    def on_exit_opens(self):
        self.play("arcade", "exit_opens")
        self.message = "The exit is open."

    def on_half_way(self):
        self.play("arcade", "half_way")
        self.message = "Half way. You go on from here if you lose a try."

    def on_arrives(self, slot, title):
        self.due[slot], self.quiet = 0.5, 0.45
        self.from_rival("rival", slot, "arrives", slot)
        self.message = f"Challenger {slot + 1}: {title}."

    def on_windup(self, slot, name, seconds):
        if slot < 0:
            self.play("player", "my_windup", name)
        else:
            self.channels["rival"].stop()
            self.channels["goal"].stop()
            self.from_rival("warning", slot, "windup", slot, name, seconds)

    def on_guard(self, slot):
        if slot < 0:
            self.play("player", "my_guard")
        else:
            self.from_rival("rival", slot, "rival_guard", slot)

    def on_guard_down(self, slot):
        if slot < 0:
            self.play("player", "my_guard_down")

    def on_locked(self):
        self.play("player", "locked")

    def on_tired(self):
        self.play("player", "tired")

    def on_miss(self, slot):
        self.play("result", "my_miss" if slot < 0 else "rival_miss")

    def on_blocked(self, slot):
        self.play("result", "stopped" if slot < 0 else "parry")

    def on_tagged(self, slot, points, sparks):
        rival = self.rival(slot)
        if not rival or rival.phase != STRIKE:
            self.channels["warning"].stop()   # its windup is over too
        self.play("result", "tagged", points)

    def on_goes_home(self, slot, title):
        self.play("arcade", "goes_home", slot)
        self.message = f"{title} goes home."

    def on_drained(self, slot, name):
        self.play("result", "drained", name)

    def on_time(self, left):
        self.play("clock", "tick")

    def on_judged(self, how):
        self.announce(0.3, {
            "guarded": "Guarded.", "away": "It missed you.",
            "tagged": "Tagged. Press X just before the sound ends."}[how],
            needed=True)

    def on_try_lost(self, why, left):
        self.channels["warning"].stop()
        self.play("arcade", "try_lost")
        if left:
            why = "Time is up." if why == "time" else "Out of charge."
            place = "the middle" if self.game.half else "the start"
            self.announce(0.7, f"{why} {plural(left, 'try')} left. Back to "
                          f"{place}.".replace("trys", "tries"))

    def on_sector_done(self, number, bonus):
        g = self.game
        self.channels["warning"].stop()
        self.play("arcade", "sector_done")
        if g.state != OVER:
            self.announce(1.0, f"Sector done, {plural(bonus, 'point')} more. "
                          f"Score {g.score}. {self.sector_text()}",
                          needed=True)

    def on_over(self, won):
        g = self.game
        self.play("arcade", "victory" if won else "defeat")
        text = ("You walked through all sectors!" if won else
                f"No tries left, after {plural(g.tally.sectors, 'sector')}.")
        self.announce(1.4, f"{text} Your score is {g.score}."
                      f"{self.after_words()}", needed=True)

    def after_words(self):
        if self.turns is not None:
            self.turns.append(self.game.score)
            if len(self.turns) == 1:
                return " Player 2, press Enter to walk the same sectors."
            one, two = self.turns
            who = ("It is a tie." if one == two else
                   f"Player {1 if one > two else 2} wins, {max(one, two)} to "
                   f"{min(one, two)}.")
            return f" {who} Press Enter for the menu."
        extra = (self.keep_record(self.record, self.game.score)
                 if self.record and self.game.score else "")
        return f"{extra} Press Enter for the menu."

    def after_walk(self):
        if self.turns is not None and len(self.turns) == 1:
            rules, seed, turns = self.restart[0], self.game.seed, self.turns
            self.start(rules, "Player 2. ", turns=turns, seed=seed)
        else:
            self.leave_game()

    # ---- words -----------------------------------------------------------
    def sector_text(self):
        g = self.game
        if g.rules.drill == "windup":
            return "Press Space to start."
        name = "" if g.practice else (
            f"Sector {g.number + 1}" + (
                "" if g.rules.endless else f" of {g.rules.sectors}")
            + f": {g.sector.title}. {g.sector.about}. ")
        task = ("Walk to the exit on the right. "
                if g.rules.drill == "walk" else
                f"Collect {plural(g.sector.need, 'token')}, then go to the "
                "exit on the right. ")
        return f"{name}{task}Press Space to start."

    def where(self, place):
        """A place, as seen from yours."""
        x = place[0] - self.game.you.place[0]
        y = self.above(place)
        parts = []
        if x:
            parts.append(plural(abs(x), "column") + (
                " right" if x > 0 else " left"))
        if y:
            parts.append(plural(abs(y), "row") + (" up" if y > 0
                                                  else " down"))
        return " and ".join(parts) or "right here"

    def goal_text(self):
        g = self.game
        seen = sorted((t for t in g.floor.tokens if g.visible(t)),
                      key=lambda t: abs(t[0] - g.you.place[0])
                      + abs(self.above(t)))
        text = f"{g.found} of {g.sector.need} tokens. "
        if g.rules.drill == "walk":
            text = ""
        if seen:
            text += "In sight: " + "; ".join(map(self.where, seen)) + ". "
        elif g.floor.tokens:
            text += "No token in sight. "
        text += f"The exit is {'open' if g.exit_open else 'closed'}"
        if g.visible(g.floor.exit):
            text += f", {self.where(g.floor.exit)}"
        way = g.way_on()
        return text + "." + (
            f" Walk {'right' if way > 0 else 'left'}." if way else "")

    def rivals_text(self):
        g = self.game
        parts = [
            f"Challenger {r.slot + 1}, {r.style.title}: "
            f"{self.where(r.place)}, {plural(r.sparks, 'spark')}"
            + {WINDUP: ", winding up", "guard": ", on guard",
               "recovery": ", recovering"}.get(r.phase, "") + "."
            for r in sorted(g.rivals, key=g.distance) if g.visible(r.place)]
        return " ".join(parts) or "No challenger in sight."

    def around_text(self):
        g = self.game
        x, y = g.you.place
        parts = []
        for way, name in WAY_NAMES.items():
            place = x + way[0], y + way[1]
            why = WHY[g.blocked(place)]
            if place == g.floor.exit:
                why = "the exit, " + ("open" if g.exit_open else "closed")
            elif place in g.floor.slow:
                why = "a slow square"
            parts.append(f"{name}: {why}.")
        for fence in g.floor.fences:
            if fence.column != x and g.visible((fence.column, y)):
                side = plural(abs(fence.column - x), "column")
                parts.append(f"A fence {side} "
                             f"{'right' if fence.column > x else 'left'}, "
                             f"{'open' if fence.open else 'closed'}.")
        return " ".join(parts)

    def place_text(self):
        g = self.game
        x, y = g.you.place
        slow = " A slow square." if g.you.place in g.floor.slow else ""
        return (f"Column {x + 1} of {g.floor.columns}, row {y + 1} of "
                f"{ROWS}.{slow}")

    def energy_text(self):
        g = self.game
        text = (f"Charge {round(g.charge)} of {FULL:.0f}. Energy "
                f"{round(g.you.energy)}.")
        if not g.practice:
            text += f" {plural(g.tries, 'try')} left.".replace("trys",
                                                               "tries")
        return text

    def score_text(self):
        g = self.game
        if g.rules.drill == "windup":
            t = g.trial
            return f"You answered {t.good} of {plural(t.count, 'windup')}."
        if g.practice:
            return f"Practice. {g.found} of {g.sector.need} tokens."
        total = "" if g.rules.endless else f" of {g.rules.sectors}"
        return (f"Score {g.score}. Sector {g.number + 1}{total}, "
                f"{g.sector.title}.")

    def clock_text(self):
        g = self.game
        if g.practice or not g.rules.clock:
            return "There is no time limit."
        return f"{plural(int(g.clock + 0.99), 'second')} left."

    def numbers_text(self):
        t = self.game.tally
        return (f"{plural(t.tokens, 'token')}. {t.tags} of "
                f"{plural(t.tried, 'tag')} scored. "
                f"{plural(t.sent_home, 'challenger')} sent home. You guarded "
                f"{t.guarded}, and were tagged "
                f"{plural(t.taken, 'time')}.")

    def go_on_text(self):
        return ("Press Enter to go on." if self.game.state == OVER
                else "Press Space.")

    def score_line(self):
        g = self.game
        if g.practice:
            return self.score_text()
        return f"{self.score_text()}   {self.clock_text()}"

    def prompt(self):
        return {READY: "Space: start", SET: "Get ready",
                OVER: "Enter: go on"}.get(self.game.state, "")

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "The walk is over. Press Enter to go on."
        if g.state == READY:
            return "Press the Space bar to start the sector."
        goal = ("Walk toward the hum of the exit." if g.exit_open else
                "Walk toward the sparkle, and collect tokens.")
        return (f"{goal} When a buzz has two bells after it, press Space to "
                "tag. When you hear a rising sound, press X just before it "
                "ends.")

    # ---- the sound lessons -----------------------------------------------
    def learn_items(self):
        slow = LEVELS["standard"].slow
        items = [(f"Your step in row {row + 1}", "player", "step",
                  (row, False), 0) for row in range(ROWS)]
        items += [
            ("A slow square", "player", "step", (2, True), 0),
            ("The nearest token, to your right", "goal", "token_here", (0,),
             (3, SIDE)),
            ("The nearest token, to your left", "goal", "token_here", (0,),
             (-3, SIDE)),
            ("The nearest token, higher up", "goal", "token_here", (2,), 0),
            ("The nearest token, lower down", "goal", "token_here", (-2,),
             0),
            ("The open exit, to your right", "goal", "exit_here", (0,),
             (3, SIDE)),
            ("The open exit, higher up", "goal", "exit_here", (2,), 0),
            ("The open exit, lower down", "goal", "exit_here", (-2,), 0),
            ("Nothing in sight: walk right", "goal", "way_on", (1,),
             (SIDE, SIDE)),
            ("Nothing in sight: walk left", "goal", "way_on", (-1,),
             (-SIDE, SIDE)),
            ("You take a token", "result", "got_token", (1,), 0),
            ("The exit opens", "arcade", "exit_opens", (), 0),
            ("Half way", "arcade", "half_way", (), 0)]
        for why, words in (("blocker", "a blocker"), ("edge", "the edge"),
                           ("fence", "a closed fence"),
                           ("exit", "the closed exit")):
            items.append((f"You walk into {words}", "floor", "bump", (why,),
                          0))
        items += [
            ("You walk into a challenger", "floor", "bump", ("rival",), 0),
            ("The next square is blocked", "floor", "ahead", ("blocker",),
             0),
            ("The next square is a closed fence", "floor", "ahead",
             ("fence",), 0),
            ("A fence opens, to your right", "floor", "fence", (True,),
             (2, SIDE)),
            ("A fence closes, to your right", "floor", "fence", (False,),
             (2, SIDE))]
        for slot in (0, 1):
            who = f"Challenger {slot + 1}"
            items += [
                (f"{who} arrives", "rival", "arrives", (slot,), (5, SIDE)),
                (f"{who}, to your right", "rival", "rival_here",
                 (slot, 0, 0), (4, SIDE)),
                (f"{who}, to your left", "rival", "rival_here",
                 (slot, 0, 0), (-4, SIDE)),
                (f"{who}, higher up", "rival", "rival_here", (slot, 2, 0),
                 (3, SIDE)),
                (f"{who}, lower down", "rival", "rival_here", (slot, -2, 0),
                 (3, SIDE)),
                (f"{who}, in reach of your pulse", "rival", "rival_here",
                 (slot, 0, 1), (2, SIDE)),
                (f"{who}, in reach of your tag", "rival", "rival_here",
                 (slot, 0, 2), (1, SIDE)),
                (f"{who} is about to tag you", "warning", "windup",
                 (slot, "tag", round(TAG.windup * slow, 3)), (1, SIDE)),
                (f"{who} is about to pulse", "warning", "windup",
                 (slot, "pulse", round(PULSE.windup * slow, 3)), (2, SIDE)),
                (f"{who} guards", "rival", "rival_guard", (slot,),
                 (1, SIDE)),
                (f"{who} goes home", "arcade", "goes_home", (slot,), 0)]
        return items + [
            ("You start a tag", "player", "my_windup", ("tag",), 0),
            ("You start a pulse", "player", "my_windup", ("pulse",), 0),
            ("Your tag scores 1 point", "result", "tagged", (1,), 0),
            ("Your pulse scores 2 points", "result", "tagged", (2,), 0),
            ("A tag takes charge from you", "result", "drained", ("tag",),
             0),
            ("A pulse takes more charge from you", "result", "drained",
             ("pulse",), 0),
            ("Your guard stops it", "result", "parry", (), 0),
            ("A challenger's guard stops you", "result", "stopped", (), 0),
            ("You miss", "result", "my_miss", (), 0),
            ("A challenger misses", "result", "rival_miss", (), 0),
            ("Your guard goes up", "player", "my_guard", (), 0),
            ("Your guard goes down", "player", "my_guard_down", (), 0),
            ("You take a quick step", "player", "my_dash", (), 0),
            ("Not yet: you are still busy", "player", "locked", (), 0),
            ("Too tired for that", "player", "tired", (), 0),
            ("Your charge is low", "heart", "heart", (), 0),
            ("You lose a try", "arcade", "try_lost", (), 0),
            ("Get ready", "arcade", "get_set", (), 0),
            ("Go", "arcade", "go", (), 0),
            ("30, 10, 5, 3, 2 or 1 seconds left", "clock", "tick", (), 0),
            ("The sector is done", "arcade", "sector_done", (), 0),
            ("You walked through all sectors", "arcade", "victory", (), 0),
            ("No tries left", "arcade", "defeat", (), 0)]

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (g.state, g.score, g.number, g.found, g.tries,
                int(g.clock + 0.99), round(g.charge),
                tuple(f.open for f in g.floor.fences), len(g.floor.tokens),
                *((a.slot, a.place, a.phase, round(a.left * 30), a.sparks,
                   round(a.energy), round(a.safe * 10))
                  for a in (g.you, *g.rivals)))

    def draw_board(self, surface):
        self.panel.draw(surface, self.game)


if __name__ == "__main__":
    shell.main(App)
