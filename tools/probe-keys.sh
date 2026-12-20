#!/bin/sh
# Compile probes/keys.c on Panos and press keys at it, to learn how a program can
# read single keys. The probe's output is printed, and is in
# build/console/default.transcript.
#
#   tools/probe-keys.sh            at ten times a real machine's speed
#   SPEED=1 tools/probe-keys.sh    at a real machine's speed
set -eu
project_dirpath=$(cd "$(dirname "$0")/.." && pwd)
cd "$project_dirpath"
console() { tools/console.sh "$@"; }
press() { tools/beebium.sh python tools/press.py "$@"; }
: "${SPEED:=10}"
floppy_filepath=build/console/default.ssd
mkdir -p build/console

# Run a Panos command; fail if it does. The prompt comes back either way.
panos() {
    console run "$1" --prompt "->" --timeout "${2:-120}"
    console run "show var cli\$resultcode" | grep -q '"16_0"' || {
        echo "probe-keys: failed: $1" >&2; exit 1; }
}

# Wait for the probe to say it is ready for test $1
ready() { console read --prompt "$1 ready>" --timeout 600; }

console stop >/dev/null 2>&1 || true
trap "console stop >/dev/null 2>&1 || true" EXIT
rm -f "$floppy_filepath"
tools/beebium.sh disc create "$floppy_filepath" --title "KEYS"
console launch --preset model-b-plus-32016-copro -- --speed "$SPEED" \
    --floppy "0:$project_dirpath/$floppy_filepath"
console run "*Panos" --prompt "->" --timeout 120
console put probes/keys.c --as keys-c
panos "cc dfs::0.keys" 600
panos "link dfs::0.keys c,pas" 600

console run "dfs::0.keys" --prompt "T1 ready>" --timeout 120
press text:ab
ready T2
press text:c sleep:3 text:d
ready T3
press key:up key:down key:left key:right key:copy key:f0 key:f1
ready T4
press text:x text:y 'text:\r'
ready T5
press key:escape
ready T6
press 'text:hello\r'
console read --prompt "->" --timeout 600    # Panos, after the probe
console screen | tail -6
tools/beebium.sh python - <<EOF
import json
from beebium.client import Beebium
t = json.load(open("build/console/default.json"))["target"]
with Beebium.connect(t) as bbc:
    bbc.video.capture_frame().to_pil_image().convert("RGB").save("build/probe-keys.png")
EOF
