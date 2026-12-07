# SPDX-License-Identifier: MIT
"""Reader for HEPH1 ephemeris files (compressed JPL DE441 and small bodies).

Files are modular: a lite file, a core file and 1000-year bolt-on tiles per
group (planets, asteroids, centaurs). Give the reader any mix of files or
directories; each date is served by whichever loaded file covers it.

    eph = Ephemeris("dist/")                     # every *.heph in the folder
    eph = Ephemeris("planets-lite_1500_2500.heph", "asteroids-lite_1500_2500.heph")
    eph.position("mars", jd_tdb)                 # barycentric ICRF km
    eph.position("moon", jd_tdb, center="earth")
    eph.state("ceres", jd_tdb)                   # (position km, velocity km/day)
    eph.coverage("chiron")                       # [(jd_start, jd_end), ...] gap-aware

Mars and beyond are planetary-system barycentres, as in DE441.
Time argument is TDB Julian date.

Velocities: state() differences two positions 2h apart that are evaluated
from the *same* slices (those covering the requested date), so the result
is the derivative of one smooth polynomial: no spikes at slice or tile
boundaries, and no failures at the edge of coverage.
"""
from __future__ import annotations

import os
import threading

import numpy as np

from . import _elements as E
from . import _heph
from ._heph import CorruptData, FormatError  # noqa: F401  (re-exported)

AU = 149597870.7
CLIGHT = 299792.458
MAX_FRAME_DEPTH = 4
X_SLACK = 0.05          # anchored evaluation may step this far outside [-1, 1]


class OutOfRange(ValueError):
    pass


class _File:
    def __init__(self, path):
        self.path = path
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            self.header, self._data0 = _heph.read_header(f)
        _heph.validate_header(self.header, size - self._data0)
        self.bodies = {b["name"]: b for b in self.header["bodies"]}
        self.span = tuple(self.header["span"])
        self.grid0 = float(self.header["grid0"])
        self._coef = {}
        self._lock = threading.Lock()

    def body_span(self, name):
        return tuple(self.bodies[name].get("span", self.span))

    def _coefs(self, name):
        c = self._coef.get(name)          # dict reads are atomic in CPython
        if c is not None:
            return c
        with self._lock:
            if name not in self._coef:
                b = self.bodies[name]
                with open(self.path, "rb") as f:
                    f.seek(self._data0 + b["offset"])
                    blob = f.read(b["nbytes"])
                if len(blob) != b["nbytes"]:
                    raise CorruptData(f"{self.path}: truncated data for {name}")
                ints = _heph.decode_body(blob, b["nslices"], b["n"], b["delta"], b["nchan"],
                                         b.get("crc32"), b.get("raw_len"))
                coef = ints.astype(np.float64) * b["q"]
                if not np.isfinite(coef).all():
                    raise CorruptData(f"{self.path}: non-finite coefficients for {name}")
                self._coef[name] = coef
            return self._coef[name]

    def channels(self, name, jd, anchor=None):
        """Chebyshev channels at jd, using the slices that cover `anchor`
        (default: jd itself)."""
        b = self.bodies[name]
        L = b["L"]
        rel = (jd - self.grid0) / L - b["i0"]
        rel_a = rel if anchor is None else (anchor - self.grid0) / L - b["i0"]
        idx = np.clip(np.floor(rel_a).astype(np.int64), 0, b["nslices"] - 1)
        x = 2.0 * (rel - idx) - 1.0
        if np.any(np.abs(x) > 1.0 + X_SLACK):
            raise CorruptData(f"{self.path}: {name} evaluated outside its slices")
        c = self._coefs(name)[idx]  # (N, chan, n+1)
        n = c.shape[2] - 1
        T = np.empty((n + 1, x.size))
        T[0] = 1.0
        if n:
            T[1] = x
        for k in range(2, n + 1):
            T[k] = 2 * x * T[k - 1] - T[k - 2]
        return np.einsum("nck,kn->cn", c, T)

    def elem_pos(self, name, jd, anchor=None):
        b = self.bodies[name]
        el = self.channels(name, jd, anchor) / np.asarray(b["scale"])[:, None]
        el[5] += b["L0"] + b["nmot"] * (jd - b["t0"])
        try:
            return E.to_position(el)
        except ValueError as e:
            raise CorruptData(f"{self.path}: {name}: {e}") from None


def _merge(spans):
    out = []
    for lo, hi in sorted(spans):
        if out and lo <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], hi))
        else:
            out.append((lo, hi))
    return out


def _intersect(a, b):
    out, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        lo, hi = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if lo < hi:
            out.append((lo, hi))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return out


