"""horoskopos - every capability of Kerykeion, Stellium and Immanuel on one ephemeris core.

Quick start::

    from horoskopos import Subject
    s = Subject(1990, 7, 15, 10, 30, lat=41.0082, lon=28.9784, tz="Europe/Istanbul")
    s.positions()          # canonical positions (one engine, explicit conventions)
    s.kerykeion            # native Kerykeion AstrologicalSubject
    s.stellium             # native Stellium CalculatedChart
    s.immanuel             # native Immanuel Natal chart
    horoskopos.capabilities()   # every feature, which engine implements it, which is canonical

The three engines are importable directly too:

    from horoskopos import kerykeion, stellium, immanuel
"""

from horoskopos import _swe  # noqa: F401  (sets the shared ephemeris path first)
from horoskopos._vendor import VERSIONS
from horoskopos.subject import Subject
from horoskopos.capabilities import capabilities, CAPABILITIES

__version__ = "0.1.0"


def __getattr__(name):
    # lazy: importing all three engines costs ~1-2 s
    if name in ("kerykeion", "stellium", "immanuel"):
        import importlib

        mod = importlib.import_module(f"horoskopos._vendor.{name}")
        globals()[name] = mod
        return mod
    raise AttributeError(name)


__all__ = ["Subject", "capabilities", "CAPABILITIES", "VERSIONS", "kerykeion", "stellium", "immanuel"]
