"""The sounds are made on a PC, so the device never needs the real numpy."""
ndarray = float


def __getattr__(name):
    if name.startswith("__"):
        raise AttributeError(name)
    return None
