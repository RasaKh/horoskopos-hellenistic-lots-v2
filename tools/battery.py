"""Edge-case battery: every house system x engine, sidereal, polar, ancient, future, south."""
import warnings
warnings.filterwarnings("ignore")
from horoskopos import Subject
from horoskopos.subject import HOUSE_SYSTEMS
from horoskopos.crossval import compare

ASTEROIDS = {"Chiron", "Ceres", "Pallas", "Juno", "Vesta", "Pholus"}


def worst(rep, engine, skip_ast):
    vals = [(pt, r[engine]) for pt, r in rep.rows.items() if engine in r and not (skip_ast and pt in ASTEROIDS)]
    return max(vals, key=lambda x: x[1]) if vals else None


charts = {
    "istanbul-1990": dict(args=(1990, 7, 15, 10, 30), lat=41.0082, lon=28.9784, tz="Europe/Istanbul"),
    "sydney-1975": dict(args=(1975, 3, 2, 23, 5), lat=-33.8688, lon=151.2093, tz="Australia/Sydney"),
    "london-1650": dict(args=(1650, 3, 10, 6, 0), lat=51.5074, lon=-0.1278, tz="UTC"),
    "tabriz-2450": dict(args=(2450, 1, 1, 0, 0), lat=38.08, lon=46.29, tz="UTC"),
    "tromso-2000": dict(args=(2000, 12, 21, 12, 0), lat=69.6492, lon=18.9553, tz="Europe/Oslo"),
}

print("== default settings, all engines (arcsec, worst point; kerykeion excl. asteroids)")
for name, c in charts.items():
    try:
        s = Subject(*c["args"], lat=c["lat"], lon=c["lon"], tz=c["tz"])
        r = compare(s)
        cells = []
        for e in ("kerykeion", "stellium", "immanuel"):
            w = worst(r, e, e == "kerykeion")
            cells.append(f"{e[:4]}={w[1]:.3f}({w[0]})" if w else f"{e[:4]}=skip")
        print(f"{name:14}", *cells, r.skipped or "")
    except Exception as ex:
        print(f"{name:14} ERROR {type(ex).__name__}: {str(ex)[:150]}")

print("\n== every house system (istanbul + tromso), worst cusp per engine")
for name in ("istanbul-1990", "tromso-2000"):
    c = charts[name]
    for hs in HOUSE_SYSTEMS:
        if hs == "G":
            continue
        cells = []
        try:
            s = Subject(*c["args"], lat=c["lat"], lon=c["lon"], tz=c["tz"], house_system=hs)
            s.houses()
        except Exception as ex:
            print(f"{name:14} {hs} core ERROR {str(ex)[:80]}")
            continue
        r = compare(s)
        for e in ("kerykeion", "stellium", "immanuel"):
            vals = [v[e] for pt, v in r.rows.items() if pt.startswith("cusp") and e in v]
            cells.append(f"{e[:4]}={max(vals):9.3f}" if vals else f"{e[:4]}={'n/a':>9}")
        print(f"{name:14} {hs} {HOUSE_SYSTEMS[hs][:24]:24}", *cells)

print("\n== sidereal (istanbul), core vs kerykeion vs stellium")
for ay in ("LAHIRI", "FAGAN_BRADLEY", "RAMAN", "KRISHNAMURTI"):
    c = charts["istanbul-1990"]
    s = Subject(*c["args"], lat=c["lat"], lon=c["lon"], tz=c["tz"], zodiac="sidereal", ayanamsa=ay)
    r = compare(s)
    cells = []
    for e in ("kerykeion", "stellium"):
        w = worst(r, e, e == "kerykeion")
        cells.append(f"{e[:4]}={w[1]:.3f}({w[0]})" if w else f"{e[:4]}=skip")
    print(f"{ay:14} sun={s.positions()['Sun'].lon:.4f}", *cells, list(r.skipped))

print("\n== perspectives / node / lilith variants")
for kw in (dict(perspective="heliocentric"), dict(perspective="topocentric"), dict(node="mean"),
           dict(lilith="true"), dict(house_system="Sun on first")):
    c = charts["istanbul-1990"]
    try:
        s = Subject(*c["args"], lat=c["lat"], lon=c["lon"], tz=c["tz"], **kw)
        r = compare(s)
        cells = []
        for e in ("kerykeion", "stellium", "immanuel"):
            w = worst(r, e, e == "kerykeion")
            cells.append(f"{e[:4]}={w[1]:.3f}({w[0]})" if w else f"{e[:4]}=skip")
        print(f"{str(kw):34}", *cells)
    except Exception as ex:
        print(f"{str(kw):34} ERROR {type(ex).__name__}: {str(ex)[:150]}")

print("\n== house placement agreement (all charts x every system)")
tot = 0
for name, c in charts.items():
    for hs in HOUSE_SYSTEMS:
        if hs == "G":
            continue
        try:
            s = Subject(*c["args"], lat=c["lat"], lon=c["lon"], tz=c["tz"], house_system=hs)
            s.houses()
        except Exception:
            continue
        r = compare(s)
        tot += 1
        for m in r.house_mismatches:
            print(f"{name:14} {hs}", m)
        for e, why in r.skipped.items():
            if "outside ephemeris range" not in why and "unsupported" not in why:
                print(f"{name:14} {hs} {e} SKIPPED: {why[:110]}")
print("checked", tot, "chart/system combos")
