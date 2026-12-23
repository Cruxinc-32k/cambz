#!/bin/sh
# Fetch the stories that are not kept here: each game's story and picture
# that is a URL in its game.toml (games/*/ and games-local/*/), into the build's
# cache, build/downloads/, where cambz-disc finds them; and the conformance
# tests, CZECH and Praxix, into external/stories/. git ignores both. A file
# already there is kept. A game's file that cannot be fetched is a warning, and
# the build leaves the game out; in a strict build (CAMBZ_STRICT=1, or CI=true,
# as on GitHub Actions) it is an error.
set -eu

repo_dirpath=$(cd "$(dirname "$0")/.." && pwd)
cd "$repo_dirpath"
archive_url="https://www.ifarchive.org/if-archive"

fetch() {
    # fetch URL FILEPATH
    if [ ! -f "$2" ]; then
        mkdir -p "$(dirname "$2")"
        curl -sfL -o "$2.partial" "$1"
        mv "$2.partial" "$2"
        echo "fetched $2"
    fi
}

# The games' stories and pictures given as URLs, those not fetched already
uv run --quiet --locked python -I tools/games.py fetch

# Conformance tests: CZECH (with its expected output) and Praxix, which the
# tests need: these must be fetched
stories_dirpath=external/stories
fetch "$archive_url/infocom/interpreters/tools/czech_0_8.zip" "$stories_dirpath/czech_0_8.zip"
fetch "$archive_url/infocom/interpreters/tools/praxix.zip" "$stories_dirpath/praxix.zip"
unzip -qo "$stories_dirpath/czech_0_8.zip" -d "$stories_dirpath/czech"
unzip -qo "$stories_dirpath/praxix.zip" -d "$stories_dirpath/praxix"
