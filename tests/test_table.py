"""Card Table, whose games run beside it in one process."""
import sys
import unittest

import helper  # noqa: F401
from games import CARDS, PYTHON
from play import DOWN, LEAVE, RIGHT, SELECT, Player

TABLE = "led-card-table"


def sit(extended=False):
    player = Player(TABLE)
    if extended:
        player.run.app.set_option("Table", "extended")
        player.run.app.open_page("Main menu")
    return player


def open_game(player, title="War"):
    app = player.run.app
    if app.page != "Main menu":
        app.open_page("Main menu")
    app.choice = next(n for n, line in enumerate(app.page_items())
                      if line.startswith(title))
    player.press(SELECT)
    player.wait(2)
    return player.run.guest


def game_menu(player, line):
    if player.app.page == "game":
        player.press(LEAVE)
    player.choose(line)
    player.wait(1)


class TableTest(unittest.TestCase):
    def test_every_game_is_there(self):
        self.assertEqual([], sit().app.missing)
        for folder in CARDS:
            self.assertTrue((PYTHON / "games" / folder / "table.json")
                            .is_file())

    def test_every_game_opens_and_comes_back(self):
        player = sit()
        for game in list(player.app.games):
            with self.subTest(game.title):
                guest = open_game(player, game.title)
                self.assertEqual(game.folder, guest.folder)
                self.assertEqual(game.folder, player.host.folder)
                player.choose("Play")
                player.wait(2)
                self.assertEqual("game", player.app.page)
                game_menu(player, "Leave the game")
                self.assertIs(guest, player.run.guest)
                player.press(LEAVE)
                player.wait(2)
                self.assertIsNone(player.run.guest)
                self.assertIsNone(player.run.app.playing)
                self.assertEqual(TABLE, player.host.folder)
                self.assertTrue(player.run.app.running)
                self.assertIn(game.title, player.host.said[-1])

    def test_a_game_is_set_aside(self):
        player = sit(True)
        war = open_game(player)
        player.choose("Play")
        player.wait(3)
        cards = war.app.now
        game_menu(player, "Put the game aside")
        self.assertIsNone(player.run.guest)
        self.assertIn("War is set aside", player.host.said[-1])
        go_fish = open_game(player, "Go Fish")     # another one meanwhile
        self.assertEqual("led-go-fish", go_fish.folder)
        self.assertIsNot(war.pg, go_fish.pg)
        player.press(LEAVE)
        player.wait(2)
        self.assertIs(war, open_game(player))
        self.assertIn("The game is stopped", player.host.said[-1])
        self.assertIs(cards, war.app.now)
        self.assertIs(war.pg, sys.modules["pygame"])
        game_menu(player, "Go on with the game")
        self.assertEqual("game", war.app.page)
        player.wait(1)
        game_menu(player, "Put the game aside")        # and once more
        self.assertIsNone(player.run.guest)
        self.assertEqual(1, len(player.run.app.waiting))

    def test_one_type_starts_at_once(self):
        player = sit(True)
        player.run.app.start(player.run.app.titles["Hearts"],
                             line=player.run.app.titles["Hearts"].types[
                                 "extended"][0], kind="extended")
        player.wait(4)
        self.assertEqual("game", player.app.page)

    def test_a_setting_is_shared(self):
        player = sit()
        guest = open_game(player)
        name = "Announcements"
        value = next(v for v in guest.app.options[name][0]
                     if v != guest.app.chosen[name])
        guest.app.set_option(name, value)
        player.wait(0.1)
        self.assertEqual(value, player.run.app.chosen[name])

    def test_the_table_goes_on_when_a_game_fails(self):
        player = sit()
        guest = open_game(player)

        def fail(seconds):
            raise ValueError("a test")
        guest.app.update = fail
        said = sys.stderr
        try:
            sys.stderr = open("nul" if sys.platform == "win32"
                              else "/dev/null", "w")
            player.wait(2)
        finally:
            sys.stderr.close()
            sys.stderr = said
        self.assertIsNone(player.run.guest)
        self.assertIn("because of a problem", " ".join(player.host.said))
        self.assertEqual(TABLE, player.host.folder)
        self.assertEqual("led-war", open_game(player).folder)

    def test_going_away_stops_the_game_at_the_table(self):
        player = sit()
        open_game(player, "Memory Match")
        player.choose("Play")
        player.wait(1)
        player.run.handle("pause")
        player.run.handle("resume")
        player.wait(0.5)
        self.assertEqual("Game menu", player.app.page)

    def test_help_for_the_table(self):
        player = sit()
        player.run.show_manual()
        self.assertEqual("How to use the table", player.app.page)

    def test_the_page_of_a_game(self):
        player = sit(True)
        player.press(RIGHT)
        self.assertNotEqual("Main menu", player.app.page)
        player.press(DOWN)
        player.press(LEAVE)
        self.assertEqual("Main menu", player.app.page)

    def test_scores_are_those_of_the_game_alone(self):
        player = sit()
        guest = open_game(player)
        at_table = guest.app.folder
        self.assertEqual(at_table.name, "LED War")
        self.assertTrue(str(at_table).startswith(player.run.data))


if __name__ == "__main__":
    unittest.main()
