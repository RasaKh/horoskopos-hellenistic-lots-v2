# SPDX-License-Identifier: MIT
"""Apparent geocentric positions (what astrology uses), built on ERFA (BSD).

Pipeline for a body at Terrestrial Time `tt` (Julian date):
  1. TT -> TDB (ERFA dtdb, geocentre)
  2. light-time: body at t - tau, Earth at t, iterated
  3. gravitational light deflection by the Sun (ERFA ld) - not for the Sun itself
  4. annual aberration (ERFA ab, relativistic) from Earth's barycentric velocity
  5. frame bias + precession + nutation to the true equator/equinox of date
  6. rotation by the true obliquity -> ecliptic longitude/latitude of date

Precession / obliquity models (`precession=`):
  "vondrak"  (default) Vondrak et al. 2011 long-term precession with the mean
             obliquity of the *same* model (angle between its equator and
             ecliptic poles). Self-consistent over +-200,000 years, so it is
             the right choice for every tile (DE441 spans -13200..17191).
  "swiss"    Vondrak precession with the IAU 2006 polynomial obliquity. This is
             what Swiss Ephemeris output matches (to ~0.005" in longitude over
             1200-4800). Outside about 0..5000 the polynomial obliquity drifts
             away from the true one (by ~1 deg near the DE441 limits): use only
             for Swiss-compatibility in historical/near-future dates.
  "iau2006"  IAU 2006 precession and obliquity: best near J2000, degrades over
             millennia.
Nutation: IAU 2000A ("2000a", default) or 2000B ("2000b"). Both series carry
small time-dependent terms fitted to modern data; over +-15,000 years they
are extrapolations (a few arcseconds), far below anything astrological.
"""
from __future__ import annotations

from dataclasses import dataclass

import erfa
import numpy as np

DJM0 = 2400000.5
PRECESSION_MODELS = ("vondrak", "swiss", "iau2006")


@dataclass
class Apparent:
    lon: np.ndarray       # degrees, ecliptic of date (true equinox)
    lat: np.ndarray       # degrees
    dist: np.ndarray      # AU (light-time corrected geometric distance)
    ra: np.ndarray        # degrees, true equator of date
    dec: np.ndarray       # degrees


def _unit(v):
    return v / np.linalg.norm(v, axis=0)


def tt_to_tdb(tt):
    tt = np.atleast_1d(np.asarray(tt, float))
    return tt + erfa.dtdb(DJM0, tt - DJM0, 0.0, 0.0, 0.0, 0.0) / 86400.0


def vondrak_obliquity(tt):
    """Mean obliquity of date (rad) from the Vondrak 2011 long-term model:
    the angle between its mean equator pole and ecliptic pole."""
    epj = erfa.epj(DJM0, np.atleast_1d(np.asarray(tt, float)) - DJM0)
    pe, pc = erfa.ltpequ(epj), erfa.ltpecl(epj)
    return np.arctan2(np.linalg.norm(np.cross(pe, pc), axis=-1), np.einsum("ni,ni->n", pe, pc))


def npb_matrix(tt, precession="vondrak", nutation="2000a"):
    """GCRS -> true equator & equinox of date, plus true obliquity (rad).
    Returns (R [N,3,3], eps [N])."""
    tt = np.atleast_1d(np.asarray(tt, float))
    d1, d2 = DJM0, tt - DJM0
    if nutation == "2000a":
        dpsi, deps = erfa.nut06a(d1, d2)
    elif nutation == "2000b":
        dpsi, deps = erfa.nut00b(d1, d2)
    else:
        raise ValueError(f"nutation must be '2000a' or '2000b', not {nutation!r}")
    if precession == "iau2006":
        gamb, phib, psib, epsa = erfa.pfw06(d1, d2)
        R = erfa.fw2m(gamb, phib, psib + dpsi, epsa + deps)
    elif precession in ("vondrak", "swiss"):
        P = erfa.ltpb(erfa.epj(d1, d2))           # GCRS -> mean equator/equinox of date (with bias)
        epsa = vondrak_obliquity(tt) if precession == "vondrak" else erfa.obl06(d1, d2)
        R = erfa.numat(epsa, dpsi, deps) @ P
    else:
        raise ValueError(f"precession must be one of {PRECESSION_MODELS}, not {precession!r}")
    return R, epsa + deps


def apparent(eph, body, tt, precession="vondrak", nutation="2000a", deflection=True,
             aberration=True, light_time=True, _shift=0.0):
    """Apparent geocentric position of `body` at TT Julian date(s).
    `_shift` (internal): evaluate every ephemeris quantity with the slices
    that cover (its time - _shift); used by longitude_speed()."""
    if body == "earth":
        raise ValueError("geocentric position of the Earth is undefined")
    scalar = np.ndim(tt) == 0
    tt = np.atleast_1d(np.asarray(tt, float))
    tdb = tt_to_tdb(tt)
    c = eph.clight * 86400.0                     # km/day
    au = eph.au

    def pos(b, t):
        return eph.position(b, t, anchor=t - _shift)

    E, Ev = eph.state("earth", tdb, anchor=tdb - _shift)
    S = pos("sun", tdb)
    P = pos(body, tdb)
    tau = np.zeros_like(tdb)
    if light_time:
        tau = np.linalg.norm(P - E, axis=0) / c
        for _ in range(3):
            P = pos(body, tdb - tau)
            tau = np.linalg.norm(P - E, axis=0) / c
    p = P - E
    dist = np.linalg.norm(p, axis=0)
    u = p / dist
    if deflection and body != "sun":
        Sd = pos("sun", tdb - tau)
        q = _unit(P - Sd)
        e = E - S
        em = np.linalg.norm(e, axis=0) / au
        # ERFA ldsun-style limiter for bodies behind the solar disk
        u = erfa.ld(1.0, u.T, q.T, (e / (em * au)).T, em, 1e-6 / np.maximum(em * em, 1.0)).T
    if aberration:
        v = Ev / c                               # in units of c
        s = np.linalg.norm(E - S, axis=0) / au
        bm1 = np.sqrt(1 - (v * v).sum(0))
        u = erfa.ab(u.T, v.T, s, bm1).T
    R, eps = npb_matrix(tt, precession, nutation)
    w = np.einsum("nij,jn->in", R, u)
    ra = np.degrees(np.arctan2(w[1], w[0])) % 360
    dec = np.degrees(np.arcsin(np.clip(w[2], -1, 1)))
    ce, se = np.cos(eps), np.sin(eps)
    x, y, z = w[0], ce * w[1] + se * w[2], -se * w[1] + ce * w[2]
    lon = np.degrees(np.arctan2(y, x)) % 360
    lat = np.degrees(np.arcsin(np.clip(z, -1, 1)))
    if scalar:
        return Apparent(*(a[0] for a in (lon, lat, dist / au, ra, dec)))
    return Apparent(lon, lat, dist / au, ra, dec)


def longitude_speed(eph, body, tt, h=0.005, **kw):
    """d(lon)/dt in degrees/day by centred difference. Both evaluations use
    the slices covering `tt`, so the result is smooth across slice and tile
    boundaries and works up to the very edge of coverage."""
    tt = np.asarray(tt, float)
    a = apparent(eph, body, tt - h, _shift=-h, **kw).lon
    b = apparent(eph, body, tt + h, _shift=+h, **kw).lon
    return ((b - a + 180) % 360 - 180) / (2 * h)
