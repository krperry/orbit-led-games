"""Stands in for the host.py of Card Table.

On a PC each game of the table runs in a process of its own. Android has none
to give, so orbit/runner.py runs the game beside the table. This is what the
table sees of it.
"""


def command(folder):
    return []


class Seat:
    """A game that runs, or that is set aside."""

    def __init__(self, folder, wishes):
        self.folder, self.wishes = folder, wishes
        self.words = []                  # what the game tells the table
        self.runner = None               # orbit.runner makes it
        self.settings = None             # of the table, to go on with
        self.result = None               # 0 after a good end

    def tell(self, word):
        if word[0] != "here":
            self.words.append(word)

    def take_words(self):
        found, self.words = self.words, []
        return found

    def poll(self):
        return self.result

    def go_on(self, settings):
        self.settings = settings

    def close(self):
        self.runner, self.result = None, 0
