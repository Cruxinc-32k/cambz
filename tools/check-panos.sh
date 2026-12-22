#!/bin/sh
# Play each test on Panos with the program tools/build-panos.sh built, and compare
# its transcript with the host's (made by tools/check-host.sh).
#
#   tools/check-panos.sh [NAME]...   the tests named, or all of them
#
# It launches a fresh machine with a test disc holding the program, the stories
# and the commands. Transcripts are left in build/panos/NAME.out.
set -eu
project_dirpath=$(cd "$(dirname "$0")/.." && pwd)
cd "$project_dirpath"
console() { tools/console.sh "$@"; }
: "${SPEED:=10}"
floppy_filepath=build/console/default.dsd
mkdir -p build/console build/panos

[ -f build/panos/cambz-rif ] || { echo "check-panos: run tools/build-panos.sh first" >&2; exit 1; }
tools/check-host.sh "$@" >/dev/null || true      # the host's transcripts, to compare
tools/make-discs.sh test
console stop >/dev/null 2>&1 || true
trap "console stop >/dev/null 2>&1 || true" EXIT
cp dist/cambz-test.dsd "$floppy_filepath"      # the console's own floppy
console launch --preset model-b-plus-32016-copro -- --speed "$SPEED" \
    --floppy "0:$project_dirpath/$floppy_filepath" >/dev/null
console run "*Panos" --prompt "->" --timeout 120 >/dev/null
console run "set date 20-dec-86 12:00" --prompt "->" >/dev/null
console run "set dir dfs::0" --prompt "->" >/dev/null     # saved games go here

if [ $# -eq 0 ]; then
    set -- $(for f in tests/*.cmds; do basename "$f" .cmds; done)
fi
failures=0
for name in "$@"; do
    case "$name" in
        ext) side=0 ;;          # side 2 is full
        *)   side=2 ;;          # stories on side 2
    esac
    command="cambz -b -i $name-txt dfs::$side.$name-dat"
    console run "$command" --prompt "->" --timeout 6000 > "build/panos/$name.raw" || true
    # Drop the command line echoed and the prompt after, and the console's notes;
    # make the line ends the host's, and the beeps the console writes as [07]
    # the bytes the host writes.
    tr -d '\r' < "build/panos/$name.raw" |
        sed -e "1{/^$command\$/d;}" -e '${/^-> *$/d;}' -e '/^beebium-console:/d' \
            -e "s/\[07\]/$(printf '\a')/g" \
        > "build/panos/$name.out"
    if cmp -s "build/panos/$name.out" "build/host/$name.out"; then
        echo "ok      $name"
    else
        echo "FAILED  $name: diff build/host/$name.out build/panos/$name.out"
        failures=$((failures + 1))
    fi
done
[ "$failures" -eq 0 ] || { echo "check-panos: $failures failed" >&2; exit 1; }
