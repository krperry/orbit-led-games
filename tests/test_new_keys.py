"""The keys of the games that came with version 1.4."""
import re
import unittest

import helper  # noqa: F401
from games import GAMES
from play import (DELETE, DOTS, DOWN, END, HOME, LEAVE, LEFT, PAGE_DOWN,
                  PAGE_UP, RIGHT, SELECT, SPACE, TAB, UP, DOT7, DOT8, F3, F4,
                  Player, cell)


def play(folder, line="", kind="extended", **options):
    player = Player(folder)
    for name, value in options.items():
        player.app.set_option(name, value)
    player.start(line, kind)
    return player


def type_in(player, text):
    for letter in text:
        player.press(cell(letter))


class KeyTest(unittest.TestCase):
    def test_special_chords(self):
        Player("led-chess")
        import pygame
        from orbit import keys
        for code, key in ((DELETE, pygame.K_DELETE), (TAB, pygame.K_TAB),
                          (HOME, pygame.K_HOME), (END, pygame.K_END),
                          (PAGE_UP, pygame.K_PAGEUP),
                          (PAGE_DOWN, pygame.K_PAGEDOWN),
                          (3200 + 36, pygame.K_MINUS),
                          (3200 + 40, pygame.K_PERIOD)):
            self.assertEqual((key, 0), keys.translate(code, "led-chess",
                                                      keys.EXTENDED))

    def test_a_move_in_chess(self):
        player = play("led-chess", kind="original")
        type_in(player, "e2e4")
        player.press(SELECT)
        self.assertIn("From e2, your pawn. e To e4",
                      " ".join(player.host.said))
        self.assertTrue(player.app.now.game.record)

    def test_no_file_is_saved(self):
        for folder in ("led-chess", "led-checkers"):
            player = play(folder)
            said = len(player.host.said)
            player.press(cell("x"))
            self.assertEqual(said, len(player.host.said))

    def test_space_twice_shoots(self):
        for folder, kind in (("led-pinball", "original"),
                             ("led-pinball", "extended")):
            with self.subTest(folder, kind=kind):
                player = play(folder, kind=kind)
                player.wait(4)
                game = player.app.now.game
                player.press(SPACE)
                player.wait(0.3)
                self.assertEqual("shooting", game.state)
                player.press(SPACE)
                self.assertNotEqual("shooting", game.state)

    def test_the_meter_of_a_shot(self):
        for folder, line in (
                ("led-basketball-advanced", "Shooting practice"),
                ("led-soccer-advanced", "Shooting practice")):
            with self.subTest(folder):
                player = play(folder)
                player.app.start_play(line)
                game = player.app.now.game
                for _ in range(20):      # the first press may only start it
                    player.press(SPACE)
                    player.wait(0.2)
                    if game.state == "meter":
                        break
                    player.wait(0.5)
                self.assertEqual("meter", game.state)
                player.press(SPACE)
                self.assertNotEqual("meter", game.state)

    def test_lantern_shoots_until_the_next_press(self):
        player = Player("led-lantern")
        player.start()
        for _ in range(100):
            if player.app.game.state == "live":
                break
            player.press(SPACE)
            player.wait(0.5)
        game = player.app.game
        self.assertEqual("live", game.state)
        player.wait(0.5)
        for key in (SPACE, cell("f")):
            game.held.clear()
            player.run.presses.forget()
            player.press(key)
            self.assertEqual(1, len(game.held))
            player.wait(0.2)
            self.assertEqual(1, len(game.held))
            player.press(key)
            self.assertEqual(0, len(game.held))

    def test_the_far_side_in_tennis(self):
        two = Player("led-tennis")
        name, value = next(
            (name, value) for name, (values, _) in two.app.options.items()
            for value in values if value.startswith(("2", "two", "Two")))
        for kind, keys in (("original", {3003: "a", 3002: "x", 3001: "d"}),
                           ("extended", {3003: "a", 3001: "d", 3002: "f",
                                         3004: "r"})):
            player = play("led-tennis", kind=kind, **{name: value})
            self.assertFalse(player.app.now.alone)
            from orbit import keys as table
            for code, letter in keys.items():
                self.assertEqual((ord(letter), 0), table.translate(
                    code, "led-tennis", player.run.playing()))

    def test_shots_in_tennis_alone(self):
        player = play("led-tennis")
        from orbit import keys
        for code, letter in ((3003, "z"), (3006, "c"), (3004, "x"),
                             (3005, "v")):
            self.assertEqual((ord(letter), 0), keys.translate(
                code, "led-tennis", player.run.playing()))

    def test_the_defender_runs_until_the_next_press(self):
        for folder in ("led-basketball-advanced", "led-soccer-advanced",
                       "led-football-advanced"):
            with self.subTest(folder):
                player = play(folder, Players="2, taking turns")
                player.wait(0.5)
                import pygame
                now = player.app.now
                if "football" in folder:
                    player.press(cell("1"))
                player.press(SPACE)
                self.assertEqual("live", now.game.state)
                player.press(3001)
                self.assertIn(pygame.K_w, now.held)
                player.press(3003)       # another way, instead of the first
                self.assertNotIn(pygame.K_w, now.held)
                self.assertIn(pygame.K_a, now.held)
                player.press(3003)
                self.assertNotIn(pygame.K_a, now.held)

    def test_corners(self):
        import sys
        for folder, codes in (
                ("led-basketball-advanced", (3001, 3004, 3003, 3006)),
                ("led-peg-jump", (3393, 3400, 3396, 3424))):
            player = play(folder, kind="original")
            pg, keys = sys.modules["pygame"], sys.modules["orbit.keys"]
            self.assertEqual(
                [pg.K_HOME, pg.K_PAGEUP, pg.K_END, pg.K_PAGEDOWN],
                [keys.translate(code, folder, player.run.playing())[0]
                 for code in codes])

    def test_one_press_runs_and_the_next_one_stops(self):
        for folder, code, back in (
                ("led-basketball-advanced", LEFT, RIGHT),
                ("led-soccer-advanced", RIGHT, LEFT),
                ("led-football-advanced", RIGHT, LEFT)):
            with self.subTest(folder):
                player = play(folder)
                now = player.app.now
                if "football" in folder:
                    player.press(cell("1"))
                    player.press(SPACE)
                else:
                    player.press(SPACE)
                self.assertEqual("live", now.game.state)
                player.press(code)
                self.assertEqual(1, len(now.held))
                player.press(back)       # turns round at once
                self.assertEqual(1, len(now.held))
                player.press(3001)       # and to a corner
                self.assertEqual([(-1, 1)], list(now.held.values()))
                player.press(3001)
                self.assertEqual({}, now.held)

    def test_running_ends_with_the_play(self):
        player = play("led-soccer-advanced")
        now = player.app.now
        player.press(SPACE)
        player.press(RIGHT)
        self.assertEqual(1, len(now.held))
        now.game.state = "ready"
        player.wait(0.05)
        self.assertEqual({}, now.held)

    def test_an_arrow_aims_while_the_notes_rise(self):
        player = play("led-soccer-advanced")
        game = player.app.now.game
        player.press(SPACE)
        player.press(SPACE)
        self.assertEqual("meter", game.state)
        before = game.aim
        player.press(UP)
        self.assertEqual({}, player.app.now.held)
        player.wait(0.05)
        self.assertEqual(min(2, before + 1), game.aim)

    def test_lantern_turns_and_pushes_until_the_next_press(self):
        player = Player("led-lantern")
        player.start()
        game = player.app.game
        for _ in range(100):
            if game.state == "live":
                break
            player.press(SPACE)
            player.wait(0.5)
        game.held.clear()
        player.run.presses.forget()
        for code, action in ((RIGHT, "right"), (UP, "thrust"),
                             (DOWN, "brake")):
            player.press(code)
            player.wait(0.2)
            self.assertEqual(1, len(game.held), action)
            player.press(code)
            self.assertEqual(0, len(game.held), action)
        player.press(LEFT)
        player.press(RIGHT)              # instead of the first
        self.assertEqual(1, len(game.held))
        player.press(RIGHT)
        player.wait(0.2)
        heading = game.heading
        player.press(3006)               # a small turn
        player.wait(0.3)
        self.assertEqual(0, len(game.held))
        self.assertTrue(0 < game.heading - heading < 0.6)

    def test_the_paddle_goes_until_the_next_press(self):
        for kind in ("original", "extended"):
            with self.subTest(kind):
                player = play("led-brick-bounce", kind=kind)
                game = player.app.now.game
                player.press(RIGHT)
                self.assertTrue(game.slides)
                self.assertEqual(1, game.way)
                player.press(RIGHT)
                self.assertEqual(0, game.way)

    def presses(self, folder, kind, state, **codes):
        """What each key is, as a letter, a digit or the name of a key."""
        Player(folder)
        import pygame
        from orbit import keys
        for name, wanted in codes.items():
            for dot in name[1:]:
                code = {"s": SELECT, "e": DOT8, "f": F3}.get(
                    dot) or 3000 + int(dot)
                key = (getattr(pygame, wanted) if wanted.startswith("K_")
                       else ord(wanted))
                with self.subTest(folder, kind=kind, state=state, dot=dot):
                    self.assertEqual((key, 0), keys.translate(
                        code, folder, kind, state))

    def test_one_key_for_each_action(self):
        for folder, kind, state, codes in (
                ("led-basketball-advanced", "extended", "live",
                 dict(d25s="t", de="K_TAB", df="c")),
                ("led-basketball-advanced", "extended", "ready",
                 dict(ds="K_RETURN")),
                ("led-basketball-advanced", "extended", "theirs",
                 dict(d25s="K_RETURN", de="K_TAB")),
                ("led-basketball-advanced", "extended", "meter",
                 dict(ds="K_RETURN")),
                ("led-basketball-advanced", "original", "choose",
                 dict(d1="1", d2="2", d3="3")),
                ("led-basketball-advanced", "original", "live",
                 dict(d25se="t")),
                ("led-basketball-advanced", "two extended", "live",
                 dict(ds="t", de="K_TAB", d2="f", d5="q")),
                ("led-soccer-advanced", "original", "live",
                 dict(d25s="t", de="K_TAB", df="v")),
                ("led-soccer-advanced", "two extended", "live",
                 dict(ds="t", de="K_TAB", d2="f", d5="q")),
                ("led-football-advanced", "extended", "set",
                 dict(d1="1", d2="2", d3="3", de="K_TAB", ds="K_RETURN")),
                ("led-football-advanced", "extended", "live",
                 dict(d2="g", d5="b", ds="K_RETURN", de="K_TAB", df="k")),
                ("led-football-advanced", "original", "set",
                 dict(d25="t", ds="K_RETURN", df="k")),
                ("led-football-advanced", "two extended", "live",
                 dict(d1="w", d4="s", ds="K_RETURN", de="K_TAB")),
                ("led-football", "extended", "live", dict(d25="k")),
                ("led-basketball", "extended", "live", dict(d25="r")),
                ("led-baseball", "extended", "ready", dict(d25="t")),
                ("led-hockey", "extended", "live", dict(d5="b")),
                ("led-sub-chase", "extended", "live", dict(d25="f", d36="t")),
                ("led-lantern", "extended", "live", dict(d25="f")),
                ("led-pinball", "extended", "moving",
                 dict(d123="K_LEFT", d456="K_RIGHT", ds="f")),
                ("led-pinball", "original", "ready",
                 dict(d1="1", d2="2", d3="3", d6="K_RIGHT")),
                ("led-ski-slalom", "extended", "ready", dict(d25="p")),
                ("led-maze", "extended", "play", dict(d5="m", d6="h")),
                ("led-darts", "extended", "play",
                 dict(d3="b", d4="s", d5="d", d6="t")),
                ("led-blackjack", "original", "play",
                 dict(d3="p", d4="h", d5="s", d6="x")),
                ("led-blackjack", "extended", "play", dict(d6="d")),
                ("led-bridge", "extended", "bid", dict(d3="p", d6="x")),
                ("led-merlin", "original", "play",
                 dict(d3="n", d4="m", d5="h", d6="c"))):
            self.presses(folder, kind, state, **codes)

    def test_one_key_passes(self):
        for folder in ("led-basketball-advanced", "led-soccer-advanced"):
            for code in (SELECT, 3002, 3005):
                with self.subTest(folder, code=code):
                    player = play(folder)
                    game = player.app.now.game
                    player.press(SPACE)
                    self.assertEqual("live", game.state)
                    thrown = []
                    game.throw = lambda *a: thrown.append(a)
                    player.press(code)
                    self.assertEqual(1, len(thrown))

    def test_two_keys_at_once(self):
        """What a Speak sent for an arrow with another key."""
        Player("led-chess")
        from orbit import keys
        for held, code, other in (
                (3015, 3650, 3002), (3015, 3664, 3005), (3015, 3744, SELECT),
                (3014, 3714, 3002), (3014, 3728, 3005), (3014, 3808, SELECT),
                (3014, 3744, 3006), (3016, 3458, 3002), (3016, 3472, 3005),
                (3016, 3552, SELECT), (3017, 3426, 3002), (3017, 3440, 3005),
                (3017, 3520, SELECT), (3015, 3776, DOT8), (3015, 3840, SPACE),
                (SELECT, 3298, 3002)):
            self.assertEqual((held, other), keys.apart(code, held))
        self.assertEqual((3015, 3002), keys.apart(3650))
        for code in (3002, 3015, 3200 + 15, 3409, 3422, 3424, 3445, 3448):
            self.assertEqual((0, 0), keys.apart(code), code)

    def test_an_action_while_an_arrow_is_down(self):
        """In the order that a Speak sent the events."""
        for events in (
                ((RIGHT, 0), (RIGHT, 0), (3650, 3), (RIGHT, 1)),
                ((RIGHT, 0), (RIGHT, 0), (3650, 4), (RIGHT, 0), (3650, 2),
                 (RIGHT, 1)),
                ((RIGHT, 0), (3744, 0), (RIGHT, 0), (RIGHT, 1)),
                ((UP, 0), (UP, 0), (3472, 3), (UP, 1)),
                ((DOWN, 0), (DOWN, 0), (3440, 3), (DOWN, 1)),
                ((DOWN, 0), (3520, 0), (DOWN, 0), (DOWN, 1)),
                # The arrow goes up first, and the Speak does not tell it.
                ((RIGHT, 0), (3744, 0), (SELECT, 0), (SELECT, 1))):
            with self.subTest(events=events):
                player = play("led-basketball-advanced")
                game, thrown = player.app.now.game, []
                player.press(SPACE)
                game.throw = lambda *a: thrown.append(a)
                for code, action in events:
                    player.run.handle((code, action, 0))
                    player.wait(0.03)
                self.assertEqual(1, len(thrown))
                self.assertEqual(1, len(player.app.now.held))   # it runs on
                player.press(LEFT)           # and the arrows are not stuck
                self.assertEqual([(-1, 0)], list(player.app.now.held.values()))

    def test_select_stops_the_ball_in_pinball(self):
        player = play("led-pinball")
        player.wait(4)
        now = player.app.now
        player.press(SPACE)
        player.wait(0.5)
        player.press(SPACE)
        self.assertEqual("moving", now.game.state)
        player.press(SELECT)
        self.assertTrue(now.frozen)
        player.press(SELECT)
        self.assertFalse(now.frozen)

    def test_the_arrows_go_over_the_buttons_of_merlin(self):
        player = play("led-merlin", "Tic-Tac-Toe", "original")
        pressed = []
        player.app.now.game.press = pressed.append
        player.press(SPACE)
        for code in (LEFT, UP, UP, UP, DOWN, RIGHT, DOWN, DOWN, DOWN, DOWN):
            player.press(code)
            player.press(SPACE)
        self.assertEqual([5, 4, 1, 0, 0, 2, 3, 6, 9, 10, 10], pressed)

    def test_every_question_is_told(self):
        """F3 asks one thing, and F4 goes through the others."""
        from orbit import phrases
        for folder, where in (("led-hearts", "cards"), ("led-tennis", ""),
                              ("led-tank-battle", "Facing"),
                              ("led-golf", ""), ("led-poker", "You have")):
            with self.subTest(folder):
                player = play(folder)
                player.wait(1)
                answers = []
                for code in (F3, F4, F4, F4):
                    said = len(player.host.said)
                    player.press(code)
                    player.wait(1.5)     # Golf plays where the cup is first
                    self.assertGreater(len(player.host.said), said)
                    answers.append(player.host.said[-1])
                self.assertIn(where, answers[0])
                self.assertNotEqual(answers[0], answers[1])
                self.assertNotEqual(answers[2], answers[1])
        from orbit import keys
        self.assertEqual(
            set(keys.ASK) - {"led-baseball", "led-football"},
            set(phrases.ASKED))
        for folder in phrases.ASKED:
            pages = Player(folder).app.TEXTS
            self.assertIn("F4 tells", next(iter(pages.values()))[-1], folder)
            self.assertNotIn("F4 tells", " ".join(pages["About"]), folder)

    def test_help_tells_every_dot(self):
        """Each dot that is a key of a game is on its pages of help."""
        for folder in GAMES:
            player = Player(folder)
            from orbit import keys
            from orbit.phrases import NUMBERS
            main = player.run.main
            pages = getattr(player.app, "TEXTS", None) or getattr(
                main, "TEXTS", None) or {"": main.HELP}
            told = " ".join(
                " ".join(lines) for lines in pages.values())
            told = set("".join(re.findall(
                r"\b[Dd]ots? (\d(?:(?:, | and | or |, and |, or )\d)*)",
                told.replace(NUMBERS, ""))))
            maps = [every.get(folder, {}) for every in (
                keys.IN_PLAY, keys.IN_ORIGINAL, keys.KEYS_OF_TWO,
                keys.KEYS_OF_TWO_EXTENDED)] + [
                    here for when, here in keys.MOMENTS.items()
                    if when[0] == folder]
            used = {str(code - 3000) for here in maps
                    for code, (key, _) in here.items()
                    if code in DOTS and key}
            with self.subTest(folder):
                self.assertEqual(set(), used - told)

    def test_dot_7_repeats(self):
        for folder, start in (("led-baseball", "Classic PRO 1"),
                              ("led-football", "Play")):
            with self.subTest(folder):
                player = Player(folder)
                items = player.app.page_items()
                player.choose(next((i for i in items if i.startswith(start)),
                                   items[0]))
                self.assertEqual("game", player.app.page)
                player.wait(2)
                said = len(player.host.said)
                player.press(DOT7)
                self.assertGreater(len(player.host.said), said)

    def test_a_pc_keyboard_has_the_keys_of_the_pc(self):
        """Android's codes. What a dot does in a game changes none of them."""
        import pygame
        from orbit import keys
        wanted = {
            68: pygame.K_BACKQUOTE, 61: pygame.K_TAB, 112: pygame.K_DELETE,
            92: pygame.K_PAGEUP, 93: pygame.K_PAGEDOWN, 122: pygame.K_HOME,
            123: pygame.K_END, 69: pygame.K_MINUS, 70: pygame.K_EQUALS,
            55: pygame.K_COMMA, 56: pygame.K_PERIOD, 76: pygame.K_SLASH,
            66: pygame.K_RETURN, 62: pygame.K_SPACE, 67: pygame.K_BACKSPACE,
            48: pygame.K_t, 50: pygame.K_v, 51: pygame.K_w, 29: pygame.K_a,
            8: pygame.K_1, 133: pygame.K_F3, 145: pygame.K_KP1}
        for folder in GAMES:
            presses = keys.Presses(folder)
            for playing in (False, "original", "extended", "two",
                            "two extended"):
                for state in ("live", "ready", "theirs", "choose", "bid"):
                    presses.state = lambda state=state: state
                    for code, key in wanted.items():
                        self.assertEqual(
                            [(key, 0, True)],
                            list(presses.event(code, 0, playing)))
                        self.assertEqual(
                            [(key, 0, False)],
                            list(presses.event(code, 1, playing)))

    def test_a_pc_keyboard_holds_and_passes(self):
        player = play("led-basketball-advanced")
        now = player.app.now
        player.press(62)
        self.assertEqual("live", now.game.state)
        player.run.handle((22, 0, 0))    # Right Arrow goes down
        self.assertEqual(1, len(now.held))
        thrown = []
        now.game.throw = lambda *a: thrown.append(a)
        player.press(48)                 # T, while the arrow is down
        self.assertEqual(1, len(thrown))
        player.run.handle((22, 1, 0))
        self.assertEqual({}, now.held)

    def test_grave_says_the_last_message(self):
        for folder in ("led-hearts", "led-hockey", "led-chess"):
            player = play(folder)
            player.wait(1)
            said = len(player.host.said)
            player.press(68)
            self.assertGreater(len(player.host.said), said, folder)

    def test_control_crosses_the_board(self):
        player = play("led-chess")
        places = []
        for code in (122, 123):          # Control with Home, and with End
            player.run.handle((code, 0, 192))
            player.run.handle((code, 1, 192))
            places.append(player.host.said[-1])
        self.assertNotEqual(*places)

    def test_leaving_play(self):
        player = play("led-solitaire")
        player.press(LEAVE)
        self.assertEqual("Game menu", player.app.page)


if __name__ == "__main__":
    unittest.main()
