#!/bin/sh
# Fetch the stories that are not kept here: the conformance tests, CZECH and
# Praxix, into external/stories/, which git ignores, and any game's story or
# picture that is missing and has a url in its game.toml (story-url, art-url,
# in games/*/ and games-local/*/), to where its story or art says, such as
# downloads/ in its folder, which git also ignores. A file already there is
# kept. A game's file that cannot be fetched is a warning, and the build leaves
# the game out; in a strict build (CAMBZ_STRICT=1, or CI=true, as on GitHub
# Actions) it is an error.
set -eu

repo_dirpath=$(cd "$(dirname "$0")/.." && pwd)
cd "$repo_dirpath"
archive_url="https://www.ifarchive.org/if-archive"

truthy() { case $1 in 1|[Tt]rue|TRUE|[Yy]es|YES) return 0 ;; *) return 1 ;; esac; }
strict=false
if truthy "${CAMBZ_STRICT:-}" || truthy "${CI:-}"; then strict=true; fi

fetch() {
    # fetch URL FILEPATH: false if it cannot be fetched
    if [ ! -f "$2" ]; then
        mkdir -p "$(dirname "$2")"
        if ! curl -sfL -o "$2.partial" "$1"; then
            rm -f "$2.partial"
            return 1
        fi
        mv "$2.partial" "$2"
        echo "fetched $2"
    fi
}

# The games' stories and pictures, those not there
tab=$(printf '\t')
downloads=$(uv run --quiet --locked python -I tools/games.py downloads)
failures=$(printf '%s\n' "$downloads" | while IFS=$tab read -r url filepath; do
    [ -z "$url" ] || fetch "$url" "$filepath" >&2 || echo "$url ($filepath)"
done)
if [ -n "$failures" ]; then
    printf '%s\n' "$failures" | while read -r failure; do
        echo "fetch-stories: cannot fetch $failure" >&2
    done
    if $strict; then exit 1; fi
    echo "fetch-stories: warning: the build leaves out the games without them" >&2
fi

# Conformance tests: CZECH (with its expected output) and Praxix, which the
# tests need: these must be fetched
stories_dirpath=external/stories
fetch "$archive_url/infocom/interpreters/tools/czech_0_8.zip" "$stories_dirpath/czech_0_8.zip"
fetch "$archive_url/infocom/interpreters/tools/praxix.zip" "$stories_dirpath/praxix.zip"
unzip -qo "$stories_dirpath/czech_0_8.zip" -d "$stories_dirpath/czech"
unzip -qo "$stories_dirpath/praxix.zip" -d "$stories_dirpath/praxix"
