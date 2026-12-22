#!/bin/sh
# Build CambZ with Acorn's compiler, on an emulated BBC Micro with a 32016, as a
# person with the source disc would: install to the hard disc, then build there.
# The program is fetched to build/panos/cambz-rif.
#
#   tools/build-panos.sh            at ten times a real machine's speed
#   SPEED=1 tools/build-panos.sh    at a real machine's speed
#
# The machine is left running at the Panos prompt, in adfs::0.$.cambz. Stop it
# with tools/console.sh stop.
set -eu
project_dirpath=$(cd "$(dirname "$0")/.." && pwd)
cd "$project_dirpath"
console() { tools/console.sh "$@"; }
: "${SPEED:=10}"
floppy_filepath=build/console/default.dsd
mkdir -p build/console build/panos

# Run a Panos command; fail if it does. The prompt comes back either way.
panos() {
    console run "$1" --prompt "->" --timeout "${2:-120}"
    console run "show var cli\$resultcode" | grep -q '"16_0"' || {
        echo "build-panos: failed: $1" >&2; exit 1; }
}

tools/make-discs.sh source
console stop >/dev/null 2>&1 || true
cp "dist/cambz-source-$(tools/version.sh --file).dsd" "$floppy_filepath"      # the console's own floppy
console launch --preset model-b-plus-32016-copro -- --speed "$SPEED" \
    --floppy "0:$project_dirpath/$floppy_filepath"
console run "*Panos" --prompt "->" --timeout 120
panos "set date 20-dec-86 12:00"
panos "dfs::0.install" 600
panos "build" 6000
# Make room for the program (over 100 KB) on side 2 of the floppy, which is
# only a copy.
panos "delete dfs::2.* -noconfirm" 300
panos "copy cambz-rif -to dfs::2" 600
console get ::2.cambz-rif --to build/panos
ls -l build/panos/cambz-rif
