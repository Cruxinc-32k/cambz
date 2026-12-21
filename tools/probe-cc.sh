#!/bin/sh
# Compile each file on a fresh emulated machine, so that one failure of
# Acorn's compiler cannot spoil the next compile.
#
#   tools/probe-cc.sh FILE.c...      at most 7 characters before .c
set -eu
cd "$(dirname "$0")/.."
for filepath in "$@"; do
    TIMEOUT=${TIMEOUT:-240} timeout 900 tools/try-cc.sh "$filepath" 2>&1 | grep -v '^\[default' || true
    tools/console.sh stop >/dev/null 2>&1 || true
done
