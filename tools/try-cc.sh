#!/bin/sh
# Compile C files on Panos, beside CambZ's source on the hard disc, to find
# which construct the compiler fails on. Each is reported with its result.
#
#   tools/try-cc.sh FILE.c...      at most 7 characters before .c; files in
#                                  src/ are compiled as they are on the disc
#
# It puts the files on the source disc, launches a machine with it and installs
# it all, as tools/build-panos.sh does, then compiles each file there, with
# a timeout of TIMEOUT emulated seconds (default 900). A compile that runs out
# of time is stopped with ESCAPE. With KEEP=1 the machine is left running, at
# the Panos prompt in adfs::0.$.cambz, for tools/bisect-cc.py.
set -eu
project_dirpath=$(cd "$(dirname "$0")/.." && pwd)
cd "$project_dirpath"
console() { tools/console.sh "$@"; }
: "${SPEED:=10}"
: "${TIMEOUT:=900}"
floppy_filepath=build/console/default.dsd
mkdir -p build/console

result() { console run "show var cli\$resultcode" | grep -o '"16_[0-9A-F]*"' || true; }

tools/make-discs.sh source >/dev/null
console stop >/dev/null 2>&1 || true
[ "${KEEP:-}" = 1 ] || trap "console stop >/dev/null 2>&1 || true" EXIT
cp "dist/cambz-source-$(tools/version.sh --file).dsd" "$floppy_filepath"
for filepath in "$@"; do        # install copies them to the hard disc too
    [ "$(dirname "$filepath")" = src ] && continue     # already on the disc
    tools/disc.sh put --meta-format none \
        "$floppy_filepath::0.c.$(basename "$filepath" .c)" "$filepath"
done
console launch --preset model-b-plus-32016-copro -- --speed "$SPEED" \
    --floppy "0:$project_dirpath/$floppy_filepath" >/dev/null
console run "*Panos" --prompt "->" --timeout 120 >/dev/null
console run "set date 20-dec-86 12:00" --prompt "->" >/dev/null
console run "dfs::0.install" --prompt "->" --timeout 600 >/dev/null
console run "delete dfs::0.*-c -noconfirm" --prompt "->" --timeout 300 >/dev/null

log_dirpath=build/try-cc            # what each compile printed
mkdir -p "$log_dirpath"
for filepath in "$@"; do
    name=$(basename "$filepath" .c)
    start=$(date +%s)
    if console run "cc $name" --prompt "->" --timeout "$TIMEOUT" > "$log_dirpath/$name.txt" 2>&1; then
        echo "$name: $(result) in $(( $(date +%s) - start )) s"
        grep -v -e '^cc ' -e '^Product:' -e '^-> *$' "$log_dirpath/$name.txt" | head -20 || true
    else
        echo "$name: no answer after $TIMEOUT emulated seconds"
        console escape >/dev/null 2>&1 || true
        console run "" --prompt "->" --timeout 60 >/dev/null 2>&1 || true
    fi
done
