#!/usr/bin/env bash
# DOM checks for every board copy in check/, at the given viewport widths, in one agent-browser session.
# Usage: design/round-2/check/run.sh PORT [WIDTH ...]   (the project root must be served on 127.0.0.1:PORT)
set -euo pipefail
cd "$(dirname "$0")"
PORT=$1; shift
WIDTHS=${*:-1440 1280}
S=canon-design-round
for W in $WIDTHS; do
  mkdir -p "res-$W"
  agent-browser --session $S set viewport "$W" 900 >/dev/null
  for f in $(python3 -c "import json;print(' '.join(b['file'] for b in json.load(open('boards.json'))))"); do
    if [ "$f" = "Main.html" ] && [ "$W" != "2400" ]; then continue; fi
    agent-browser --session $S open "http://127.0.0.1:$PORT/design/round-2/check/$f" >/dev/null
    agent-browser --session $S wait --load load >/dev/null
    agent-browser --session $S wait --fn "[...document.images].every(i => i.complete)" >/dev/null
    agent-browser --session $S eval --stdin < dom-check.js > "res-$W/${f%.html}.json"
  done
done
echo done
