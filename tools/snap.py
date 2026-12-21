"""Save a picture of the console's machine's screen.

    tools/beebium.sh python tools/snap.py FILE.png

The console's machine, or the one at BEEBIUM_TARGET (host:port).
"""
import json, os, pathlib, sys
from beebium.client import Beebium

root_dirpath = pathlib.Path(__file__).resolve().parent.parent
target = os.environ.get("BEEBIUM_TARGET") or json.loads((root_dirpath / "build/console/default.json").read_text())["target"]
with Beebium.connect(target) as bbc:
    bbc.video.capture_frame(timeout=5.0).save_png(sys.argv[1])
