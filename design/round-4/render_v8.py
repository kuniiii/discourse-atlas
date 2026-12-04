"""Design round 4, board 26 (3 Dec 2026): source colour only on small things. Per-region works by source for a mix
strip in each region label, and hairline outlines (no fill) around places where one source clearly leads
(the "clear leads" mask of render_v7.py), over ink dots.

  .venv/bin/python -I design/round-4/render_v8.py   # img/r11-*.png into the round-2 canvas, data_v8.json here
"""
import collections, json, pathlib

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("render7", HERE / "render_v7.py")
R7 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R7)
R6, R4, R2 = R7.R6, R7.R4, R7.R2

fig, ax = R6.base()
ax.scatter(R4.X, R4.Y, s=0.35, c=R6.INK, alpha=0.42, linewidths=0, zorder=3)
for i, l in enumerate(R7.ORDER):
    m = ndimage.gaussian_filter(((R7.lead == i) & R7.crisp).astype(float), 1.2)
    if m.max() >= 0.5:
        ax.contour(R4.gxs, R4.gys, m, levels=[0.5], colors=[R7.LATTE[l]], linewidths=1.6, zorder=4)
R2.save(fig, "r11-outlines")

mix = {}
for k in range(R4.K):
    c = collections.Counter(R4.works[i]["lens"] for i in np.where(R4.REG == k)[0])
    mix[R4.rname[k]] = {R4.LENS_LABEL[l]: int(c.get(l, 0)) for l in R7.ORDER}
json.dump({"made": "design/round-4/render_v8.py on corpus/ of 3 Dec 2026 (full-text map)", "region_mix": mix},
          open(HERE / "data_v8.json", "w"), indent=1)
print(json.dumps(mix)[:400])
