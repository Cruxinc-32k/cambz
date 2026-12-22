#!/bin/sh
# Print CambZ's version, from src/version.h, which bump-my-version keeps:
#
#   tools/version.sh            2026.1
#   tools/version.sh --file     2026_1, as the discs' names have it
set -eu
version=$(sed -n 's/^#define[[:space:]]*CAMBZ_VERSION[[:space:]]*"\(.*\)"/\1/p' \
    "$(dirname "$0")/../src/version.h")
[ -n "$version" ] || { echo "version: none in src/version.h" >&2; exit 1; }
if [ "${1:-}" = "--file" ]; then
    echo "$version" | tr . _
else
    echo "$version"
fi
