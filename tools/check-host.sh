#!/bin/sh
# Build CambZ on the host and play each test's commands in batch mode, comparing
# the transcript with the one expected.
#
#   tools/check-host.sh                 check every test
#   tools/check-host.sh czech praxix    check those tests
#   tools/check-host.sh --update [...]  make the transcripts the expected ones
#
# Each test is tests/NAME.cmds, the commands typed, and tests/NAME.out, the
# transcript expected. The story for each is in the table below: a game's, in
# games/GAME/downloads/, or a conformance test's, in external/stories/. The
# stories are fetched by tools/fetch-stories.sh. Transcripts are left in build/host/.
set -eu
project_dirpath=$(cd "$(dirname "$0")/.." && pwd)
cd "$project_dirpath"
update=false
[ "${1:-}" = "--update" ] && { update=true; shift; }

stories_dirpath=external/stories
[ -d "$stories_dirpath" ] && [ -d games/adventure/downloads ] || tools/fetch-stories.sh
make --quiet build/cambz-host
mkdir -p build/host

story_for() {
    case "$1" in
        advent)  echo games/adventure/downloads/advent.z3 ;;
        ext)     echo tests/ext.z5 ;;      # made by tools/make-ext-test.py
        catseye) echo games/catseye/downloads/catseye.z3 ;;
        dejavu)  echo games/dejavu/downloads/dejavu.z3 ;;
        czech)   echo "$stories_dirpath/czech/czech.z5" ;;
        praxix)  echo "$stories_dirpath/praxix/praxix.z5" ;;
        zsnake)  echo games/zsnake/downloads/zsnake.z5 ;;
        *)       echo "check-host: no story for test $1" >&2; exit 1 ;;
    esac
}

if [ $# -eq 0 ]; then
    set -- $(for f in tests/*.cmds; do basename "$f" .cmds; done)
fi
failures=0
for name in "$@"; do
    cmds_filepath="tests/$name.cmds"
    out_filepath="build/host/$name.out"
    # Saved games go in the current directory
    (cd build/host && rm -f "$name"[0-9] &&
        ASAN_OPTIONS=detect_leaks=0 ../cambz-host -b -i "../../$cmds_filepath" \
            "../../$(story_for "$name")") > "$out_filepath" 2>&1 || true
    if $update; then
        cp "$out_filepath" "tests/$name.out"
        echo "updated $name"
    elif cmp -s "$out_filepath" "tests/$name.out"; then
        echo "ok      $name"
    else
        echo "FAILED  $name: diff tests/$name.out $out_filepath"
        failures=$((failures + 1))
    fi
done
[ "$failures" -eq 0 ] || { echo "check-host: $failures failed" >&2; exit 1; }
