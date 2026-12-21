#!/bin/sh
# Run oaknut's disc command, from this project's own locked environment, whatever
# Beebium tools/beebium.sh is using.
exec uv run --quiet --locked --project "$(cd "$(dirname "$0")/.." && pwd)" disc "$@"
