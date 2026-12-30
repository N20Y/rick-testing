#!/bin/bash
# Opens the site, starts the film, and makes Rick's room: an empty folder with ./me in it.
#
#   ./start.sh <visit> <name> [browser]
#   ./start.sh visits/1-new-customer monday-1 monday
#   ./start.sh visits/2-coming-back  monday-2 monday    (same browser: the site has seen him before)
set -euo pipefail
cd "$(dirname "$0")"
[ $# -ge 2 ] || { sed -n '2,6p' "$0"; exit 2; }
VISIT=${1%/}; NAME=$2; BROWSER=${3:-$2}; PORT=${RICK_PORT:-47814}
RUN=$PWD/runs/$NAME
ROOM=${RICK_ROOMS:-/tmp/rick-rooms}/$NAME      # outside any project, so he finds nothing to read

for tool in agent-browser ffmpeg pdftoppm node python3 curl; do
  command -v "$tool" >/dev/null || { echo "Install $tool first (see README.md)."; exit 1; }
done
[ -f settings.json ] || { echo "Copy settings.example.json to settings.json and fill it in."; exit 1; }
[ -f "$VISIT/cards.json" ] && [ -f "$VISIT/BRIEF.txt" ] || { echo "$VISIT needs a BRIEF.txt and a cards.json."; exit 1; }
[ ! -e "$RUN" ] && [ ! -e "$ROOM" ] || { echo "There already is a visit called $NAME."; exit 1; }
if python3 -c "import socket; socket.create_connection(('127.0.0.1', $PORT), 1)" 2>/dev/null; then
  echo "Port $PORT is in use. Stop the other visit, or set RICK_PORT."; exit 1
fi

SITE=$(python3 -c 'import json; print(json.load(open("settings.json"))["site"])')
HTTPS=$(python3 -c 'import json; print("--ignore-https-errors" if json.load(open("settings.json")).get("ignore_https_errors") else "")')

mkdir -p "$RUN" "$ROOM/pictures" "profiles/$BROWSER"
cp "$VISIT/cards.json" "$VISIT/BRIEF.txt" "$RUN/"
sed "s/47814/$PORT/" me > "$ROOM/me"; chmod +x "$ROOM/me"
echo "rick-$BROWSER" > "$RUN/browser"

ab() { agent-browser --session "rick-$BROWSER" "$@"; }
ab --profile "$PWD/profiles/$BROWSER" $HTTPS open "$SITE" >/dev/null
ab set viewport 1440 900 >/dev/null
ab record start "$RUN/film.mp4" --fps 15 --cursor >/dev/null
python3 -c 'import time; print(time.time())' > "$RUN/film-start.txt"

RICK_BROWSER=rick-$BROWSER nohup python3 server.py "$RUN" "$ROOM/pictures" "$PORT" > "$RUN/server.log" 2>&1 &
echo $! > "$RUN/server.pid"
for _ in $(seq 50); do grep -q ready "$RUN/server.log" && break; sleep 0.1; done
grep -q ready "$RUN/server.log" || { cat "$RUN/server.log"; echo "The server did not start."; exit 1; }

cat <<TXT
Rick's room: $ROOM
His brief:   $RUN/BRIEF.txt

Start a BRAND-NEW agent in his room, with the brief as its only message. With Claude Code:

  cd $ROOM && claude -p --model sonnet --effort low --restricted --strict-mcp-config \\
    --tools Bash,Read --allowedTools 'Bash(./me *)' < $RUN/BRIEF.txt

Watch along:  ./show.py $NAME
At the end:   ./stop.sh $NAME
TXT
