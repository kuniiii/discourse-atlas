#!/usr/bin/env python3
"""favicon.ico and apple-touch-icon.png, drawn from favicon.svg (the same square and the same four dots).

  .venv/bin/python scripts/launch/static/make_icons.py

Browsers that take no SVG icon ask for /favicon.ico; iOS bookmarks and "Add to Home Screen" ask for
/apple-touch-icon.png. Both are drawn here with Pillow from the numbers in favicon.svg, so the three files cannot drift:
change the SVG, run this, commit all three. The ICO keeps the SVG's rounded corners on a clear ground (16, 32 and 48
px); the touch icon is a full square, 180 px, with no clear pixels (iOS rounds it itself and paints clear ones black).
"""
import pathlib, re

from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
SS = 8   # drawn this many times larger, then scaled down, so the edges are smooth


def shapes(svg):
    """The SVG's view box side, its ground (corner radius, colour) and its dots [(cx, cy, r, colour)]."""
    box = float(re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).group(1))
    rect = re.search(r'<rect [^>]*rx="([\d.]+)"[^>]*fill="(#[0-9A-Fa-f]{6})"', svg)
    dots = [(float(x), float(y), float(r), c) for x, y, r, c in
            re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)" fill="(#[0-9A-Fa-f]{6})"', svg)]
    assert rect and len(dots) == svg.count("<circle"), "favicon.svg changed shape: this reads one rect and plain circles"
    return box, float(rect.group(1)), rect.group(2), dots


def draw(size, rounded):
    box, rx, ground, dots = shapes((HERE / "favicon.svg").read_text())
    k = size * SS / box
    im = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0) if rounded else ground)
    dr = ImageDraw.Draw(im)
    if rounded:
        dr.rounded_rectangle((0, 0, size * SS - 1, size * SS - 1), radius=rx * k, fill=ground)
    for cx, cy, r, colour in dots:
        dr.ellipse(((cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k), fill=colour)
    return im.resize((size, size), Image.LANCZOS)


def main():
    sizes = (16, 32, 48)
    big = draw(sizes[-1], True)
    big.save(HERE / "favicon.ico", format="ICO", sizes=[(s, s) for s in sizes], append_images=[draw(s, True) for s in sizes[:-1]])
    draw(180, False).convert("RGB").save(HERE / "apple-touch-icon.png", optimize=True)
    for name in ("favicon.ico", "apple-touch-icon.png"):
        print(f"{name} {(HERE / name).stat().st_size} bytes")


if __name__ == "__main__":
    main()
