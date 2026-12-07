"""One Swiss Ephemeris core, two dialects.

The C library ships under two incompatible Python bindings that install the
same ``swisseph`` module:

* ``pyswisseph`` ("classic") - ``houses*`` return 12 cusps (36 Gauquelin
  sectors); ``calc_ut``/``calc`` return ``(xx, flags)``.
* ``pysweph`` ("fork") - cusp tuples are padded with a dummy ``0.0`` at index 0
  (13 / 37); ``calc_ut``/``calc`` return ``(xx, flags, serr)``.

Stellium (and Kerykeion's optional swisseph backend) were written against the
classic dialect, Immanuel against the fork. Whichever binding is installed,
this module exposes both dialects over the *same* loaded C library, so every
vendored engine sees exactly the shape it was written for.

It also owns the process-global ephemeris path: one directory of JPL-DE441
based ``.se1`` files plus the fixed-star catalogue, shared by every engine.
Calls to ``set_ephe_path`` from vendored code are redirected here so no engine
can silently swap another engine's data files.
"""

from __future__ import annotations

import os
import threading
import types
from pathlib import Path

import swisseph as _raw

EPHE_DIR = Path(os.environ.get("HOROSKOPOS_EPHE_PATH", Path(__file__).parent / "ephe")).resolve()
os.environ.setdefault("KERYKEION_EPHE_PATH", str(EPHE_DIR))  # kerykeion's optional swisseph backend

# Serialises calls that touch libswe global state (sidereal mode, topocentric
# observer, ephemeris path). Re-entrant so nested vendored calls are safe.
LOCK = threading.RLock()

_HOUSE_FUNCS = ("houses", "houses_ex", "houses_ex2", "houses_armc", "houses_armc_ex2")
_CALC_FUNCS = ("calc_ut", "calc", "calc_pctr")


def _probe() -> tuple[bool, bool]:
    cusps = _raw.houses(2451545.0, 0.0, 0.0, b"E")[0]
    calc = _raw.calc_ut(2451545.0, 0)
    return len(cusps) == 13, len(calc) == 3


NATIVE_PADDED, NATIVE_SERR = _probe()
NATIVE_DIALECT = "fork" if NATIVE_PADDED else "classic"


def _strip(t):
    return tuple(t[1:])


def _pad(t):
    return (0.0, *t)


def _make_view(name: str, padded: bool, serr: bool) -> types.ModuleType:
    view = types.ModuleType(f"horoskopos._swe.{name}")
    view.__dict__.update({k: v for k, v in vars(_raw).items() if not k.startswith("__")})

    for fname in _HOUSE_FUNCS:
        fn = getattr(_raw, fname, None)
        if fn is None:
            continue
        if padded == NATIVE_PADDED:
            continue

        def wrapped(*a, _fn=fn, **kw):
            res = _fn(*a, **kw)
            # cusp tuples sit at even indices: (cusps, ascmc[, cusp_speeds, ascmc_speeds])
            fix = _pad if padded else _strip
            return tuple(fix(x) if i % 2 == 0 else x for i, x in enumerate(res))

        wrapped.__name__ = fname
        setattr(view, fname, wrapped)

    for fname in _CALC_FUNCS:
        fn = getattr(_raw, fname, None)
        if fn is None or serr == NATIVE_SERR:
            continue

        def wrapped(*a, _fn=fn, **kw):
            res = _fn(*a, **kw)
            return (*res, "") if serr else tuple(res[:2])

        wrapped.__name__ = fname
        setattr(view, fname, wrapped)

    def set_ephe_path(_path=None):  # vendored engines may not pick the data dir
        with LOCK:
            _raw.set_ephe_path(str(EPHE_DIR) + os.sep)

    view.set_ephe_path = set_ephe_path
    view.DIALECT = name
    return view


classic = _make_view("classic", padded=False, serr=False)
fork = _make_view("fork", padded=True, serr=True)

with LOCK:
    _raw.set_ephe_path(str(EPHE_DIR) + os.sep)

__all__ = ["classic", "fork", "LOCK", "EPHE_DIR", "NATIVE_DIALECT"]
