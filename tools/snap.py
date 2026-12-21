"""Save a picture of the console's machine's screen.

    tools/beebium.sh python tools/snap.py FILE.png
"""
import json, pathlib, sys
from beebium.client import Beebium

root_dirpath = pathlib.Path(__file__).resolve().parent.parent
target = json.loads((root_dirpath / "build/console/default.json").read_text())["target"]
with Beebium.connect(target) as bbc:
    bbc.video.capture_frame(timeout=5.0).save_png(sys.argv[1])
