"""Regression suite: the core agrees with every vendored engine, and the merge-level fixes hold."""

import warnings

import pytest

from horoskopos import Subject
from horoskopos._swe import classic, fork
from horoskopos.capabilities import CAPABILITIES
from horoskopos.crossval import compare
from horoskopos.subject import HOUSE_SYSTEMS, PolarHousesError

warnings.filterwarnings("ignore")

ASTEROIDS = {"Chiron", "Ceres", "Pallas", "Juno", "Vesta", "Pholus"}
# Planets/angles/cusps: kerykeion's default engine (libephemeris, DE440) agrees with Swiss
# Ephemeris to < 1". Its *asteroids* are NOT comparable offline: without JPL SPK files it
# falls back to osculating elements + secular terms, measured up to 4185" (Juno, 2075),
# 2039" (Pallas), 1921" (Ceres) over 1850-2150. The core uses Swiss Ephemeris' integrated
# asteroid files, so those rows are excluded here and documented in README.
TOL = {"kerykeion": 1.0, "stellium": 0.01, "immanuel": 0.01}

CHARTS = {
    "istanbul-1990": dict(args=(1990, 7, 15, 10, 30), lat=41.0082, lon=28.9784, tz="Europe/Istanbul"),
    "sydney-1975": dict(args=(1975, 3, 2, 23, 5), lat=-33.8688, lon=151.2093, tz="Australia/Sydney"),
    "london-1650": dict(args=(1650, 3, 10, 6, 0), lat=51.5074, lon=-0.1278, tz="UTC"),
    "tabriz-2450": dict(args=(2450, 1, 1, 0, 0), lat=38.08, lon=46.29, tz="UTC"),
    "tromso-2000": dict(args=(2000, 12, 21, 12, 0), lat=69.6492, lon=18.9553, tz="Europe/Oslo"),
}


def subj(name, **kw):
    c = CHARTS[name]
    return Subject(*c["args"], lat=c["lat"], lon=c["lon"], tz=c["tz"], **kw)


def check(rep):
    compared = {e for row in rep.rows.values() for e in row}
    for eng in ("kerykeion", "stellium", "immanuel"):
        assert eng in compared or eng in rep.skipped, f"{eng} neither compared nor skipped"
        if eng in compared:
            assert sum(eng in row for row in rep.rows.values()) >= 10, f"{eng}: too few points compared"
    for pt, row in rep.rows.items():
        for eng, arcsec in row.items():  # noqa: B007
            if eng == "kerykeion" and pt in ASTEROIDS:
                continue
            assert arcsec <= TOL[eng], f"{pt} {eng}: {arcsec:.3f}\" > {TOL[eng]}\""
    assert not rep.house_mismatches, rep.house_mismatches
    for eng, why in rep.skipped.items():
        assert "unsupported" in why or "outside ephemeris range" in why, f"{eng}: {why}"


# ------------------------------------------------------------------ bindings
def test_dialects_share_one_library():
    jd = classic.julday(2000, 1, 1, 12)
    c12, a1 = classic.houses(jd, 41.0, 29.0, b"P")
    c13, a2 = fork.houses(jd, 41.0, 29.0, b"P")
    assert len(c12) == 12 and len(c13) == 13 and c13[0] == 0.0
    assert tuple(c13[1:]) == tuple(c12) and a1 == a2
    assert len(classic.calc_ut(jd, 0)) == 2 and len(fork.calc_ut(jd, 0)) == 3


def test_capability_registry_resolves():
    for cap in CAPABILITIES:
        for engine in cap.impls:
            cap.resolve(engine)


# ------------------------------------------------------------------ cross-validation
@pytest.mark.parametrize("name", list(CHARTS))
def test_default_settings_agree(name):
    try:
        check(compare(subj(name)))
    except PolarHousesError:
        check(compare(subj(name, polar_fallback="O")))


@pytest.mark.parametrize("hs", [h for h in HOUSE_SYSTEMS if h != "G"])
@pytest.mark.parametrize("name", ["istanbul-1990", "tromso-2000", "sydney-1975"])
def test_every_house_system(name, hs):
    s = subj(name, house_system=hs)
    try:
        s.houses()
    except PolarHousesError:
        pytest.skip("undefined at this latitude/moment")
    check(compare(s))


@pytest.mark.parametrize("ayanamsa", ["LAHIRI", "FAGAN_BRADLEY", "RAMAN", "KRISHNAMURTI"])
def test_sidereal(ayanamsa):
    check(compare(subj("istanbul-1990", zodiac="sidereal", ayanamsa=ayanamsa)))


@pytest.mark.parametrize("kw", [dict(perspective="heliocentric"), dict(perspective="topocentric"),
                                dict(node="mean"), dict(lilith="true"), dict(house_system="Sun on first")])
def test_setting_variants(kw):
    check(compare(subj("istanbul-1990", **kw)))


# ------------------------------------------------------------------ merge-level fixes
def test_polar_reversed_houses_agree():
    """Unpatched stellium puts every planet in house 1 here; unpatched immanuel raises KeyError."""
    s = subj("tromso-2000", house_system="C")
    assert s.houses_reversed()
    rep = compare(s)
    assert not rep.skipped and not rep.house_mismatches
    assert s.house_placements()["Sun"] == 5


def test_polar_error_is_explicit():
    with pytest.raises(PolarHousesError):
        subj("tromso-2000").houses()
    s = subj("tromso-2000", polar_fallback="O")
    assert len(s.houses()) == 12 and s.house_system_used == "O"


def test_immanuel_follows_lilith_setting():
    """immanuel defaults to true Lilith; the merged library makes it follow Settings."""
    mean = subj("istanbul-1990").immanuel
    names = {o.name for o in mean.objects.values()}
    assert "Lilith" in names and "True Lilith" not in names


def test_wide_date_range_on_core():
    for name in ("london-1650", "tabriz-2450"):
        assert len(subj(name).positions()) >= 14
