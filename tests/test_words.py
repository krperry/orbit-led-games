"""Nothing that is spoken may name a key or a thing that the Speak lacks."""
import ast
import re
import unittest

import helper  # noqa: F401
from games import GAMES, PYTHON

PC = re.compile(
    r"\b(Escape|Enter|Backspace|Shift|Ctrl|Control|Alt|Tab|Home and End|"
    r"Space bar|mouse|click|browser|web|Windows|NVDA|JAWS|F[23568]|"
    r"screen readers?|sighted|keyboard|window|picture)\b")


# Never spoken here: the help page always opens, and lines on a PC's window.
NOT_SPOKEN = re.compile(
    r"^NVDA library$|^Could not open the web|\S   \S|a click, then a low|"
    r"a click, and a low beat|A click tells|"
    r"^Full screen$")


class WordTest(unittest.TestCase):
    maxDiff = None

    def test_no_pc_words(self):
        from orbit.phrases import Phrases
        for folder, (_, files) in GAMES.items():
            say, bad = Phrases(folder), []
            for file in ("main.py", "shell.py", "bout.py", "handheld.py",
                         "gamemenu.py", "original.py"):
                if file not in files and file != "main.py":
                    continue
                tree = ast.parse((PYTHON / "games" / folder / file)
                                 .read_text("utf-8"))
                for text in spoken(tree):
                    if NOT_SPOKEN.search(text):
                        continue
                    said = say(text)
                    if folder == "led-wrestling":    # a move, not a key
                        said = said.replace("Control", "")
                    if PC.search(said):
                        bad.append(say(text))
            with self.subTest(folder):
                self.assertEqual([], bad)


def spoken(tree):
    docs = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr):
            docs.add(id(body[0].value))
        if isinstance(node, ast.JoinedStr):
            yield "".join(v.value if isinstance(v, ast.Constant) else "{}"
                          for v in node.values)
            docs.update(map(id, node.values))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                and " " in node.value and id(node) not in docs):
            yield node.value


if __name__ == "__main__":
    unittest.main()
