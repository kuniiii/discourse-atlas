#!/usr/bin/env bash
# Base map pictures for boards 36 to 41 (4 Dec 2026): the live atlas-v3 canvas at 1280 x 800, device scale 2, panel open,
# jig closed, no box, nothing found; the left 908 x 680 CSS px (the open map area) read with toDataURL.
# Usage: capture_v10.sh OUTDIR   (then point capture_v10.json "dir" at OUTDIR and run make_boards_v10.py)
set -e
OUT=${1:?outdir}; mkdir -p "$OUT"
B='https://private-shelf.invalid/pages/canon-atlas-v3/'
CROP='(() => { const c = document.getElementById("ca-canvas"), d = devicePixelRatio, o = document.createElement("canvas"); o.width = 908 * d; o.height = 680 * d; o.getContext("2d").drawImage(c, 0, 0, 908 * d, 680 * d, 0, 0, 908 * d, 680 * d); return JSON.stringify({ v: atlasState().view, d, url: o.toDataURL("image/png") }); })()'
agent-browser --session v3-focus set viewport 1280 800 2
for pair in 'home|#w=2025-01.2026-11&s=none&b=none&t=about&jig=0&in=0' 'zoom|#w=2025-01.2026-11&s=none&b=none&z=3.000,0.6120,0.6468&t=about&jig=0&in=0' 'zoom6|#w=2026-06.2026-11&s=none&b=none&z=3.000,0.6120,0.6468&t=about&jig=0&in=0'; do
  n=${pair%%|*}; h=${pair#*|}
  agent-browser --session v3-focus open about:blank >/dev/null
  agent-browser --session v3-focus open "$B$h" >/dev/null || true
  agent-browser --session v3-focus wait 4000 >/dev/null
  agent-browser --session v3-focus eval "$CROP" > "$OUT/$n.raw"
  python3 -c "import json,base64,sys; o=json.loads(json.loads(open('$OUT/$n.raw').read())); open('$OUT/$n.png','wb').write(base64.b64decode(o['url'].split(',')[1])); json.dump({'v':o['v'],'d':o['d']},open('$OUT/$n.view.json','w'))"
done
