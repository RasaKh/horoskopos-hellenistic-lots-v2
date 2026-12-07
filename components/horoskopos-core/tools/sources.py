"""Reference data sources the compressor fits against. Positions km, ICRF
axes, TDB Julian dates."""
from __future__ import annotations

import numpy as np

from de441_truth import Truth

AU = 149597870.7
GMS_AU = 2.9591220828411956e-04          # DE441 GM(Sun), AU^3/day^2
GMS = GMS_AU * AU**3                      # km^3/day^2


class PlanetSource:
    """DE441 planetary SPK kernels."""

    def __init__(self, *paths):
        self.tr = Truth(*paths)
        self.span = self.tr.span
        c = self.tr.kernels[0].comments()
        self.gm = {k: float(c.split("\n" + k + " ")[1].split()[0].replace("D", "E")) * AU**3
                   for k in ("GMS", "GM1")}

    def ssb(self, body, jd):
        return self.tr.ssb(body, jd)

    def geo(self, body, jd):
        assert body == 301
        return self.tr.moon_geo(jd)

    def helio(self, body, jd):
        return self.tr.helio(body, jd)

    def helio_pv(self, body, jd):
        return self.tr.helio_pv(body, jd)


class SpkHelioSource:
    """Small-body SPK file with Sun-centred segments (e.g. JPL sb441-n16)."""

    def __init__(self, path):
        self.tr = Truth(path)
        self.span = self.tr.span

    def helio(self, body, jd):
        return self.tr.raw(10, body, jd)

    def helio_pv(self, body, jd):
        return self.tr.raw_pv(10, body, jd)


class HorizonsSource:
    """Horizons heliocentric state-vector tables (CSV, km & km/day, ICRF,
    TDB), cubic-Hermite interpolated. {naif_id: csv_path}."""

    def __init__(self, tables):
        self.t, self.p, self.v = {}, {}, {}
        for body, path in tables.items():
            rows = {}
            for line in open(path):
                f = [x.strip() for x in line.split(",")]
                if len(f) >= 8 and f[0]:
                    rows[float(f[0])] = [float(x) for x in f[2:8]]
            t = np.array(sorted(rows))
            a = np.array([rows[k] for k in t])
            self.t[body], self.p[body], self.v[body] = t, a[:, :3].T, a[:, 3:].T
        self.span = (max(t[0] for t in self.t.values()), min(t[-1] for t in self.t.values()))

    def helio_pv(self, body, jd):
        jd = np.atleast_1d(np.asarray(jd, float))
        t, p, v = self.t[body], self.p[body], self.v[body]
        if jd.min() < t[0] or jd.max() > t[-1]:
            raise ValueError("date outside Horizons table")
        i = np.clip(np.searchsorted(t, jd) - 1, 0, len(t) - 2)
        h = t[i + 1] - t[i]
        s = (jd - t[i]) / h
        h00, h10 = 2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s
        h01, h11 = -2 * s**3 + 3 * s**2, s**3 - s**2
        pos = h00 * p[:, i] + h10 * h * v[:, i] + h01 * p[:, i + 1] + h11 * h * v[:, i + 1]
        d00, d10 = (6 * s**2 - 6 * s) / h, 3 * s**2 - 4 * s + 1
        d01, d11 = (-6 * s**2 + 6 * s) / h, 3 * s**2 - 2 * s
        vel = d00 * p[:, i] + d10 * v[:, i] + d01 * p[:, i + 1] + d11 * v[:, i + 1]
        return pos, vel

    def helio(self, body, jd):
        return self.helio_pv(body, jd)[0]


class IntegrationSource:
    """Our own N-body integration of small bodies (integrate_centaurs.py
    output): barycentric 5-day states, cubic-Hermite interpolated; served
    heliocentric using DE441's Sun. Each body's span is limited to where its
    chaos clones stay within `limit_arcsec` of the nominal orbit."""

    def __init__(self, npz, planet_src, ids, limit_arcsec=3600.0, precise_arcsec=60.0):
        d = np.load(npz)
        T, Y, nc = d["t"], d["y"], int(d["nclone"])
        self.ps = planet_src
        self.t, self.p, self.v, self.spans, self.precise = {}, {}, {}, {}, {}
        for k, nid in enumerate(ids):
            i0 = k * (1 + nc)
            base = Y[:, i0]
            spread = np.linalg.norm(Y[:, i0 + 1:i0 + 1 + nc, :3] - base[:, None, :3], axis=2).max(1)
            ang = np.degrees(spread / np.linalg.norm(base[:, :3], axis=1)) * 3600
            ep = float(d["epoch"])

            def limits(thr):
                past = T[(T < ep) & (ang > thr)]
                fut = T[(T > ep) & (ang > thr)]
                return (past.max() if past.size else T[0], fut.min() if fut.size else T[-1])
            self.t[nid], self.p[nid], self.v[nid] = T, base[:, :3].T.copy(), base[:, 3:].T.copy()
            self.spans[nid] = limits(limit_arcsec)
            self.precise[nid] = limits(precise_arcsec)
        self.span = (min(a for a, _ in self.spans.values()), max(b for _, b in self.spans.values()))

    def body_span(self, nid):
        return self.spans[nid]

    def _bary_pv(self, nid, jd):
        jd = np.atleast_1d(np.asarray(jd, float))
        t, p, v = self.t[nid], self.p[nid], self.v[nid]
        if jd.min() < t[0] or jd.max() > t[-1]:
            raise ValueError("date outside integration")
        i = np.clip(np.searchsorted(t, jd) - 1, 0, len(t) - 2)
        h = t[i + 1] - t[i]
        s = (jd - t[i]) / h
        h00, h10, h01, h11 = 2*s**3 - 3*s**2 + 1, s**3 - 2*s**2 + s, -2*s**3 + 3*s**2, s**3 - s**2
        pos = h00 * p[:, i] + h10 * h * v[:, i] + h01 * p[:, i + 1] + h11 * h * v[:, i + 1]
        d00, d10, d01, d11 = (6*s**2 - 6*s) / h, 3*s**2 - 4*s + 1, (-6*s**2 + 6*s) / h, 3*s**2 - 2*s
        vel = d00 * p[:, i] + d10 * v[:, i] + d01 * p[:, i + 1] + d11 * v[:, i + 1]
        return pos, vel

    def helio_pv(self, nid, jd):
        p, v = self._bary_pv(nid, jd)
        ps, vs = self.ps.tr.raw_pv(0, 10, jd)
        return p - ps, v - vs

    def helio(self, nid, jd):
        return self.helio_pv(nid, jd)[0]
