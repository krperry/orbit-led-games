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


def play(folder, name="", kind="extended", **more):
    player = Player(folder, **more)
    player.start(name, kind)
    return player


def practise(folder, line):
    player = Player(folder)
    player.pick()
    player.choose("Options", "Practice", line)
    return player


def has_ball(game):
    """You can shoot now."""
    return game.state == "live" and not (
        getattr(game, "computer_has_puck", False)
        or getattr(game, "computer_has_ball", False))


def kinds(folder):
    """The types of game that it has."""
    return tuple(getattr(sys.modules["main"].App, "GAMES", ("",))
                 if Player(folder) else ())


class EveryGameTest(unittest.TestCase):
    def test_the_menu_has_every_game(self):
        menu = (ROOT / "app/src/main/java/com/orbitresearch/ledgames"
                / "MenuActivity.kt").read_text("utf-8")
        self.assertEqual(list(GAMES), re.findall(r'to "(led-[a-z-]+)"', menu))
        self.assertEqual(48, len(GAMES))

    # One test for each seed, which can run at the same time (see the README).
    def test_playing_at_random_10(self): self.play_at_random(10)
    def test_playing_at_random_11(self): self.play_at_random(11)
    def test_playing_at_random_12(self): self.play_at_random(12)
    def test_playing_at_random_13(self): self.play_at_random(13)

    def play_at_random(self, seed):
        for folder in GAMES:
            with self.subTest(folder, seed=seed):
                player = Player(folder, bool(seed % 2), seed)
                if hasattr(player.app, "GAMES"):
                    player.pick(kind=list(player.app.GAMES)[
                        seed // 2 % len(player.app.GAMES)])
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
        for folder, stereo, kind in [
                (folder, stereo, kind) for folder in GAMES
                for stereo in (False, True) for kind in kinds(folder)]:
            with self.subTest(folder, stereo=stereo, kind=kind):
                player = Player(folder, stereo)
                if kind:
                    player.pick(kind=kind)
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

    def test_football_tells_the_settings_that_it_has(self):
        app = Player("led-football").app
        app.open_page("Settings")
        self.assertEqual(3, len(app.page_items()))
        text = " ".join(sys.modules["main"].HELP)
        self.assertIn("has three choices", text)
        self.assertIn("touchdown tune. They can be off.", text)
        self.assertNotIn("blind", text)

    def test_leaving_the_main_menu_ends_the_game(self):
        for folder in GAMES:
            with self.subTest(folder):
                player = Player(folder)
                player.press(LEAVE)
                self.assertFalse(player.app.running)

    def test_second_help_opens_how_to_play(self):
        for folder in GAMES:
            for kind in kinds(folder):
                with self.subTest(folder, kind=kind):
                    player = Player(folder)
                    if kind:
                        player.pick(kind=kind)
                    player.press(3411)
                    player.wait(0.5)
                    player.press(3411)
                    if hasattr(player.app, "PLAYS"):
                        line = player.app.GAMES[kind][0]
                        topic = player.app.PLAYS[line][0].TOPIC
                        self.assertIn(topic, player.app.TEXTS)
                        self.assertEqual(topic, player.app.page)
                        continue
                    self.assertIn("ow to ", player.host.said[-1])
                    if len(kinds(folder)) > 1:
                        self.assertEqual(kind == "extended",
                                         "extended" in player.app.page)

    def test_announcement_is_played_only_when_wanted(self):
        from orbit import runner
        for folder in GAMES:
            with self.subTest(folder):
                quiet = Player(folder)
                self.assertNotIn("welcome", quiet.host.played)
                quiet.run = runner.start(quiet.host, folder, str(PYTHON),
                                         quiet.data, True)
                quiet.wait(2)
                self.assertIn("welcome", quiet.host.played)

    def test_any_key_skips_the_announcement(self):
        from orbit import runner
        for folder in GAMES:
            for wait in (0.8, 3):
                for code in (SELECT, SPACE, DOWN, LEAVE, 3411):
                    with self.subTest(folder, wait=wait, code=code):
                        player = Player(folder)
                        player.run = runner.start(
                            player.host, folder, str(PYTHON), player.data,
                            True)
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
            [(1001, 0, True), (1001, 0, False)],
            self.events("led-golf", (UP, 0), (UP, 2), (UP, 0), (UP, 1)))

    def test_chord_with_a_release_is_one_press(self):
        code = cell("s")
        got = self.events("led-golf", (code, 3), (code, 1))
        self.assertEqual([(ord("s"), 0, True)], got)

    def test_only_a_release_is_one_press(self):
        code = cell("s")
        self.assertEqual([(ord("s"), 0, True)],
                         self.events("led-golf", (code, 1)))

    def test_a_held_key_is_on_and_then_off(self):
        """However the device tells it, with a long press or a short one."""
        for first in (1, 3, 4):
            for second in (1, 3, 4):
                if 3 in (first, second) and first != second:
                    continue             # no key tells it both ways
                with self.subTest(first=first, second=second):
                    self.assertEqual(
                        [(32, 0, True), (32, 0, False)],
                        self.events("led-golf", (SPACE, first), (SPACE, 2),
                                    (SPACE, 2), (SPACE, second)))

    def test_a_pc_keyboard_still_holds(self):
        self.assertEqual(
            [(32, 0, True), (32, 0, False)],
            self.events("led-golf", (62, 0), (62, 2), (62, 1)))

    def test_faster_ends_slower(self):
        self.assertEqual(
            [(1001, 0, True), (1001, 0, False), (1002, 0, True),
             (1002, 0, False)],
            self.events("led-auto-race", (UP, 0), (UP, 1), (DOWN, 0),
                        (DOWN, 1), (DOWN, 0), (DOWN, 1)))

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
        self.assertIn("Play", player.host.said[-1])


class PlayTest(unittest.TestCase):
    def test_two_presses_make_a_golf_swing(self):
        player = play("led-golf", "Nine holes")
        player.wait(2)
        for state in ("charge", "flight"):
            player.run.handle((SPACE, 1, 0))
            self.assertEqual(state, player.app.game.state)
            player.wait(1.5 if state == "charge" else 0)

    def test_two_presses_make_a_shot(self):
        for folder in ("led-basketball", "led-hockey", "led-soccer"):
            with self.subTest(folder):
                player = play(folder, "Play the computer")
                for _ in range(400):         # until you have the ball
                    if has_ball(player.app.game):
                        break
                    player.run.handle((SPACE, 1, 0))
                    player.wait(0.5)
                player.run.handle((SPACE, 1, 0))
                self.assertEqual("meter", player.app.game.state)
                player.wait(0.3)
                self.assertEqual("meter", player.app.game.state)
                player.run.handle((SPACE, 1, 0))
                self.assertNotEqual("meter", player.app.game.state)

    def test_dot_2_pushes(self):
        for folder in ("led-hockey", "led-soccer"):
            with self.subTest(folder):
                player = play(folder, "Play the computer")
                for _ in range(400):
                    if has_ball(player.app.game):
                        break
                    player.run.handle((SPACE, 1, 0))
                    player.wait(0.5)
                player.run.handle((3002, 1, 0))
                player.wait(0.1)
                self.assertEqual("loose", player.app.game.state)

    def test_two_presses_make_the_power_of_a_bowl(self):
        player = play("led-bowling", "Simple game")
        for _ in range(9):
            if player.app.game.state == "power":
                break
            player.run.handle((SPACE, 1, 0))
            player.wait(0.5)
        self.assertEqual("power", player.app.game.state)
        player.run.handle((SPACE, 1, 0))
        self.assertNotEqual("power", player.app.game.state)

    def test_up_arrow_stays_on(self):
        for folder in ("led-auto-race", "led-ski-slalom"):
            with self.subTest(folder):
                player = play(folder, list(sys.modules["main"].App.GAMES[
                    "extended"])[0] if Player(folder) else "")
                player.run.handle((SPACE, 1, 0))
                player.press(UP)
                player.wait(0.5)
                import pygame
                self.assertIn(pygame.K_UP, player.app.held)
                player.press(UP)
                self.assertNotIn(pygame.K_UP, player.app.held)

    def test_a_guard_before_the_windup_is_early_and_no_error(self):
        for folder in ("led-boxing", "led-fencing", "led-karate"):
            with self.subTest(folder):
                player = practise(folder, "Reading one windup")
                player.press(SPACE)
                me = player.app.game.fighters[0]
                for _ in range(3000):        # up again whenever it can be
                    if me.phase == "idle" and me.guard_wait <= 0 \
                            and player.app.game.state == "live":
                        player.run.handle((3006, 1, 0))
                    player.wait(0.02)
                said = " ".join(player.host.said)
                self.assertRegex(said, "Blocked|Too early")
                self.assertNotIn("You did not guard", said)

    def test_a_guard_that_ended_goes_up_with_one_press(self):
        for folder in ("led-boxing", "led-fencing", "led-karate"):
            with self.subTest(folder):
                player = practise(folder, "Reading one windup")
                player.press(SPACE)
                while player.app.game.state != "live":
                    player.wait(0.05)
                me = player.app.game.fighters[0]
                player.run.handle((3006, 1, 0))
                self.assertEqual("guard", me.phase)
                for _ in range(500):
                    player.wait(0.02)
                    if me.phase == "idle" and me.guard_wait <= 0:
                        break
                self.assertEqual({}, player.run.presses.on)
                player.run.handle((3006, 1, 0))
                self.assertEqual("guard", me.phase)

    def test_dot_6_guards_in_boxing(self):
        player = practise("led-boxing", "Reading one windup")
        player.press(SPACE)
        player.wait(1.2)
        player.run.handle((3006, 0, 0))
        self.assertEqual("guard", player.app.game.fighters[0].phase)
        self.assertIn("dot 6", " ".join(player.host.said))

    def test_a_face_off_works_without_releases(self):
        player = practise("led-hockey", "Face-offs")
        player.run.handle((SPACE, 3, 0))
        player.wait(0.2)
        self.assertEqual("face", player.app.game.state)
        self.assertEqual({}, player.run.presses.on)
        while "drop" not in str(player.app.message).lower() \
                and player.app.message != "Now!":
            player.wait(0.01)
        player.run.handle((SPACE, 3, 0))
        self.assertEqual([1, 0], [
            tally.draws for tally in player.app.game.tally])

    def test_a_word_can_be_typed(self):
        player = play("led-word-arcade", "Letter ladder")
        player.wait(1)
        player.press(SELECT)
        player.wait(1)
        for letter in "cat":
            player.press(cell(letter))
        player.press(DOT7)
        self.assertEqual("ca", player.app.game.typed)

    def test_numbers_can_be_typed(self):
        player = play("led-codebreaker", "Beginner code")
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
        player = play("led-golf", "Nine holes")
        player.wait(2)
        result = "A long result that a key cuts off in the middle."
        player.app.say(result)
        player.press(cell("q"))              # says nothing in golf
        player.run.again = 1e-9              # the wait is over
        player.wait(0.02)
        self.assertEqual([result, result], player.host.said[-2:])


class OriginalTest(unittest.TestCase):
    """The handhelds of the past, with the Speak's keys."""

    def test_each_original_starts_with_play(self):
        for folder in GAMES:
            if "original" not in kinds(folder):
                continue
            for name in sys.modules["main"].App.GAMES["original"]:
                with self.subTest(folder, name=name):
                    player = play(folder, name, "original")
                    self.assertEqual("game", player.app.page)
                    self.assertTrue(player.app.original)

    def test_a_gear_is_not_a_held_key(self):
        """Without releases, each press must still count."""
        player = play("led-auto-race", kind="original")
        player.run.handle((SPACE, 3, 0))
        for _ in range(2):
            player.run.handle((UP, 3, 0))
        self.assertEqual(3, player.app.game.gear)

    def test_golf_without_releases(self):
        player = play("led-golf", kind="original")
        player.run.handle((SPACE, 3, 0))
        player.wait(0.9)
        self.assertEqual("power", player.app.game.state)
        player.run.handle((SPACE, 3, 0))
        self.assertEqual("moves", player.app.game.state)
        self.assertEqual({}, player.run.presses.on)

    def test_dots_3_and_6_tilt_in_bowling(self):
        for code, way in ((3003, -1), (3006, 1)):
            player = play("led-bowling", kind="original")
            player.press(SPACE)
            player.run.handle((code, 1, 0))
            self.assertEqual(way, player.app.game.tilt)
            player.wait(0.1)                 # one press is one column
            self.assertEqual(0, player.app.game.tilt)

    def test_dot_6_blocks_in_boxing(self):
        player = play("led-boxing", kind="original")
        player.press(SPACE)
        while player.app.game.state != "live":
            player.wait(0.05)
        for up in (True, False):
            player.run.handle((3006, 1, 0))
            player.wait(0.5)
            self.assertEqual(up, player.app.game.boxers[0].wants_block)

    def test_two_boxers_have_their_own_keys(self):
        player = Player("led-boxing")
        player.pick(kind="original")
        player.app.set_option("Boxers", "2")
        player.choose("Play")
        player.press(SELECT)
        while player.app.game.state != "live":
            player.wait(0.05)
        one, two = player.app.game.boxers
        rows = one.row, two.row
        player.run.handle((UP, 3, 0))
        player.run.handle((3001, 3, 0))
        self.assertNotEqual(rows[0], one.row)
        self.assertNotEqual(rows[1], two.row)
        player.run.handle((3005, 3, 0))      # the guard of player 2 ...
        self.assertTrue(two.wants_block)
        player.run.handle((DOWN, 3, 0))      # ... is not ended by player 1
        self.assertTrue(two.wants_block)
        said = len(player.host.said)
        player.press(cell("s"))
        self.assertGreater(len(player.host.said), said)

    def test_one_dot_fires_the_original_tank(self):
        for code, way in ((3001, "UP"), (3004, "DOWN"), (3003, "LEFT"),
                          (3006, "RIGHT")):
            player = play("led-tank-battle", kind="original")
            fired = []
            player.app.game.fire = fired.append
            player.press(code)               # the clock has not started
            self.assertEqual([], fired)
            player.press(SPACE)
            player.press(code)
            self.assertEqual(
                [getattr(sys.modules["handheld"], way)], fired)
            self.assertFalse(player.app.original.trigger)

    def test_c_clears_a_code(self):
        player = play("led-codebreaker", kind="original")
        player.press(cell("1"))
        self.assertEqual("1", player.app.game.typed)
        player.press(cell("c"))
        self.assertEqual("", player.app.game.typed)

    def test_words_of_the_original(self):
        said = {}
        for folder in ("led-boxing", "led-bowling", "led-codebreaker",
                       "led-tank-battle", "led-word-arcade"):
            player = Player(folder)
            said[folder] = " ".join(player.app.TEXTS[
                player.run.manual_page()])
            self.assertNotIn("Sounds for blind", said[folder])
        for folder, words in (
                ("led-boxing", "press dot 6 before"),
                ("led-boxing", "Select to punch and dot 8 to block"),
                ("led-bowling", "Press dot 3 to tilt"),
                ("led-codebreaker", "dot 6 takes back all"),
                ("led-tank-battle", "press dot 1 for up"),
                ("led-word-arcade", "Space with N is a new scramble")):
            self.assertIn(words, said[folder])
        player = play("led-tank-battle", kind="original")
        player.press(SPACE)
        player.press(3411)
        self.assertIn("press dot 1, 4, 3 or 6 to fire", player.host.said[-1])


if __name__ == "__main__":
    unittest.main()
