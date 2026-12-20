#!/bin/sh
# Run beebium-console against this project's own emulated machine.
exec "$(dirname "$0")/beebium.sh" beebium-console "$@"
