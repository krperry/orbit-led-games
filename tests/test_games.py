"""Plays every game on a PC with the Speak's keys."""
import json
import re
import sys
import unittest
import zlib

import helper  # noqa: F401
from games import GAMES, PYTHON, ROOT
from play import DOWN, DOT7, LEAVE, LEFT, RIGHT, SELECT, SPACE, UP, Player
from play import cell

APPROXIMATE = {"led-golf": {"cup", "ground", "fly", "roll"},
               "led-bowling": {"roll"}, "led-gravity": {"lane", "rise"}}


def start(folder, *lines, **more):
    player = Player(folder, **more)
    player.choose(*lines)
    return player


class EveryGameTest(unittest.TestCase):
    def test_the_menu_has_every_game(self):
        menu = (ROOT / "app/src/main/java/com/orbitresearch/ledgames"
                / "MenuActivity.kt").read_text("utf-8")
        self.assertEqual(list(GAMES), re.findall(r'to "(led-[a-z-]+)"', menu))
        self.assertEqual(20, len(GAMES))

    def test_playing_at_random(self):
        for folder in GAMES:
            for seed in range(10, 14):
                with self.subTest(folder, seed=seed):
                    player = Player(folder, bool(seed % 2), seed)
                    waves = sys.modules["waves"]
                    guessed, nearest = set(), waves.nearest

                    def look(name, details):
                        if (details not in waves.made[name]
                                and name not in APPROXIMATE.get(folder, ())):
                            guessed.add((name, details))
                        return nearest(name, details)
                    waves.nearest = look
                    player.wander(700)
                    self.assertEqual(set(), guessed)
                    self.assertGreater(len(player.host.said), 30)
                    self.assertGreater(len(player.host.played), 30)

    def test_every_sound_in_the_list_is_made(self):
        for folder in GAMES:
            for stereo in (False, True):
                with self.subTest(folder, stereo=stereo):
                    player = Player(folder, stereo)
                    for item in player.app.learn_items():
                        if folder == "led-football":
                            self.assertTrue(item[1].pieces)
                            continue
                        before = len(player.host.played)
                        player.app.play_item(item)
                        player.wait(0.01)
                        self.assertGreater(len(player.host.played), before)

    def test_sound_places_are_inside_the_samples(self):
        for folder in GAMES:
            with self.subTest(folder):
                size = len(zlib.decompress((
                    ROOT / f"app/src/main/assets/sounds/{folder}.bin")
                    .read_bytes())) // 2
                for _, _, at, length, channels in json.loads((
                        PYTHON / "games" / folder / "sounds.json")
                        .read_text("utf-8")):
                    self.assertGreater(length, 0)
                    self.assertLessEqual(at + length, size)
                    self.assertEqual(0, length % channels)

    def test_no_line_about_a_picture(self):
        for folder in GAMES:
            app = Player(folder).app
            app.open_page("Settings")
            for line in app.page_items():
                self.assertNotRegex(
                    line, "blind|Display|Full screen|Speakers|"
                          "^Opening announcement|web|page")

    def test_leaving_the_main_menu_ends_the_game(self):
        for folder in GAMES:
            with self.subTest(folder):
                player = Player(folder)
                player.press(LEAVE)
                self.assertFalse(player.app.running)

    def test_second_help_opens_how_to_play(self):
        for folder in GAMES:
            with self.subTest(folder):
                player = Player(folder)
                player.press(3010)
                player.wait(0.5)
                player.press(3010)
                self.assertIn("How to play", player.host.said[-1])

    def test_announcement_is_played_only_when_wanted(self):
        from orbit import runner
        for folder in GAMES:
            with self.subTest(folder):
                quiet = Player(folder)
                self.assertNotIn("welcome", quiet.host.played)
                quiet.run = runner.start(quiet.host, folder, str(PYTHON),
                                         quiet.data, True)
                quiet.app = quiet.run.app
                quiet.wait(2)
                self.assertIn("welcome", quiet.host.played)

    def test_any_key_skips_the_announcement(self):
        from orbit import runner
        for folder in GAMES:
            for wait in (0.8, 3):
                for code in (SELECT, SPACE, DOWN, LEAVE, 3010):
                    with self.subTest(folder, wait=wait, code=code):
                        player = Player(folder)
                        player.run = runner.start(
                            player.host, folder, str(PYTHON), player.data,
                            True)
                        player.app = player.run.app
                        player.host.busy = lambda number: True
                        player.wait(wait)
                        player.host.said.clear()
                        player.press(code)
                        player.wait(1)
                        self.assertFalse(player.app.welcoming)
                        self.assertTrue(player.host.said
                                        or not player.app.running)

    def test_going_away_and_coming_back(self):
        for folder in GAMES:
            with self.subTest(folder):
                player = Player(folder)
                player.press(SELECT)
                player.wait(1)
                said = len(player.host.said)
                player.run.handle("pause")
                self.assertFalse(player.run.active)
                player.run.handle("resume")
                self.assertTrue(player.run.active)
                self.assertGreater(len(player.host.said), said)


