"""Press keys on the console's machine, one at a time.

    tools/beebium.sh python tools/press.py ACTION...

It presses them on the console's machine, or on the one at BEEBIUM_TARGET (host:port).

Each ACTION is one of:
    text:STRING   type the string, paced by the server ("\\r" is RETURN)
    key:NAME      press and release a key that types no character: up, down,
                  left, right, copy, escape, delete, f0 to f9
    sleep:SECONDS wait, in real seconds
"""
import json, os, pathlib, sys, time
from beebium.client import Beebium

# Keyboard matrix positions (row, column), from beebium.client.keyboard_map
MATRIX = {
    "left": (1, 9), "down": (2, 9), "up": (3, 9), "right": (7, 9),
    "copy": (6, 9), "escape": (7, 0), "delete": (5, 9),
    "f0": (2, 0), "f1": (7, 1), "f2": (7, 2), "f3": (7, 3), "f4": (1, 4),
    "f5": (7, 4), "f6": (7, 5), "f7": (1, 6), "f8": (7, 6), "f9": (7, 7),
}
HOLD_SECONDS = 0.01  # real seconds: at speed 10, 0.1 s is long enough to auto-repeat

root_dirpath = pathlib.Path(__file__).resolve().parent.parent
target = os.environ.get("BEEBIUM_TARGET") or json.loads((root_dirpath / "build/console/default.json").read_text())["target"]
with Beebium.connect(target) as bbc:
    for action in sys.argv[1:]:
        kind, _, value = action.partition(":")
        if kind == "text":
            bbc.keyboard.type(value.replace("\\r", "\r"))
            bbc.keyboard.wait_until_typing_complete()
        elif kind == "key":
            row, column = MATRIX[value]
            bbc.keyboard.matrix_down(row, column)
            time.sleep(HOLD_SECONDS)
            bbc.keyboard.matrix_up(row, column)
            time.sleep(HOLD_SECONDS)
        elif kind == "sleep":
            time.sleep(float(value))
        else:
            sys.exit(f"unknown action {action!r}")
