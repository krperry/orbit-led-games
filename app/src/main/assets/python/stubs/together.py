"""Stands in for together.py: updates, reports and the settings of the pack.

Android has its own way for all of these, so no game gets a line for them, and
each game keeps its own settings.
"""
import json
import os
import webbrowser

LOOK = "Look for updates at the start"
CHECK, REPORT, FOLDER = ("Check for updates", "Send a problem report",
                         "Open the log folder")
NO_SOUND = ""


def alone():
    return False


def plain_values():
    return {"Sounds for blind players": "on", "Opening announcement": "on",
            "Game controllers": "off", "Controller vibration": "off"}


start_values = plain_values


def reset_number(saved=None):
    return 0


def open_choices(saved):
    """What is saved, and the lines that do not follow the pack."""
    plain = plain_values()
    return {name: saved[name] if saved.get(name) in ("on", "off") else value
            for name, value in plain.items()}, set()


def to_save(chosen, own, saved=None):
    return dict(chosen)


def options():
    return {}


look_option = options


def screen_size():
    return 100, 100


def open_sound(*args):
    return True


def open_page(address):
    return bool(webbrowser.open(address))


def save_file(path, data):
    """Write a new file, then swap it in, so a crash cannot damage it."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        new = path.with_suffix(".new")
        new.write_text(json.dumps(data, indent=1), encoding="utf-8")
        os.replace(new, path)
    except OSError:
        pass                             # it still works for this session


class Lookout:
    """Sees whether another program still answers. Here is only one."""

    def step(self, *args):
        pass