class KeyTest(unittest.TestCase):
    def events(self, folder, *steps, playing=True):
        Player(folder)                       # makes orbit.keys this game's
        from orbit import keys
        presses = keys.Presses(folder)
        return [got for code, action in steps
                for got in presses.event(code, action, playing)]

    def test_down_and_up(self):
        self.assertEqual(
            [(32, 0, True), (32, 0, False)],
            self.events("led-golf", (SPACE, 0), (SPACE, 2), (SPACE, 0),
                        (SPACE, 1)))

    def test_chord_with_a_release_is_one_press(self):
        code = cell("s")
        got = self.events("led-golf", (code, 3), (code, 1))
        self.assertEqual([(ord("s"), 0, True)], got)

    def test_only_a_release_is_one_press(self):
        code = cell("s")
        self.assertEqual([(ord("s"), 0, True)],
                         self.events("led-golf", (code, 1)))

    def test_a_held_key_without_releases_is_let_go_by_the_next_press(self):
        self.assertEqual(
            [(32, 0, True), (32, 0, False)],
            self.events("led-golf", (SPACE, 3), (SPACE, 3)))

    def test_a_guard_without_a_release_stays_up(self):
        Player("led-boxing")
        from orbit import keys
        presses, guard = keys.Presses("led-boxing"), ord("x")
        self.assertEqual([(guard, 0, True)],
                         list(presses.event(3006, 3, True)))
        self.assertEqual([], list(presses.update(0.8)))
        self.assertEqual(
            [(guard, 0, False), (guard, 0, True)],
            list(presses.event(3006, 3, True)))
        self.assertEqual([(guard, 0, False)], list(presses.update(1.4)))

    def test_dots_are_the_actions_of_a_duel(self):
        for folder, code, letter in (
                ("led-boxing", 3003, "z"), ("led-boxing", 3001, "v"),
                ("led-fencing", 3005, "w"), ("led-karate", 3005, "e"),
                ("led-hockey", 3006, "p"), ("led-soccer", 3003, "x"),
                ("led-street-fighting", 3004, "c"),
                ("led-wrestling", 3006, "x")):
            with self.subTest(folder, code=code):
                Player(folder)
                from orbit import keys
                self.assertEqual((ord(letter), 0),
                                 keys.translate(code, folder, True))

    def test_own_keys(self):
        from play import cell
        for folder, code, key, shift in (
                ("led-football", 3001, UP, 3), ("led-football", 3006, RIGHT, 3),
                ("led-golf", 3003, LEFT, 3), ("led-gravity", 3002, cell("a"), 0),
                ("led-word-arcade", 3392 + 11, None, 0)):
            with self.subTest(folder, code=code):
                Player(folder)
                from orbit import keys
                import pygame
                expected = (pygame.K_F3 if key is None else keys.translate(
                    key, "", True)[0])
                self.assertEqual((expected, shift),
                                 keys.translate(code, folder, True))

    def test_braille_letters_are_letters_in_a_menu(self):
        player = Player("led-golf")
        player.press(cell("p"))
        self.assertEqual("Practice", player.host.said[-1])


class PlayTest(unittest.TestCase):
    def test_holding_makes_a_golf_swing(self):
        player = start("led-golf", "Nine holes")
        player.wait(2)
        player.press(SPACE, hold=1.5)
        player.wait(0.2)
        self.assertTrue(any("light" in text for text in player.host.said)
                        or player.app.game.state in ("flight", "roll"))

    def test_dot_6_guards_in_boxing(self):
        player = start("led-boxing", "Practice", "Reading one windup")
        player.press(SPACE)
        player.wait(1.2)
        player.run.handle((3006, 0, 0))
        self.assertEqual("guard", player.app.game.fighters[0].phase)
        self.assertIn("dot 6", " ".join(player.host.said))

    def test_a_face_off_works_without_releases(self):
        player = start("led-hockey", "Practice", "Face-offs")
        player.run.handle((SPACE, 3, 0))
        player.wait(0.2)
        self.assertEqual("face", player.app.game.state)
        self.assertIsNone(player.run.presses.latched)
        while "drop" not in str(player.app.message).lower() \
                and player.app.message != "Now!":
            player.wait(0.01)
        player.run.handle((SPACE, 3, 0))
        self.assertEqual([1, 0], [
            tally.draws for tally in player.app.game.tally])

    def test_a_word_can_be_typed(self):
        player = start("led-word-arcade", "Letter ladder")
        player.wait(1)
        player.press(SELECT)
        player.wait(1)
        for letter in "cat":
            player.press(cell(letter))
        player.press(DOT7)
        self.assertEqual("ca", player.app.game.typed)

    def test_numbers_can_be_typed(self):
        player = start("led-codebreaker", "Beginner code")
        player.wait(1)
        player.press(SELECT)
        player.wait(1)
        player.press(cell("1"))
        player.press(cell("0"))
        self.assertEqual("10", "".join(map(str, player.app.game.typed)))

    def test_ticks_tell_the_side_without_headphones(self):
        for stereo in (False, True):
            player = Player("led-tank-battle", stereo)
            left = player.app.sound("wall_hit", side=-3, reach=3).pieces
            self.assertEqual(1 if stereo else 4, left.count(",") + 1)

    def test_a_punt_is_a_kick_and_then_whistles(self):
        player = start("led-football", "Play")
        app = player.app
        app.effects.play(app.sounds["kick"])
        app.effects.queue(app.sounds["double_whistle"])
        player.wait(0.01)
        self.assertEqual(",".join(app.sounds[name].pieces for name in (
            "kick", "double_whistle")), player.host.played[-1])

    def test_records_and_settings_are_kept(self):
        player = start("led-golf", "Settings", "Announcements")
        player.press(DOWN)
        player.press(SELECT)
        chosen = player.app.chosen["Announcements"]
        again = Player("led-golf", data=player.data)
        self.assertEqual(chosen, again.app.chosen["Announcements"])
        self.assertNotEqual("full", chosen)

    def test_cut_off_words_are_said_again(self):
        player = start("led-golf", "Nine holes")
        player.wait(2)
        result = "A long result that a key cuts off in the middle."
        player.app.say(result)
        player.press(cell("q"))              # says nothing in golf
        player.run.again = 1e-9              # the wait is over
        player.wait(0.02)
        self.assertEqual([result, result], player.host.said[-2:])


if __name__ == "__main__":
    unittest.main()
