"""Modular file set: coverage, routing across tile boundaries, accuracy vs
DE441. Uses dist/ (built by tools/tiles.py); skipped if absent."""
import os
import sys

import numpy as np
import pytest

from horoskopos_core import Ephemeris, OutOfRange

DIST = os.environ.get("HEPH_DIST", os.path.join(os.path.dirname(__file__), "..", "dist"))
JPL = "/home/claude/jpl"
need = pytest.mark.skipif(not os.path.isdir(DIST), reason="dist/ not built")
need_jpl = pytest.mark.skipif(not os.path.exists(f"{JPL}/de441_part-2.bsp"), reason="DE441 not present")


def _ang(u, v):
    return np.degrees(np.arctan2(np.linalg.norm(np.cross(u.T, v.T), axis=1), (u * v).sum(0))) * 3600


@need
def test_lite_alone():
    eph = Ephemeris(os.path.join(DIST, "planets-lite_1500_2500.heph"))
    assert eph.position("mars", 2451545.0).shape == (3,)
    with pytest.raises(OutOfRange):
        eph.position("mars", 2268923.5 - 10)  # before 1500


@need
def test_tiles_are_continuous_across_boundaries():
    eph = Ephemeris(DIST)
    for y in (-5000, 0, 1000, 3000, 9000):
        jd = 1721059.5 + y * 365.2425  # approx 1 Jan of year y
        jd = float(round(jd - 0.5) + 0.5)
        t = jd + np.linspace(-2, 2, 401)
        for body in ("moon", "mercury", "sun", "ceres"):
            if not any(a <= t[0] and t[-1] <= b for a, b in eph.coverage(body)):
                continue
            p = eph.position(body, t, center="earth" if body != "earth" else "ssb")
            d2 = np.linalg.norm(p[:, 2:] - 2 * p[:, 1:-1] + p[:, :-2], axis=0)
            # second differences are smooth; a tile mismatch would show as a spike
            assert d2.max() < 5 * np.median(d2) + 1e-3, (body, y)


@need
@need_jpl
@pytest.mark.parametrize("body,naif", [("sun", 10), ("mercury", 1), ("venus", 2), ("mars", 4),
                                       ("jupiter", 5), ("saturn", 6), ("uranus", 7),
                                       ("neptune", 8), ("pluto", 9), ("moon", None)])
def test_geocentric_within_0_001_arcsec(body, naif):
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
    from de441_truth import Truth
    eph = Ephemeris(DIST)
    tr = Truth(f"{JPL}/de441_part-1.bsp", f"{JPL}/de441_part-2.bsp")
    lo, hi = eph.span
    t = np.random.default_rng(11).uniform(lo, hi, 20000)
    if naif is None:
        ref, got = tr.moon_geo(t), eph.position("moon", t, center="earth")
    else:
        ref, got = tr.ssb(naif, t) - tr.earth(t), eph.position(body, t, center="earth")
    assert _ang(ref, got).max() < 0.001


@need
def test_extras_coverage():
    eph = Ephemeris(DIST)
    assert "ceres" in eph.bodies and "chiron" in eph.bodies
    yr = lambda jd: 2000 + (jd - 2451545.0) / 365.2425  # noqa: E731
    (a, b), = eph.coverage("chiron")          # chaos-limited: about 674 .. 4802
    assert 660 < yr(a) < 690 and 4790 < yr(b) < 4810
    (a, b), = eph.coverage("pholus")          # about -3514 .. 6074
    assert -3530 < yr(a) < -3500 and 6060 < yr(b) < 6080
    # Chiron is absent from tiles beyond its limit, Pholus is still served there
    eph.position("pholus", 2451545.0 - 4000 * 365.25)
    with pytest.raises(OutOfRange):
        eph.position("chiron", 2451545.0 - 4000 * 365.25)
