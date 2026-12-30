"""Stands in for every game's panel.py. Nothing is drawn."""
from pygame import Nothing

WIDTH = HEIGHT = 100
KEYS: dict = {}
Panel = Nothing


def __getattr__(name):
    if name.startswith("__"):
        raise AttributeError(name)
    return Nothing
