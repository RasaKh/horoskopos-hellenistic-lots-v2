"""Cross-validate the core against every vendored engine for one Subject.

    from horoskopos import Subject
    from horoskopos.crossval import compare
    print(compare(Subject(...)).table())
"""

from __future__ import annotations

from dataclasses import dataclass, field

from horoskopos.subject import Subject, Unsupported

_ORD = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth",
        "tenth", "eleventh", "twelfth")


def _arcsec(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180) * 3600


def _names(s: Subject) -> dict[str, dict[str, str]]:
    st = s.settings
    tn = st.node == "true"
    lil = st.lilith
    return {
        "North Node": {"kerykeion": f"{'true' if tn else 'mean'}_north_lunar_node",
                       "stellium": "True Node" if tn else "Mean Node",
                       "immanuel": "True North Node" if tn else "North Node"},
        "South Node": {"kerykeion": f"{'true' if tn else 'mean'}_south_lunar_node",
                       "stellium": "South Node" if tn else None,
                       "immanuel": "True South Node" if tn else "South Node"},
        "Lilith": {"kerykeion": f"{lil}_lilith",
                   "stellium": "Mean Apogee" if lil == "mean" else None,
                   "immanuel": {"mean": "Lilith", "true": "True Lilith", "interpolated": "Interpolated Lilith"}[lil]},
        "ASC": {"kerykeion": "ascendant", "stellium": "ASC", "immanuel": "Asc"},
        "MC": {"kerykeion": "medium_coeli", "stellium": "MC", "immanuel": "MC"},
        "Vertex": {"kerykeion": "vertex", "stellium": "Vertex", "immanuel": "Vertex"},
    }


def _engine_lons(s: Subject, engine: str, names):
    obj = getattr(s, engine)  # may raise Unsupported
    out = {}
    for core_name in names:
        alias = _names(s).get(core_name, {}).get(engine, core_name)
        if alias is None:
            continue
        try:
            if engine == "kerykeion":
                p = getattr(obj, alias.lower().replace(" ", "_"), None)
                v = p.abs_pos if p is not None else None
            elif engine == "stellium":
                p = obj.get_object(alias)
                v = p.longitude if p is not None else None
            else:
                p = next((o for o in obj.objects.values() if o.name == alias), None)
                v = p.longitude.raw if p is not None else None
        except Exception:
            v = None
        if v is not None:
            out[core_name] = v
    houses = {}
    for core_name in out:
        alias = _names(s).get(core_name, {}).get(engine, core_name)
        try:
            if engine == "kerykeion":
                h = getattr(obj, alias.lower().replace(" ", "_")).house
                houses[core_name] = _ORD.index(h.split("_")[0].lower()) + 1 if h else None
            elif engine == "stellium":
                houses[core_name] = obj.get_house(alias)
            else:
                o = next(o for o in obj.objects.values() if o.name == alias)
                houses[core_name] = o.house.number if getattr(o, "house", None) else None
        except Exception:
            pass
    try:
        if engine == "kerykeion":
            cusps = [getattr(obj, f"{o}_house").abs_pos for o in _ORD]
        elif engine == "stellium":
            cusps = list(obj.get_houses().cusps)
        else:
            cusps = [h.longitude.raw for h in obj.houses.values()]
    except Exception:  # e.g. heliocentric charts have no houses
        cusps, houses = None, {}
    return out, cusps, houses


@dataclass
class Report:
    subject: Subject
    rows: dict = field(default_factory=dict)      # point -> {engine: arcsec}
    skipped: dict = field(default_factory=dict)   # engine -> reason
    house_mismatches: list = field(default_factory=list)  # (point, engine, engine_house, core_house)

    def worst(self) -> float:
        vals = [v for r in self.rows.values() for v in r.values()]
        return max(vals) if vals else 0.0

    def table(self) -> str:
        engines = ("kerykeion", "stellium", "immanuel")
        lines = [f"{'point':12}" + "".join(f"{e:>11}" for e in engines) + "   (arcsec vs core)"]
        for pt, r in self.rows.items():
            lines.append(f"{pt:12}" + "".join(f"{r[e]:11.3f}" if e in r else f"{'-':>11}" for e in engines))
        for pt, e, eh, ch in self.house_mismatches:
            lines.append(f"[house mismatch: {pt} {e}={eh} core={ch}]")
        for e, why in self.skipped.items():
            lines.append(f"[{e} skipped: {why}]")
        return "\n".join(lines)


def compare(s: Subject, engines=("kerykeion", "stellium", "immanuel")) -> Report:
    core = {n: p.lon for n, p in s.positions().items()}
    core.update({k: v for k, v in s.angles().items() if k in ("ASC", "MC", "Vertex")})
    core_cusps = s.houses()
    core_houses = {n: s.house_of(v) for n, v in core.items()} if len(core_cusps) == 12 else {}
    rep = Report(s)
    for e in engines:
        try:
            lons, cusps, houses = _engine_lons(s, e, core)
        except Unsupported as ex:
            rep.skipped[e] = f"unsupported: {ex}"
            continue
        except Exception as ex:  # engine-side failure (range limits, upstream bugs) is a finding, not a crash
            rep.skipped[e] = f"engine error: {type(ex).__name__}: {str(ex)[:160]}"
            continue
        for n, v in lons.items():
            rep.rows.setdefault(n, {})[e] = _arcsec(v, core[n])
        for n, h in houses.items():
            if h is not None and n in core_houses and h != core_houses[n]:
                rep.house_mismatches.append((n, e, h, core_houses[n]))
        if cusps is not None and len(core_cusps) == 12:
            for idx, (a, b) in enumerate(zip(core_cusps, cusps), 1):
                rep.rows.setdefault(f"cusp {idx}", {})[e] = _arcsec(a, b)
    return rep
