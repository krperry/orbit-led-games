"""Puts a game at the Card Table, inside the same process as the table.

The table has seat.py for this. It is used as it is, but for one thing: a game
that is put aside there hides its window and waits. Here it just gets no time.
"""


class Line:
    """What the game tells goes right to the table's end."""

    def __init__(self, seat):
        self.seat = seat

    def send(self, word) -> None:
        self.seat.tell(word)


def seated(seat_module, app_class, seat):
    """The game's App, as it plays at the table."""
    base = seat_module.seated(app_class, Line(seat), seat.wishes)

    class Seated(base):
        aside = False                    # does it wait?

        def put_aside(self) -> None:
            self.stop_sounds()
            self.pending.clear()
            self.hush()
            self.tell("aside")
            self.aside = True

        def come_back(self, settings: dict) -> None:
            """Go on after the wait, as put_aside() of seat.py does."""
            self.answer_of_table = "go on", settings
            super().put_aside()          # aside is still on: see tell()
            self.aside = False

        def tell(self, *word) -> None:
            if not self.aside:
                super().tell(*word)

        def wait_for_word(self) -> tuple:
            return self.answer_of_table
    return Seated
