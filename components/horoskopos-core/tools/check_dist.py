"""Validate every file in a dist folder against its source; report spans."""
import glob, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from horoskopos_core.ephem import _File
from tiles import SOURCES, year_jd

def yr(jd): return 2000 + (jd - 2451545.0) / 365.2425
srcs = {}
rows = []
for path in sorted(glob.glob(os.path.join(sys.argv[1], "*.heph"))):
    f = _File(path); h = f.header; g = h["group"]
    src = srcs.get(g) or srcs.setdefault(g, SOURCES[g]())
    lo, hi = f.span
    worst = 0.0
    for b in h["bodies"]:
        nm = b["name"]
        t = np.random.default_rng(0).uniform(*b.get("span", f.span), 3000)
        if b["frame"] == "geo":
            ref = src.geo(b["id"], t)
            got = f.channels(nm, t)
        elif b["frame"] == "ssb":
            ref, got = src.ssb(b["id"], t), f.channels(nm, t)
        elif b["frame"] == "helio":
            ref, got = src.helio(b["id"], t), f.channels(nm, t)
        else:
            ref, got = src.helio(b["id"], t), f.elem_pos(nm, t)
        worst = max(worst, (np.linalg.norm(ref - got, axis=0) / b["tol_km"]).max())
    ya, yb = h["years"]
    rows.append((g, h["kind"], ya, yb, yr(lo) - ya, yr(hi) - yb, worst, os.path.getsize(path) / 1e6))
    print(f"{os.path.basename(path):34s} edge offsets {yr(lo)-ya:+6.2f} / {yr(hi)-yb:+6.2f} yr   "
          f"worst error {worst:.2f} x budget   {os.path.getsize(path)/1e6:6.2f} MB", flush=True)
print("\nall within budget:", all(r[6] <= 1.0 for r in rows))
