# SPDX-License-Identifier: MIT
"""Equinoctial orbital elements (Broucke & Cefola 1972) <-> Cartesian state.

Elements: a [km], h = e sin(varpi), k = e cos(varpi),
          p = tan(i/2) sin(Omega), q = tan(i/2) cos(Omega), lam = mean longitude [rad]
Non-singular for circular and zero-inclination orbits. Arrays broadcast along
the last axis. mu in km^3/day^2."""
from __future__ import annotations

import numpy as np


def _fg(p, q):
    s = 1.0 / (1.0 + p * p + q * q)
    f = s * np.array([1 - p * p + q * q, 2 * p * q, -2 * p])
    g = s * np.array([2 * p * q, 1 + p * p - q * q, 2 * q])
    return f, g


def from_state(r, v, mu):
    rn = np.linalg.norm(r, axis=0)
    a = 1.0 / (2.0 / rn - (v * v).sum(0) / mu)
    w = np.cross(r.T, v.T).T
    w /= np.linalg.norm(w, axis=0)
    p = w[0] / (1 + w[2])
    q = -w[1] / (1 + w[2])
    f, g = _fg(p, q)
    e = np.cross(v.T, np.cross(r.T, v.T)).T / mu - r / rn
    k = (e * f).sum(0)
    h = (e * g).sum(0)
    X1 = (r * f).sum(0)
    Y1 = (r * g).sum(0)
    s = np.sqrt(1 - h * h - k * k)
    b = 1.0 / (1.0 + s)
    cosF = k + ((1 - k * k * b) * X1 - h * k * b * Y1) / (a * s)
    sinF = h + ((1 - h * h * b) * Y1 - h * k * b * X1) / (a * s)
    F = np.arctan2(sinF, cosF)
    lam = F + h * np.cos(F) - k * np.sin(F)
    return np.array([a, h, k, p, q, lam])


def to_position(el):
    """Position from elements. Requires a > 0 and e = sqrt(h^2+k^2) < 1
    (raises ValueError otherwise). lam is reduced mod 2 pi first, so large
    accumulated mean longitudes keep full precision in sin/cos."""
    a, h, k, p, q, lam = el
    e2 = h * h + k * k
    if not (np.all(np.isfinite(el)) and np.all(a > 0) and np.all(e2 < 1.0)):
        raise ValueError("elements describe no closed orbit (need a > 0, e < 1, finite)")
    lam = np.mod(lam, 2 * np.pi)
    F = lam.copy()
    for _ in range(12):  # Newton on lam = F - k sinF + h cosF
        sF, cF = np.sin(F), np.cos(F)
        F = F - (F - k * sF + h * cF - lam) / (1 - k * cF - h * sF)
    sF, cF = np.sin(F), np.cos(F)
    s = np.sqrt(1 - h * h - k * k)
    b = 1.0 / (1.0 + s)
    X1 = a * ((1 - h * h * b) * cF + h * k * b * sF - k)
    Y1 = a * ((1 - k * k * b) * sF + h * k * b * cF - h)
    f, g = _fg(p, q)
    return X1 * f + Y1 * g
