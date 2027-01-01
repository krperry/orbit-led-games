"""Stands in for speech.py. orbit/runner.py gives each game its speech."""


def make_speaker():
    return (lambda text, interrupt=True: None), lambda: True, lambda: None
