#!/bin/sh
# Fetch the stories: each game's, from the URL in its game.toml (games/*/ and
# games-local/*/), into its folder's downloads/, and the conformance tests,
# CZECH and Praxix, into external/stories/. git ignores both: the stories are
# their authors', on terms that vary. A file already there is kept.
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

# The games' stories
tab=$(printf '\t')
downloads=$(uv run --quiet --locked python -I tools/games.py downloads)
printf '%s\n' "$downloads" | while IFS=$tab read -r url story_filepath; do
    [ -z "$url" ] || fetch "$url" "$story_filepath"
done

# Conformance tests: CZECH (with its expected output) and Praxix
stories_dirpath=external/stories
fetch "$archive_url/infocom/interpreters/tools/czech_0_8.zip" "$stories_dirpath/czech_0_8.zip"
fetch "$archive_url/infocom/interpreters/tools/praxix.zip" "$stories_dirpath/praxix.zip"
unzip -qo "$stories_dirpath/czech_0_8.zip" -d "$stories_dirpath/czech"
unzip -qo "$stories_dirpath/praxix.zip" -d "$stories_dirpath/praxix"
