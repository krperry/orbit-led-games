"""LED Card Table: twelve card games at one table. Run: uv run main.py

The same program is also every game. The table starts itself again with
--card FOLDER, so each game runs in a process of its own. seat.py is in
charge there, and nothing else of the table is loaded.
"""
import sys

if __name__ == "__main__" and sys.argv[1:2] == ["--card"]:
    import seat
    sys.exit(seat.play(sys.argv[2], sys.argv[3:]))

import shell                                                   # noqa: E402
from table import App, test_games                              # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        failed = shell.self_test(App, sys.argv[2])
        sys.exit(test_games(sys.argv[2]) or failed)
    shell.main(App)
