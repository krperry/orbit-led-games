"""The keys of the games that came with version 1.4."""
import unittest

import helper  # noqa: F401
from play import (DELETE, DOWN, END, HOME, LEAVE, LEFT, PAGE_DOWN, PAGE_UP,
                  RIGHT, SELECT, SPACE, TAB, UP, Player, cell)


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

    def test_leaving_play(self):
        player = play("led-solitaire")
        player.press(LEAVE)
        self.assertEqual("Game menu", player.app.page)


if __name__ == "__main__":
    unittest.main()
