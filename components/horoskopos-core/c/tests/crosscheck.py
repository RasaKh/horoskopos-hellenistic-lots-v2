"""C reader vs Python reader: positions AND velocities, every body, random
dates drawn inside each coverage interval (gap-aware), plus interval edges.
Run with the ASan build so the C side is also memory-checked."""
import subprocess
import sys

import numpy as np

sys.path.insert(0, "../src")
from horoskopos_core import Ephemeris  # noqa: E402


def sample(intervals, n, rng):
    lens = np.array([hi - lo for lo, hi in intervals])
    pick = rng.choice(len(intervals), size=n, p=lens / lens.sum())
    lo = np.array([intervals[i][0] for i in pick])
    hi = np.array([intervals[i][1] for i in pick])
    f = rng.uniform(0, 1, n)
    edges = [x for lo_, hi_ in intervals for x in (lo_, hi_)]
    return np.concatenate([lo * (1 - f) + hi * f, edges])


def main(exe, dist, n=1500):
    eph = Ephemeris(dist)
    rng = np.random.default_rng(7)
    earth = eph.coverage("earth")
    worst = {"pos_m": 0.0, "pos_rel": 0.0, "vel_rel": 0.0}
    count = 0
    for body in eph.bodies:
        for center in ("ssb", "earth"):
            if body == center:
                continue
            cov = eph.coverage(body)
            if center == "earth":
                from horoskopos_core.ephem import _intersect
                cov = _intersect(cov, earth)
            if body in ("earth", "moon") or center == "earth":
                pass
            t = sample(cov, n, rng)
            out = subprocess.run([exe, "-d", dist, "-b", body, "-c", center, "-v"],
                                 input="\n".join(f"{x:.17g}" for x in t), capture_output=True, text=True)
            if out.returncode != 0 or "ERROR" in out.stdout or out.stderr:
                print("FAIL", body, center, out.stderr[:800], out.stdout[:300])
                return 1
            c = np.array([[float(v) for v in l.split()[1:]] for l in out.stdout.strip().splitlines()]).T
            p, v = eph.state(body, t, center=center)
            dp = np.linalg.norm(c[:3] - p, axis=0)
            dv = np.linalg.norm(c[3:] - v, axis=0)
            worst["pos_m"] = max(worst["pos_m"], dp.max() * 1000)
            worst["pos_rel"] = max(worst["pos_rel"], (dp / np.linalg.norm(p, axis=0)).max())
            worst["vel_rel"] = max(worst["vel_rel"], (dv / np.linalg.norm(v, axis=0)).max())
            count += t.size
    print(f"{count} states, {len(eph.bodies)} bodies: max |C-Python| position {worst['pos_m']:.3g} m "
          f"(relative {worst['pos_rel']:.2g}); velocity relative {worst['vel_rel']:.2g}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
