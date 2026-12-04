"""Quick look at saved harness runs of C-consensus against its reference (light: loads npz, runs compare())."""
import glob, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, STUDY)
sys.path.insert(0, os.path.join(STUDY, "harness"))
from harness import metrics  # noqa: E402
import run as R  # noqa: E402
d = os.path.join(STUDY, "results", "runs", "C-consensus")
ref = R.load_run(os.path.join(d, "ref.npz"))["levels"]
for f in sorted(glob.glob(os.path.join(d, "*.npz"))):
    rid = os.path.basename(f)[:-4]
    if rid == "ref":
        continue
    b = R.load_run(f)["levels"]
    for lv in ref:
        c = metrics.compare(ref[lv], b[lv])
        print(f"{rid:22s} {lv:17s} ari {c['ari']:.3f} nmi {c['nmi']:.3f} tv {c['tv']:.3f} jac06 {c['jaccard06']:.3f}")
