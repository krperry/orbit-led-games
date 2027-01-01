"""What the programs of all duels share: keys, sounds and words.

A game's main.py makes a subclass, with its menus, help and names. The rules
are in duel.py and game.py.
"""
import pygame

from duel import (DOWN, FULL, GUARD, IDLE, LEFT, LIVE, LOW, OVER, READY,
                  RECOVERY, RIGHT, SET, SHOW, STRIKE, UP, WINDUP)
from gamemenu import GameMenu
from shell import ON_OFF, VOLUMES, Shell, plural

ARROWS = {pygame.K_UP: UP, pygame.K_DOWN: DOWN,
          pygame.K_LEFT: LEFT, pygame.K_RIGHT: RIGHT}
AGAIN = "Start this game again"
CAREER_LEVELS = ("easy", "standard", "standard", "challenging")
CAREER, TWO = "Career", "Two players, one after the other"


class Bout(GameMenu, Shell):
    # ---- what each game fills in -----------------------------------------
    GAME: type                           # the class with the rules
    FIELD = "ring"                       # what the field is called
    TOUCH = "touch"                      # what scores
    ACTIONS = ("quick touch", "power touch", "feint")
    LOWER, HIGHER = None, None           # the keys for another zone
    ROUND = "Round"
    # ---- shared ----------------------------------------------------------
    CHANNELS = {
        "player": "Player volume", "rival": "Opponent volume",
        "warning": "Windup volume", "result": "Result volume",
        "heart": "Energy volume", "clock": "Clock volume",
        "arcade": "Bell volume"}
    VOLUME_LINES = ("Player volume", "Opponent volume", "Windup volume",
                    "Result volume", "Energy volume", "Clock volume",
                    "Bell volume")
    VOLUME_OPTIONS = {
        "Player volume": (VOLUMES, "60"),
        "Opponent volume": (VOLUMES, "80"),
        "Windup volume": (VOLUMES, "100"),
        "Result volume": (VOLUMES, "100"),
        "Energy volume": (VOLUMES, "80"),
        "Clock volume": (VOLUMES, "40"),
        "Bell volume": (VOLUMES, "80"),
        "Pulse of the opponent": (ON_OFF, "on")}
    ALWAYS = ("arcade", "result")
    MODES = ("Fight the computer", "Easy match", "Challenging match", CAREER,
             TWO, "Custom match")

    def __init__(self, **more):
        self.held: list[int] = []        # arrow keys that are down
        self.pulse = self.beat = 0.0     # until the rival, or your heart
        self.message_left = ""           # said together with the next one
        self.last_score = [0, 0]         # when it was told
        self.left_field = False          # someone just did
        self.last_gap = 0                # the distance after the last step
        self.career: int | None = None   # opponents beaten so far
        self.turns: list | None = None   # results, when two take turns
        self.record = ""
        self.restart = (None, "", "", None, None)
        super().__init__(**more)

    # ---- starting --------------------------------------------------------
    def start(self, rules, words="", record="", career=None, turns=None,
              seed=None):
        self.restart = (rules, words, record, career, turns)
        self.record, self.career = record, career
        if seed is None:
            seed = self.rng.randrange(10 ** 9)
        self.turns = turns if turns is None else list(turns)
        self.game = self.GAME(rules, seed)
        self.pulse = self.beat = 0.0
        self.message_left, self.last_score = "", [0, 0]
        self.last_gap = self.game.gap
        self.begin(words + self.meet_text() + self.start_text())

    def start_again(self):
        rules, words, record, career, turns = self.restart
        if career is not None:           # a career starts from the bottom
            self.start_career(0)
        else:
            self.start(rules, words, record, None, turns and [])

    def start_career(self, beaten: int):
        styles = len(self.GAME.STYLES)
        level = CAREER_LEVELS[min(beaten, len(CAREER_LEVELS) - 1)]
        self.start(self.make_rules(level=level, style=beaten % styles,
                                   advanced=beaten >= styles - 1),
                   f"Career, match {beaten + 1}. ", career=beaten)

    def make_rules(self, **changes):
        """This game's rules with some changes."""
        raise NotImplementedError

    def custom_rules(self):
        raise NotImplementedError

    def try_out(self):
        self.start(self.make_rules(), seed=1)
        self.game.begin()

    def actions(self):
        c = self.chosen

        def drill(name, words):
            return lambda: self.start(self.make_rules(
                level=c["Difficulty"], drill=name,
                advanced=c["Moves"] == "advanced"), words)
        return {
            "Play": self.play_chosen,
            "Fight the computer": lambda: self.start(
                self.make_rules(style=0), "", "standard"),
            "Easy match": lambda: self.start(
                self.make_rules(level="easy", style=0), "Easy match. "),
            "Challenging match": lambda: self.start(
                self.make_rules(level="challenging", style=3, advanced=True),
                "Challenging match, with the advanced moves. ", "challenge"),
            CAREER: lambda: self.start_career(0),
            TWO: lambda: self.start(
                self.custom_rules(), "Two players. Both fight the same "
                "opponent, one after the other. Player 1 begins. ",
                turns=[]),
            "Custom match": lambda: self.start(
                self.custom_rules(), "Custom match. "),
            "Moving around": drill("move", "Moving around. "),
            "Scoring": drill("attack", "Scoring. "),
            "Reading one windup": drill("signal", "Reading one windup. "),
            "Reading mixed windups": drill(
                "mixed", "Reading mixed windups. "),
            "Sparring": lambda: self.start(self.make_rules(
                level="easy", drill="spar",
                advanced=c["Moves"] == "advanced"), "Sparring. "),
            AGAIN: self.start_again}

    # ---- keys ------------------------------------------------------------
    def game_key(self, key):
        g = self.game
        ask = {pygame.K_s: self.score_text, pygame.K_d: self.place_text,
               pygame.K_l: self.place_text,
               pygame.K_e: self.energy_text, pygame.K_g: self.doing_text,
               pygame.K_p: self.doing_text,
               pygame.K_t: self.clock_text, pygame.K_k: self.numbers_text}
        if key in (self.LOWER, self.HIGHER):
            if g.zones and g.state != OVER:
                g.aim(0, 1 if key == self.HIGHER else -1)
            else:
                self.play("player", "not_now")
        elif key in ask:
            self.say(ask[key]())
        elif g.state == OVER:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.after_match()
                return
        elif g.state == READY:
            if key in (pygame.K_SPACE, pygame.K_RETURN):
                self.be_quiet()
                g.begin()
            elif key in ARROWS or key in (pygame.K_z, pygame.K_x,
                                          pygame.K_c, pygame.K_v):
                self.play("player", "not_now")
        elif key in ARROWS:
            if key not in self.held:
                self.held.append(key)
            g.hold(ARROWS[key])
        elif self.other_key(key) or g.state != LIVE:
            pass
        elif key == pygame.K_SPACE:
            g.act(0, 0)
        elif key == pygame.K_z:
            g.act(0, 1)
        elif key == pygame.K_v and len(g.sport.actions) > 2 \
                and g.rules.advanced:
            g.act(0, 2)
        elif key == pygame.K_x:
            g.set_guard(True)
        elif key == pygame.K_c:
            g.dash(0)
        self.show_events()

    def other_key(self, key) -> bool:
        """A key that only one game has. True if it was used."""
        return False

    def game_key_up(self, key):
        if key in self.held:
            self.held.remove(key)
            self.game.hold(ARROWS[self.held[-1]] if self.held else None)
        elif key == pygame.K_x:
            self.game.set_guard(False)
        self.show_events()

    def let_go(self):
        self.held = []
        if self.game:
            self.game.held = self.game.tapped = None
            self.game.set_guard(False)

    # ---- time ------------------------------------------------------------
    def busy(self):
        return self.game is not None and self.game.state in (LIVE, SET, SHOW)

    def advance(self, seconds):
        self.game.update(seconds)
        self.show_events()
        if self.game and self.game.state == LIVE:
            self.listen_around(seconds)

    def side(self, who=1):
        """How far to the right of you the rival is."""
        a, b = (fighter.place for fighter in self.game.fighters)
        return b[0] - a[0] if who else 0

    @property
    def above(self):
        a, b = (fighter.place for fighter in self.game.fighters)
        return b[1] - a[1]

    @property
    def reach(self):
        """0: nothing reaches. 1: only the slow one. 2: the quick one."""
        quick, slow = self.game.sport.actions[:2]
        return (2 if self.game.reaches(quick) else
                1 if self.game.reaches(slow) else 0)

    def presence(self):
        """What the pulse tells."""
        return self.above, self.reach

    def closer(self):
        """1 if the last step brought you together, -1 if apart."""
        before, self.last_gap = self.last_gap, self.game.gap
        return (before > self.last_gap) - (before < self.last_gap)

    def from_rival(self, group, name, *details):
        self.play(group, name, *details, side=self.side(),
                  reach=self.game.sport.columns - 1)

    def listen_around(self, seconds):
        """The sounds that go on by themselves."""
        g = self.game
        you, rival = g.fighters
        self.beat -= seconds
        if you.energy < LOW and self.beat <= 0:
            self.beat = 0.55 + you.energy / 60
            self.play("heart", "heart")
        self.pulse -= seconds
        if rival.phase in (WINDUP, STRIKE):
            self.pulse = max(self.pulse, 0.15)   # nothing hides a windup
        elif self.pulse <= 0:
            self.pulse = 0.24 + 0.13 * g.gap
            if self.chosen["Pulse of the opponent"] == "on":
                self.from_rival("rival", "presence", *self.presence())

    # ---- what happened ---------------------------------------------------
    def show_events(self):
        for kind, *details in self.game.take_events() if self.game else ():
            handler = getattr(self, "on_" + kind.replace(" ", "_"), None)
            if handler:
                handler(*details)

    def zone_name(self, zone):
        return self.game.zones[zone] if self.game.zones else ""

    def name(self, who):
        return "you" if who == 0 else self.game.style.title

    def on_set(self):
        self.play("arcade", "get_set")

    def on_go(self):
        self.play("arcade", "go")
        self.pulse, self.beat = 0.25, 0.4
        if self.held:                    # an arrow that is down already
            self.game.held = ARROWS[self.held[-1]]

    def on_step(self, who, place):
        closer = self.closer()
        if who:
            self.from_rival("rival", "rival_step", self.above, closer)
            self.pulse = max(self.pulse, 0.2)
        else:
            middle = self.game.sport.columns // 2
            self.play("player", "step", place[1], side=place[0] - middle,
                      reach=middle)
            self.pulse = min(self.pulse, 0.12)

    def on_dash(self, who, place):
        self.closer()
        if who:
            self.from_rival("rival", "rival_dash", self.above)
        else:
            self.play("player", "my_dash")
        self.pulse = min(self.pulse, 0.2)

    def on_edge(self, who):
        if not who:
            self.play("player", "edge")

    def on_bump(self, who):
        if not who:
            self.play("player", "bump")

    def on_locked(self, who):
        if not who:
            self.play("player", "locked")

    def on_tired(self, who):
        if not who:
            self.play("player", "tired")

    def on_windup(self, who, name, zone, seconds):
        if who:
            self.channels["rival"].stop()
            self.from_rival("warning", "windup", name, seconds,
                            self.zone_name(zone))
        else:
            self.play("player", "my_windup", name)

    def on_guard(self, who, zone):
        if who:
            self.from_rival("rival", "rival_guard", self.zone_name(zone))
            self.pulse = max(self.pulse, 0.2)
        else:
            self.play("player", "my_guard")

    def on_guard_down(self, who):
        if who:
            self.from_rival("rival", "rival_guard_down")
        else:
            self.play("player", "my_guard_down")

    def on_zone(self, who, zone):
        if who:
            self.from_rival("rival", "rival_zone", self.zone_name(zone))
            self.pulse = max(self.pulse, 0.3)
        else:
            self.play("player", "my_zone", self.zone_name(zone))

    def on_same_zone(self, who, zone):
        if not who:
            self.play("player", "locked")

    def on_touch(self, who, name, points):
        self.stop_windup(who)
        self.play("result", "struck" if who else "scored", points)

    def stop_windup(self, who):
        """A touch stops the other's windup, so its sound must stop too."""
        if not who:
            self.channels["warning"].stop()

    def on_blocked(self, who):
        self.play("result", "parry" if who else "stopped")

    def on_miss(self, who):
        self.play("result", "rival_miss" if who else "my_miss")

    def on_clash(self):
        self.play("result", "clash")

    def on_time(self, left):
        self.play("clock", "tick")

    def on_exit(self, who, costs):
        self.play("arcade", "warning")
        name = "You" if who == 0 else self.game.style.title
        self.left_field = True
        self.message_left = (f"{name} left the {self.FIELD}. " + (
            "That costs a point. " if costs else
            "That was a warning. Next time it costs a point. "))

    def on_pause(self, why):
        g = self.game
        if why == "clash":
            text = "Both at once. No point."
        elif self.left_field:
            text, self.last_score = "", list(g.score)
            self.left_field = False
        else:
            text = f"Point for {self.scorer()}."
        text += " " if text else ""
        self.announce(0.45, f"{self.message_left}{text}{g.score[0]} to "
                      f"{g.score[1]}.")
        self.message_left = ""

    def scorer(self):
        """Who scored last, from the difference to the last score."""
        before, now = self.last_score, list(self.game.score)
        self.last_score = now
        return self.name(1 if now[1] > before[1] else 0)

    def on_judged(self, how, early):
        zones = self.game.zones
        limit = self.game.sport.guard_time
        if how == "blocked":
            text = f"Blocked. You were {early:.1f} seconds early."
        elif how == "away":
            text = "It missed you."
        elif early is None:
            text = "You did not guard."
        elif early >= limit - 0.02:
            text = "Too early. Your guard was down again."
        elif early <= self.game.sport.guard_rise + 0.01:
            text = "A little too late."
        else:
            text = "Wrong height." if zones else "Your guard was down."
        self.announce(0.4, text, needed=True)

    # ---- rounds and the end ----------------------------------------------
    def on_round(self, number, won, a, b):
        self.play("arcade", "ring_bell", 3)
        g = self.game
        self.last_score = [0, 0]
        if g.rules.rounds == 1:
            return
        who = ("is a tie" if won is None else
               f"goes to {self.name(won)}")
        self.message_left += (f"{self.ROUND} {number} {who}, {a} to {b}. ")
        if g.state != OVER and number < g.rules.rounds \
                and max(g.rounds) <= g.rules.rounds // 2:
            self.announce(1.1, f"{self.message_left}Press Space for "
                          f"{self.ROUND.lower()} {number + 1}.", needed=True)
            self.message_left = ""

    def on_extra(self):
        self.play("arcade", "ring_bell", 3)
        self.last_score = list(self.game.score)
        self.announce(1.1, "A tie! The next one who scores wins. Press "
                      "Space.", needed=True)

    def on_over(self, winner, how):
        g = self.game
        mine = winner == 0
        self.play("arcade", "victory" if mine else "defeat" if winner == 1
                  else "ring_bell", *((3,) if winner is None else ()))
        text = ("The match is a tie." if winner is None else
                "You win the match!" if mine else
                f"{g.style.title} wins the match.")
        points = f" {g.tally[0].points} points to {g.tally[1].points}."
        more = self.after_words(mine)
        self.announce(1.4, f"{self.message_left}{self.end_words(how)}{text}"
                      f"{points}{more}", needed=True)
        self.message_left = ""

    def end_words(self, how):
        return ""

    def after_words(self, mine):
        """Records, the next opponent, or the other player's turn."""
        g = self.game
        margin = g.tally[0].points - g.tally[1].points
        if self.career is not None:
            if not mine:
                return (f" Your career ends with "
                        f"{plural(self.career, 'win')}. Press Enter for the "
                        "menu.")
            self.career += 1
            extra = self.keep_record("career", self.career)
            return f"{extra} Press Enter for the next opponent."
        if self.turns is not None:
            self.turns.append((bool(mine), margin))
            if len(self.turns) == 1:
                return " Player 2, press Enter to fight the same opponent."
            one, two = self.turns
            who = ("Both did equally well." if one == two else
                   f"Player {1 if one > two else 2} did better.")
            return f" {who} Press Enter for the menu."
        extra = (self.keep_record(self.record, margin) if self.record
                 and mine else "")
        return f"{extra} Press Enter for the menu."

    def after_match(self):
        won = self.game.winner == 0
        if self.career is not None and won:
            self.start_career(self.career)
        elif self.turns is not None and len(self.turns) == 1:
            rules, _, _, _, _ = self.restart
            seed, turns = self.game.seed, self.turns
            self.start(rules, "Player 2. ", turns=turns, seed=seed)
            self.turns = turns
        else:
            self.leave_game()

    # ---- words -----------------------------------------------------------
    def meet_text(self):
        """Who you meet, and what is special about them."""
        g = self.game
        if g.practice:
            return ""
        return f"Your opponent is {g.style.title}, who {g.style.about}. "

    def start_text(self):
        g = self.game
        return {
            "move": "Your opponent stands still. Walk around, and hear how "
                    "the pulse changes. ",
            "attack": "Your opponent stands still and does not guard. Go "
                      "there, and score. ",
            "signal": "Your opponent does the same thing again and again. "
                      "Guard with X, just before the rising sound ends. ",
            "mixed": "Now the windups are mixed. Guard with X, just before "
                     "each one ends. ",
            "spar": "An easy opponent, and no clock. ",
        }.get(g.rules.drill, "") + "Press Space to start."

    def place_text(self):
        g = self.game
        x, y = g.fighters[0].place
        rows = (f", row {y + 1} of {g.sport.rows}" if g.sport.rows > 1
                else "")
        side, above = self.side(), self.above
        where = [plural(abs(side), "column") + (
            " right" if side > 0 else " left")] if side else []
        if above:
            where.append(plural(abs(above), "row") + (
                " up" if above > 0 else " down"))
        reach = {2: f"In reach of your {self.ACTIONS[0]}.",
                 1: f"In reach of your {self.ACTIONS[1]} only.",
                 0: "Out of reach."}[self.reach]
        return (f"{g.style.title}: {' and '.join(where)}. {reach} You are "
                f"in column {x + 1} of {g.sport.columns}{rows}.")

    def energy_text(self):
        you, rival = self.game.fighters
        return (f"Your energy: {round(you.energy)} of {FULL:.0f}. "
                f"{self.game.style.title}: {round(rival.energy)}.")

    def doing_text(self):
        """What both are doing now. Everyone can see and hear it too."""
        words = {IDLE: "ready", WINDUP: "winding up", STRIKE: "striking",
                 RECOVERY: "recovering", GUARD: "on guard"}
        g = self.game
        parts = []
        for who, name in ((0, "You are"), (1, f"{g.style.title} is")):
            fighter = g.fighters[who]
            zone = f", {g.zones[fighter.zone]}" if g.zones else ""
            parts.append(f"{name} {words[fighter.phase]}{zone}.")
        return " ".join(parts)

    def score_text(self):
        g = self.game
        t = g.trial
        if g.rules.drill in ("signal", "mixed"):
            return f"You answered {t.good} of {plural(t.count, 'windup')}."
        if g.rules.drill == "attack":
            t = g.tally[0]
            return (f"{t.scored} of {plural(t.tried, 'attempt')} "
                    "scored.")
        text = f"You {g.score[0]}, {g.style.title} {g.score[1]}."
        if g.rules.rounds > 1 and not g.practice:
            text += (f" {self.ROUND} {g.round} of {g.rules.rounds}. Won: you "
                     f"{g.rounds[0]}, {g.style.title} {g.rounds[1]}.")
        return text

    def clock_text(self):
        g = self.game
        if g.practice:
            return "There is no clock in practice."
        if g.extra:
            return "No clock. The next one who scores wins."
        return f"{plural(int(g.clock + 0.99), 'second')} left."

    def numbers_text(self):
        parts = []
        for who, name in ((0, "You"), (1, self.game.style.title)):
            t = self.game.tally[who]
            parts.append(f"{name}: {t.scored} of {t.tried} scored, "
                         f"{t.blocked} blocked, {t.missed} missed.")
        return " ".join(parts)

    def go_on_text(self):
        return ("Press Enter to go on." if self.game.state == OVER
                else "Press Space.")

    def score_line(self):
        if self.game.practice:
            return self.score_text()
        return f"{self.score_text()}   {self.clock_text()}"

    def prompt(self):
        g = self.game
        return {READY: "Space: start", SET: "Get ready",
                OVER: "Enter: go on"}.get(g.state, "")

    def what_to_do(self):
        g = self.game
        if g.state == OVER:
            return "The match is over. Press Enter to go on."
        if g.state == READY:
            return "Press the Space bar to start."
        return (f"Walk with the arrow keys until the pulse has a double bell "
                f"in it. Then Space is a {self.ACTIONS[0]}. When you hear a "
                "rising sound, press X just before it ends, to guard.")

    # ---- the sound lessons -----------------------------------------------
    def learn_items(self):
        sport = self.GAME.SPORT
        far, rows = sport.columns - 1, sport.rows
        middle = sport.columns // 2
        quick, slow, *feint = sport.actions
        items = [(f"Your step in row {row + 1}" if rows > 1 else "Your step",
                  "player", "step", (row,), 0) for row in range(rows)]
        items += [("Your step at the left edge", "player", "step",
                   (rows // 2,), (-middle, middle)),
                  ("Your step at the right edge", "player", "step",
                   (rows // 2,), (middle, middle))]
        for reach, words in ((0, "out of reach"),
                             (1, f"in reach of your {self.ACTIONS[1]} only"),
                             (2, f"in reach of your {self.ACTIONS[0]}")):
            if reach != 1 or slow.far > quick.far:
                items.append((f"The opponent's pulse to your right, {words}",
                              "rival", "presence", (0, reach),
                              (3 - reach, far)))
        items.append(("The opponent's pulse to your left", "rival",
                      "presence", (0, 0), (-3, far)))
        if rows > 1:
            items += [("The opponent's pulse, higher up than you", "rival",
                       "presence", (2, 0), 0),
                      ("The opponent's pulse, lower down than you", "rival",
                       "presence", (-2, 0), 0)]
        items += [("The opponent steps closer", "rival", "rival_step",
                   (0, 1), (2, far)),
                  ("The opponent steps away", "rival", "rival_step",
                   (0, -1), (2, far)),
                  ("The opponent takes a quick step", "rival", "rival_dash",
                   (0,), (2, far))]
        slow_down = self.GAME.LEVELS["standard"].slow
        zones = sport.zones or ("",)
        for action, name in zip(sport.actions, self.ACTIONS):
            time = round(action.windup * slow_down, 3)
            for zone in ("", *(z for z in zones if z not in ("", "middle"))):
                items.append((f"Windup of a {name}" + (
                    f", {zone}" if zone else ""), "warning", "windup",
                    (action.name, time, zone), (1, far)))
        for zone in sport.zones:
            items += [(f"You change to {zone}", "player", "my_zone",
                       (zone,), 0),
                      (f"The opponent changes to {zone}", "rival",
                       "rival_zone", (zone,), (1, far))]
        items += [(f"You start a {name}", "player", "my_windup",
                   (action.name,), 0)
                  for action, name in zip(sport.actions, self.ACTIONS)]
        points = sorted({a.points for a in sport.actions if a.real})
        items += [(f"You score {plural(n, 'point')}", "result", "scored",
                   (n,), 0) for n in points]
        items += [(f"The opponent scores {plural(n, 'point')}", "result",
                   "struck", (n,), 0) for n in points]
        return items + [
            ("Your guard stops it", "result", "parry", (), 0),
            ("The opponent's guard stops you", "result", "stopped", (), 0),
            ("You miss", "result", "my_miss", (), 0),
            ("The opponent misses", "result", "rival_miss", (), 0),
            ("Your guard goes up", "player", "my_guard", (), 0),
            ("Your guard goes down", "player", "my_guard_down", (), 0),
            ("The opponent's guard goes up", "rival", "rival_guard", ("",),
             (1, far)),
            ("The opponent's guard goes down", "rival", "rival_guard_down",
             (), (1, far)),
            ("You take a quick step", "player", "my_dash", (), 0),
            (f"The edge of the {self.FIELD}", "player", "edge", (), 0),
            ("The opponent is in your way", "player", "bump", (), 0),
            ("Not yet: you are still busy", "player", "locked", (), 0),
            ("Too tired for that", "player", "tired", (), 0),
            ("Your energy is low", "heart", "heart", (), 0),
            ("Get ready", "arcade", "get_set", (), 0),
            ("Go", "arcade", "go", (), 0),
            ("Ten, five, three, two or one second left", "clock", "tick", (),
             0),
            ("The end of a round", "arcade", "ring_bell", (3,), 0),
            ("You win the match", "arcade", "victory", (), 0),
            ("You lose the match", "arcade", "defeat", (), 0),
            *self.more_items()]

    def more_items(self):
        return []

    # ---- picture ---------------------------------------------------------
    def board_view(self):
        g = self.game
        return (g.state, tuple(g.score), tuple(g.rounds), g.round,
                int(g.clock + 0.99), *(
                    (f.place, f.phase, round(f.left * 30), f.zone,
                     f.action.name if f.action else "", round(f.energy))
                    for f in g.fighters), *self.more_view())

    def more_view(self):
        return ()

    def draw_board(self, surface):
        self.panel.draw(surface, self.game,
                        ("You", self.game.style.title))
