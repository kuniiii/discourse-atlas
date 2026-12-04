#!/usr/bin/env python3
"""Contact sheets: many pages in 1280-wide frames on one page, so one browser screenshot covers them all.

The browser guard on the box allows 12 screenshots per session (subagents included). A sheet lets one
screenshot show every page at laptop width; `crop` then cuts it into one image per page.

  python3 scripts/sheet.py make NAME HEIGHT PATH [PATH ...]   write research/shots/NAME.html and NAME.json
        PATH: a page path relative to the project root (e.g. proposals/01-x/index.html) or an http(s) URL
        HEIGHT: frame height in px (e.g. 1100); each page renders in a 1280 x HEIGHT frame
  python3 scripts/sheet.py crop NAME                          cut research/shots/NAME.png into one PNG per page:
        proposals/NN-x/screenshot.png for proposal pages, research/shots/NAME-<i>.png otherwise

Serve the project root over http first (frames of file:// pages are unreliable):
  python3 -m http.server 8877 --bind 127.0.0.1 --directory /home/pk/Development/ai-canon-atlas
Then, one screenshot for the whole sheet (agent-browser, viewport 1280 wide):
  agent-browser --session canon-atlas-shots set viewport 1280 900
  agent-browser --session canon-atlas-shots open http://127.0.0.1:8877/research/shots/NAME.html
  agent-browser --session canon-atlas-shots wait 4000
  agent-browser --session canon-atlas-shots screenshot --full research/shots/NAME.png
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "research" / "shots"
W, LABEL = 1280, 28


def make(name, height, paths):
    SHOTS.mkdir(parents=True, exist_ok=True)
    frames, meta, y = [], [], 0
    for i, p in enumerate(paths):
        src = p if p.startswith("http") else "/" + p.lstrip("/")
        frames.append(f'<div class="lab">{i + 1}. {p}</div>'
                      f'<iframe src="{src}" width="{W}" height="{height}" loading="eager" scrolling="no"></iframe>')
        meta.append({"path": p, "y": y + LABEL, "h": height})
        y += LABEL + height
    html = ("<!doctype html><html><head><meta charset='utf-8'><title>sheet " + name + "</title><style>"
            "html,body{margin:0;background:#888;width:1280px}"
            f".lab{{height:{LABEL}px;line-height:{LABEL}px;font:13px monospace;color:#fff;background:#222;padding:0 8px;"
            "overflow:hidden;white-space:nowrap}"
            "iframe{display:block;border:0;background:#fff}</style></head><body>" + "".join(frames) + "</body></html>")
    (SHOTS / f"{name}.html").write_text(html)
    (SHOTS / f"{name}.json").write_text(json.dumps({"width": W, "frames": meta}, indent=1))
    print(f"wrote research/shots/{name}.html ({len(paths)} frames, total height {y}px)")


def crop(name):
    from PIL import Image  # .venv: uv pip install --python .venv/bin/python pillow
    meta = json.loads((SHOTS / f"{name}.json").read_text())
    img = Image.open(SHOTS / f"{name}.png")
    scale = img.width / meta["width"]
    for i, f in enumerate(meta["frames"]):
        box = (0, int(f["y"] * scale), img.width, int((f["y"] + f["h"]) * scale))
        part = img.crop(box)
        p = pathlib.Path(f["path"])
        if p.parts and p.parts[0] == "proposals":
            out = ROOT / p.parent / "screenshot.png"
        elif p.parts and p.parts[0] == "site":
            out = ROOT / "site" / "screenshot.png"
        else:
            out = SHOTS / f"{name}-{i + 1}.png"
        part.save(out)
        print(f"{f['path']} -> {out.relative_to(ROOT)} {part.size}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 4 and a[0] == "make":
        make(a[1], int(a[2]), a[3:])
    elif len(a) == 2 and a[0] == "crop":
        crop(a[1])
    else:
        sys.exit(__doc__)
