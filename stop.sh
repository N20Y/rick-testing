#!/bin/bash
# ./stop.sh <name>: ends the film and the server, closes the browser, and shows the odd moments.
set -euo pipefail
cd "$(dirname "$0")"
RUN=runs/${1:?usage: ./stop.sh <name>}
SESSION=$(cat "$RUN/browser")
agent-browser --session "$SESSION" record stop || true
[ ! -f "$RUN/server.pid" ] || kill "$(cat "$RUN/server.pid")" 2>/dev/null || true
rm -f "$RUN/server.pid"
agent-browser --session "$SESSION" close >/dev/null || true
agent-browser --session "$SESSION-reader" close >/dev/null 2>&1 || true
./show.py "$1" --odd
echo "Pictures of the odd moments: $RUN/weird    Film: $RUN/film.mp4"
