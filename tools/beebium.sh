#!/bin/sh
# Run a command with Beebium to hand: tools/beebium.sh COMMAND [ARGUMENT]...
#
# uv installs it from PyPI, in the version uv.lock gives. To use a Beebium source
# tree with a built server instead, set BEEBIUM_DIRPATH to where it is.
project_dirpath=$(cd "$(dirname "$0")/.." && pwd)
: "${BEEBIUM_CONSOLE_DIRPATH:=$project_dirpath/build/console}"
export BEEBIUM_CONSOLE_DIRPATH
if [ -n "${BEEBIUM_DIRPATH:-}" ]; then
    : "${BEEBIUM_SERVER:=$BEEBIUM_DIRPATH/build/src/server/beebium-server}"
    export BEEBIUM_SERVER
    exec uv run --quiet --project "$BEEBIUM_DIRPATH/clients/beebium-python-client" \
        --extra console --extra imaging "$@"
fi
exec uv run --quiet --locked --project "$project_dirpath" "$@"
