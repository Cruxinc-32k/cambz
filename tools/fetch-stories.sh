#!/bin/sh
# Fetch the story files used to test CambZ into external/stories/.
# They are not kept in the repository: their licences vary.
set -eu

repo_dirpath=$(cd "$(dirname "$0")/.." && pwd)
stories_dirpath="$repo_dirpath/external/stories"
archive_url="https://www.ifarchive.org/if-archive"

mkdir -p "$stories_dirpath"
cd "$stories_dirpath"

fetch() {
    # fetch URL [FILENAME]
    filename=${2:-$(basename "$1")}
    if [ ! -f "$filename" ]; then
        curl -sfL -o "$filename" "$1"
        echo "fetched $filename"
    fi
}

# Version 3 games
for name in advent catseye dejavu moonglow; do
    fetch "$archive_url/games/zcode/$name.z3"
done

# Version 5 games, on discs of their own (tools/make-discs.sh games). ZSnake,
# which plays in real time, is also a test of timed reads ("`" in a test's
# commands is a key not pressed: the time runs out there)
for name in 905 Balances photopia shade minster curses Zokoban zsnake SameGame; do
    fetch "$archive_url/games/zcode/$name.z5"
done

# Conformance tests: CZECH (with its expected output) and Praxix
fetch "$archive_url/infocom/interpreters/tools/czech_0_8.zip"
fetch "$archive_url/infocom/interpreters/tools/praxix.zip"
unzip -qo czech_0_8.zip -d czech
unzip -qo praxix.zip -d praxix
