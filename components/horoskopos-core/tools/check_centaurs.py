"""Compare an integration (.npz) with Horizons vectors and report clone spread."""
import sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from horoskopos_core import Ephemeris
from sources import HorizonsSource

def ang(u, v):
    return np.degrees(np.arctan2(np.linalg.norm(np.cross(u.T, v.T), axis=1), (u * v).sum(0))) * 3600

d = np.load(sys.argv[1]); T, Y, nc = d["t"], d["y"], int(d["nclone"])
eph = Ephemeris("dist")
hz = HorizonsSource({20002060: "/home/claude/jpl/sb/vec_2060.csv", 20005145: "/home/claude/jpl/sb/vec_5145.csv"})
for k, (nid, nm) in enumerate([(20002060, "chiron"), (20005145, "pholus")]):
    i0 = k * (1 + nc)
    m = (T >= hz.t[nid][0]) & (T <= hz.t[nid][-1])   # Hermite-interpolate JPL's table at our times
    t = T[m]
    ours = Y[m, i0, :3].T - eph.position("sun", t)
    ref = hz.helio(nid, t)
    E = eph.position("earth", t) - eph.position("sun", t)
    a = ang(ours - E, ref - E)
    yrs = 2000 + (t - 2451545) / 365.25
    print(f"{nm}: vs Horizons (geocentric angle) 1900-2100 max {a[abs(yrs-2000)<100].max():.4f}\"  "
          f"1600-2500 max {a.max():.4f}\"  at {yrs[a.argmax()]:.0f};  |dr| max {np.linalg.norm(ours-ref,axis=0).max():.1f} km")
