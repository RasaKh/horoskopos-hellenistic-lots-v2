"""Apparent longitudes vs Swiss Ephemeris (only if pyswisseph/pysweph and its
data files are available; Swiss is an external reference, not a dependency)."""
import os

import numpy as np
import pytest

from horoskopos_core import Ephemeris
from horoskopos_core.apparent import apparent, longitude_speed

HEPH = os.environ.get("HEPH_DIST", "dist")
SWE_PATH = os.environ.get("SWE_PATH", "/home/claude/horoskopos/src/horoskopos/ephe")
swe = pytest.importorskip("swisseph")
need = pytest.mark.skipif(not (os.path.isdir(HEPH) and os.path.isdir(SWE_PATH)), reason="data not present")
BODIES = {"sun": 0, "moon": 1, "mercury": 2, "venus": 3, "mars": 4, "jupiter": 5,
          "saturn": 6, "uranus": 7, "neptune": 8, "pluto": 9}


def _swiss(t, sid):
    swe.set_ephe_path(SWE_PATH)
    return swe.calc(t, sid, swe.FLG_SWIEPH | swe.FLG_SPEED)[0]


@need
@pytest.mark.parametrize("body", BODIES)
def test_longitude_matches_swiss_modern(body):
    eph = Ephemeris(HEPH)
    tt = np.random.default_rng(1).uniform(2378496.5, 2524593.5, 300)  # 1800-2200
    a = apparent(eph, body, tt, precession="swiss")
    sun = apparent(eph, "sun", tt, precession="swiss")
    s = np.array([_swiss(t, BODIES[body]) for t in tt])
    dl = np.abs((a.lon - s[:, 0] + 180) % 360 - 180) * 3600
    elong = np.degrees(np.arccos(np.cos(np.radians(a.lat)) * np.cos(np.radians(a.lon - sun.lon))))
    ok = elong > 0.3 if body != "sun" else np.ones_like(dl, bool)  # behind-the-Sun cases differ
    assert dl[ok].max() < 0.02
    assert np.abs(a.lat - s[:, 1])[ok].max() * 3600 < 0.02


@need
def test_speed_matches_swiss():
    eph = Ephemeris(HEPH)
    for body, sid in BODIES.items():
        sp = longitude_speed(eph, body, 2460000.5, precession="swiss")
        # Moon: Swiss's speed differs by ~1e-4 deg/day at any step size (0.4"/day)
        assert abs(sp - _swiss(2460000.5, sid)[3]) < (2e-4 if body == "moon" else 2e-5), body