class Ephemeris:
    def __init__(self, *paths):
        files = []
        for p in paths:
            if os.path.isdir(p):
                files += sorted(os.path.join(p, f) for f in os.listdir(p)
                                if f.endswith(".heph") and os.path.isfile(os.path.join(p, f)))
            else:
                files.append(p)
        if not files:
            raise FileNotFoundError("no .heph files given")
        self.files = [_File(f) for f in files]
        self._route = {}  # body -> [(lo, hi, file)]
        for f in self.files:
            for name in f.bodies:
                lo, hi = f.body_span(name)
                self._route.setdefault(name, []).append((lo, hi, f))
        for v in self._route.values():
            v.sort(key=lambda r: (r[0], -(r[1] - r[0])))
        emrats = {f.header.get("constants", {}).get("EMRAT") for f in self.files} - {None}
        if len(emrats) > 1:
            raise FormatError(f"loaded files disagree on EMRAT: {sorted(emrats)}")
        self.emrat = emrats.pop() if emrats else None
        planets = next((f for f in self.files if f.header.get("group") == "planets"), self.files[0])
        c = planets.header.get("constants", {})
        self.au = c.get("AU", AU)
        self.clight = c.get("CLIGHT", CLIGHT)

    # ---- metadata --------------------------------------------------------
    @property
    def bodies(self):
        b = set(self._route)
        if self._has_earth:
            b.add("earth")
        return sorted(b)

    @property
    def _has_earth(self):
        return "emb" in self._route and "moon" in self._route and self.emrat is not None

    def coverage(self, body):
        """Merged, gap-aware [(jd_start, jd_end), ...] over which `body` is
        available. "earth" needs both the Earth-Moon barycentre and the Moon."""
        if body == "earth":
            if not self._has_earth:
                return []
            return _intersect(self.coverage("emb"), self.coverage("moon"))
        return _merge((lo, hi) for lo, hi, _ in self._route.get(body, []))

    def body_info(self, body):
        """Header entries of `body` in each loaded file (incl. precise_span /
        usable_span for chaos-limited small bodies)."""
        return [dict(f.bodies[body], file=f.path) for _, _, f in self._route.get(body, [])]

    @property
    def span(self):
        """Overall (first, last) coverage of the Sun."""
        c = self.coverage("sun")
        return (c[0][0], c[-1][1]) if c else (None, None)

    # ---- evaluation --------------------------------------------------------
    def _dispatch(self, name, jd, anchor, fn):
        """fn(file, name, jd_subset, anchor_subset) for each file covering part
        of `anchor` (routing is by anchor; evaluation at jd)."""
        if name not in self._route:
            raise KeyError(f"unknown body {name!r}; loaded: {', '.join(self.bodies)}")
        out = np.empty((3, jd.size))
        todo = np.ones(jd.size, bool)
        for lo, hi, f in self._route[name]:
            m = todo & (anchor >= lo) & (anchor <= hi)
            if m.any():
                out[:, m] = fn(f, name, jd[m], anchor[m])
                todo &= ~m
            if not todo.any():
                return out
        bad = anchor[todo]
        raise OutOfRange(f"{name}: JD {bad.min()}..{bad.max()} not covered by loaded files "
                         f"(coverage {self.coverage(name)})")

    def _moon_geo(self, jd, anchor):
        def fn(f, n, j, a):
            if f.bodies[n]["frame"] != "geo":
                raise FormatError(f"{f.path}: moon must be stored geocentric")
            return f.channels(n, j, a)
        return self._dispatch("moon", jd, anchor, fn)

    def _bary(self, body, jd, anchor, depth=0):
        if depth > MAX_FRAME_DEPTH:
            raise FormatError("frame references nest too deeply (cycle?)")
        if body in ("earth", "moon"):
            if not self._has_earth:
                raise KeyError("earth/moon need emb, moon and EMRAT (a planets file)")
            emb = self._bary("emb", jd, anchor, depth + 1)
            geo = self._moon_geo(jd, anchor)
            k = 1.0 / (1.0 + self.emrat)
            return emb - geo * k if body == "earth" else emb + geo * (1 - k)

        def fn(f, name, j, a):
            fr = f.bodies[name]["frame"]
            if fr == "ssb":
                return f.channels(name, j, a)
            if fr == "helio":
                return f.channels(name, j, a) + self._bary("sun", j, a, depth + 1)
            if fr == "elem":
                return f.elem_pos(name, j, a) + self._bary("sun", j, a, depth + 1)
            raise FormatError(f"{name}: frame {fr} has no barycentric form")
        return self._dispatch(body, jd, anchor, fn)

    def position(self, body, jd, center="ssb", anchor=None):
        """Geometric position (km, ICRF) of `body` relative to `center`
        ("ssb", "sun", "earth" or any body) at TDB jd. `anchor` (advanced):
        evaluate with the slices that cover these dates instead of jd's."""
        scalar = np.ndim(jd) == 0
        jd = np.atleast_1d(np.asarray(jd, dtype=float))
        if not np.isfinite(jd).all():
            raise ValueError("jd must be finite")
        anchor = jd if anchor is None else np.broadcast_to(np.asarray(anchor, float), jd.shape)
        if body == "moon" and center == "earth":
            if not self._has_earth:
                raise KeyError("earth/moon need emb, moon and EMRAT (a planets file)")
            p = self._moon_geo(jd, anchor)
        elif center in ("ssb", None):
            p = self._bary(body, jd, anchor)
        else:
            p = self._bary(body, jd, anchor) - self._bary(center, jd, anchor)
        if not np.isfinite(p).all():
            raise CorruptData(f"non-finite position for {body}")
        return p[:, 0] if scalar else p

    def state(self, body, jd, center="ssb", h=1e-3, anchor=None):
        """(position km, velocity km/day). The velocity is a centred difference
        evaluated within the same slices as `jd` (see module docstring)."""
        scalar = np.ndim(jd) == 0
        jd = np.atleast_1d(np.asarray(jd, dtype=float))
        anc = jd if anchor is None else anchor
        p = self.position(body, jd, center, anchor=anc)
        v = (self.position(body, jd + h, center, anchor=anc) -
             self.position(body, jd - h, center, anchor=anc)) / (2 * h)
        return (p[:, 0], v[:, 0]) if scalar else (p, v)
