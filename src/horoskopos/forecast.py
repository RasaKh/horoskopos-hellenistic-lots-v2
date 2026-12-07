"""forecast(): every timing technique merged into one ranked, dated timeline.

    from horoskopos import Subject
    from horoskopos.forecast import forecast
    fc = forecast(Subject(...), "2026-09-05", "2027-09-05", location=(41.01, 28.98))
    print(fc.to_markdown())          # events + top clusters
    fc.events / fc.clusters()        # structured

Techniques (each event names its technique and the rule used):
  transits      slow planets (+ optional Mars) exact to natal points, every pass,
                retrograde state, whether the aspect also holds by sign
  stations      retrograde/direct stations, flagged when on a natal point
  ingresses     slow planets changing sign = entering a natal whole-sign house
  eclipses      solar/lunar eclipses, natal points within 3 deg (conj/opp) or 1.5 (square)
  profections   annual (and optional monthly) whole-sign profections, lord of year
  firdaria      major/sub period changes (Abu Ma'shar, via stellium)
  releasing     zodiacal releasing from Fortune and Spirit, L1-L3, peaks & loosing of bond
  returns       solar returns (and optional lunar returns) cast for ``location``
  progressions  secondary progressed Moon sign changes and aspects to natal points,
                progressed Sun sign change
  solar_arc     solar-arc directed points conjunct/square/opposite natal angles & lights
  lunations     new and full moons with natal contacts, house axis, lunation chart at
                ``location`` and time-lord links (horoskopos.lunations; eclipses stay
                under "eclipses")

Scores are heuristics (documented in SCORING) meant to rank, not to measure.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import asdict, dataclass, field

from horoskopos._swe import LOCK, classic as swe
from horoskopos.subject import Subject
from horoskopos.traditional import (DOMICILE, OUTER, SIGNS, TRAD, Traditional, sep, sign_of)

MOVERS = {"Jupiter": swe.JUPITER, "Saturn": swe.SATURN, "Uranus": swe.URANUS,
          "Neptune": swe.NEPTUNE, "Pluto": swe.PLUTO, "North Node": swe.TRUE_NODE}
FAST = {"Mars": swe.MARS, "Sun": swe.SUN, "Venus": swe.VENUS, "Mercury": swe.MERCURY}
ASPECTS = {0: "conjunction", 60: "sextile", 90: "square", 120: "trine", 180: "opposition"}

SCORING = {
    "mover": {"Pluto": 5, "Neptune": 5, "Uranus": 5, "Saturn": 4, "Jupiter": 3, "North Node": 2,
              "Mars": 1, "Sun": 0.7, "Venus": 0.5, "Mercury": 0.5},
    "target": {"Sun": 3, "Moon": 3, "ASC": 3, "MC": 3, "Mercury": 2, "Venus": 2, "Mars": 2,
               "Jupiter": 2, "Saturn": 2, "Fortune": 1.5, "Spirit": 1.5, "Uranus": 1, "Neptune": 1,
               "Pluto": 1, "North Node": 1},
    "aspect": {"conjunction": 1.0, "opposition": 0.9, "square": 0.9, "trine": 0.6, "sextile": 0.4},
    "bonus": {"asc_ruler": 1.0, "lord_of_year": 1.5, "sect_light": 0.5, "time_lord_multiplier": 1.25},
    "fixed": {"eclipse_hit": 8, "eclipse": 2, "profection_year": 6, "profection_month": 1,
              "firdaria_major": 9, "firdaria_sub": 5, "zr_l1": 9, "zr_l2": 6, "zr_l3": 3,
              "zr_peak_bonus": 3, "zr_loosing_bonus": 3, "solar_return": 6, "lunar_return": 1,
              "prog_moon_sign": 4, "prog_moon_aspect": 3, "prog_sun_sign": 7, "solar_arc": 7,
              "station_on_point": 4, "ingress": 2},
}


@dataclass
class Event:
    date: str
    kind: str
    title: str
    score: float
    detail: dict = field(default_factory=dict)
    why: list = field(default_factory=list)

    @property
    def day(self) -> dt.date:
        return dt.date.fromisoformat(self.date[:10])


def _jd(d) -> float:
    if isinstance(d, str):
        d = dt.datetime.fromisoformat(d)
    if isinstance(d, dt.date) and not isinstance(d, dt.datetime):
        d = dt.datetime(d.year, d.month, d.day)
    if d.tzinfo is not None:
        d = d.astimezone(dt.timezone.utc)
    return swe.julday(d.year, d.month, d.day, d.hour + d.minute / 60 + d.second / 3600)


def _date(jd: float) -> str:
    y, m, d, h = swe.revjul(jd)
    hh = int(h)
    mm = int(round((h - hh) * 60))
    if mm == 60:
        hh, mm = hh + 1, 0
    return f"{y:04d}-{m:02d}-{d:02d}T{min(hh, 23):02d}:{mm % 60:02d}Z"


def _lon(jd: float, body: int, flags: int) -> tuple[float, float]:
    xx, _ = swe.calc_ut(jd, body, flags)
    return xx[0], xx[3]


class Forecast:
    def __init__(self, subject: Subject, events: list[Event], start: str, end: str, location):
        self.subject, self.events, self.start, self.end, self.location = subject, events, start, end, location

    def by_kind(self, kind: str) -> list[Event]:
        return [e for e in self.events if e.kind == kind]

    def top(self, n: int = 20) -> list[Event]:
        return sorted(self.events, key=lambda e: -e.score)[:n]

    def clusters(self, window_days: int = 30, n: int = 5) -> list[dict]:
        """Highest-scoring non-overlapping windows: where techniques stack up."""
        evs = sorted(self.events, key=lambda e: e.day)
        if not evs:
            return []
        first, last = evs[0].day, evs[-1].day
        cands = []
        d = first
        while d <= last:
            win = [e for e in evs if d <= e.day < d + dt.timedelta(days=window_days)]
            kinds = {e.kind for e in win}
            score = sum(e.score for e in win) * (1 + 0.15 * (len(kinds) - 1))  # convergence bonus
            cands.append((score, d, win))
            d += dt.timedelta(days=5)
        cands.sort(key=lambda x: -x[0])
        chosen = []
        for score, d, win in cands:
            if all(abs((d - c["start"]).days) >= window_days for c in chosen):
                chosen.append({"start": d, "end": d + dt.timedelta(days=window_days), "score": round(score, 1),
                               "techniques": sorted({e.kind for e in win}),
                               "events": sorted(win, key=lambda e: -e.score)[:8]})
            if len(chosen) == n:
                break
        return sorted(chosen, key=lambda c: c["start"])

    def to_dicts(self) -> list[dict]:
        return [asdict(e) for e in self.events]

    def to_markdown(self, min_score: float = 0.0, clusters: int = 5) -> str:
        loc = self.location
        L = [f"# Forecast {self.start} -> {self.end}",
             f"- returns cast for lat/lon {loc[0]}, {loc[1]}",
             "- scores are ranking heuristics (see horoskopos.forecast.SCORING), not probabilities",
             "\n## Strongest windows (techniques converging)"]
        for c in self.clusters(n=clusters):
            L.append(f"\n### {c['start']} -> {c['end']} (score {c['score']}; {', '.join(c['techniques'])})")
            for e in c["events"]:
                L.append(f"- {e.date[:10]} {e.title}" + (f" — {'; '.join(e.why)}" if e.why else ""))
        L.append("\n## All events")
        for e in sorted(self.events, key=lambda e: e.date):
            if e.score >= min_score:
                L.append(f"- {e.date[:10]} [{e.kind}] {e.title} (score {e.score})"
                         + (f" — {'; '.join(e.why)}" if e.why else ""))
        return "\n".join(L)


def forecast(s: Subject, start, end, location: tuple[float, float] | None = None,
             include_mars: bool = False, monthly_profections: bool = False, lunar_returns: bool = False,
             orb: float = 1.0, include_lunations: bool = True) -> Forecast:
    t = Traditional(s)
    flags = s.settings.flags() & ~swe.FLG_TOPOCTR & ~swe.FLG_HELCTR
    sidereal = s.settings.zodiac == "sidereal"
    location = location or (s.lat, s.lon)
    jd0, jd1 = _jd(start), _jd(end)
    ev: list[Event] = []
    sect = t.sect()
    asc_ruler = DOMICILE[sign_of(t.asc)]
    lots = t.lots()
    natal = {p: t.lon(p) for p in TRAD + OUTER}
    natal.update({"ASC": t.asc, "MC": t.mc, "Fortune": lots["Fortune"], "Spirit": lots["Spirit"],
                  "North Node": s.positions()["North Node"].lon})
    birth = s.local

    # ---------------- time lords context (for bonuses)
    from horoskopos._vendor.stellium.components.arabic_parts import ArabicPartsCalculator
    from horoskopos._vendor.stellium.engines.releasing import ZodiacalReleasingAnalyzer
    with LOCK:
        chart = (s.stellium_builder().add_component(ArabicPartsCalculator(["Part of Fortune", "Part of Spirit"]))
                 .add_analyzer(ZodiacalReleasingAnalyzer(["Part of Fortune", "Part of Spirit"], max_level=3))
                 .calculate())
    fird = chart.firdaria().periods
    zr = {lot: chart.zodiacal_releasing(f"Part of {lot}") for lot in ("Fortune", "Spirit")}

    def age_at(jd):
        y, m, d, _ = swe.revjul(jd)
        return y - birth.year - ((m, d) < (birth.month, birth.day))

    def lord_of_year(jd):
        return DOMICILE[(sign_of(t.asc) + age_at(jd)) % 12]

    def lords_at(jd) -> set:
        w = dt.datetime.fromisoformat(_date(jd).replace("Z", "+00:00"))
        lords = {lord_of_year(jd)}
        lords |= {p.ruler for p in fird if p.start <= w < p.end}
        lords |= {p.sub_ruler for p in fird if p.start <= w < p.end and p.sub_ruler}
        for lot in zr.values():
            for lvl in (1, 2):
                lords |= {p.ruler for p in lot.periods.get(lvl, []) if p.start <= w < p.end}
        return lords

    def target_weight(name, jd, why):
        w = SCORING["target"].get(name, 1.0)
        if name == asc_ruler:
            w += SCORING["bonus"]["asc_ruler"]
            why.append(f"{name} rules the Ascendant")
        if name == lord_of_year(jd):
            w += SCORING["bonus"]["lord_of_year"]
            why.append(f"{name} is lord of the year")
        if name == sect["sect_light"]:
            w += SCORING["bonus"]["sect_light"]
        return w

    # ---------------- transits / stations / ingresses (daily scan + bisection)
    movers = dict(MOVERS)
    if include_mars:
        movers["Mars"] = swe.MARS
    with LOCK:
        if sidereal:
            swe.set_sid_mode(getattr(swe, f"SIDM_{s.settings.ayanamsa.upper()}"), 0, 0)
        for mname, body in movers.items():
            step = 0.5 if mname == "Mars" else 1.0
            prev_d, prev_speed, prev_sign = {}, None, None
            jd = jd0 - step
            series: dict = {}
            while jd <= jd1:
                lon, spd = _lon(jd, body, flags)
                sg = sign_of(lon)
                if jd >= jd0:
                    if prev_sign is not None and sg != prev_sign and mname != "North Node":
                        h = (sg - sign_of(t.asc)) % 12 + 1
                        sc = SCORING["fixed"]["ingress"] * SCORING["mover"][mname] / 3
                        ev.append(Event(_date(jd), "ingresses", f"{mname} enters {SIGNS[sg]} (natal H{h})",
                                        round(sc, 2), {"mover": mname, "sign": SIGNS[sg], "house": h,
                                                       "retrograde": spd < 0}))
                    if prev_speed is not None and (prev_speed < 0) != (spd < 0) and mname != "North Node":
                        hits = [f"{p} {ASPECTS[a]}" for p, pl in natal.items() for a in ASPECTS
                                if abs(sep(lon, pl) - a) <= (2.0 if a == 0 else 1.0)]
                        why = [f"station on natal {', '.join(hits)}"] if hits else []
                        sc = SCORING["fixed"]["station_on_point"] * (1 if hits else 0.25) * SCORING["mover"][mname] / 3
                        ev.append(Event(_date(jd), "stations",
                                        f"{mname} stations {'retrograde' if spd < 0 else 'direct'} at "
                                        f"{lon % 30:.1f}° {SIGNS[sg]}", round(sc, 2),
                                        {"mover": mname, "lon": lon, "natal_contacts": hits}, why))
                for tname, tl in natal.items():
                    for ang, aname in ASPECTS.items():
                        for sgn in ((1,) if ang in (0, 180) else (1, -1)):
                            d = ((lon - tl - sgn * ang + 180) % 360) - 180
                            key = (tname, ang, sgn)
                            pd = prev_d.get(key)
                            if pd is not None and abs(d) < 5 and (pd < 0 <= d or pd > 0 >= d) and jd >= jd0:
                                lo, hi = jd - step, jd
                                for _ in range(20):
                                    mid = (lo + hi) / 2
                                    dm = ((_lon(mid, body, flags)[0] - tl - sgn * ang + 180) % 360) - 180
                                    if (dm < 0) == (pd < 0):
                                        lo = mid
                                    else:
                                        hi = mid
                                exact = (lo + hi) / 2
                                elon, espd = _lon(exact, body, flags)
                                in_sign = ((sign_of(elon) - sign_of(tl)) % 12) in {
                                    0: (0,), 60: (2, 10), 90: (3, 9), 120: (4, 8), 180: (6,)}[ang]
                                why = []
                                w = target_weight(tname, exact, why)
                                sc = SCORING["mover"][mname] * w * SCORING["aspect"][aname]
                                lords = lords_at(exact)
                                for who in (mname, tname):
                                    if who in lords:
                                        sc *= SCORING["bonus"]["time_lord_multiplier"]
                                        why.append(f"{who} is an active time lord")
                                if not in_sign:
                                    sc *= 0.5
                                    why.append("out of sign (void by whole-sign rules)")
                                series.setdefault(key, []).append(exact)
                                ev.append(Event(_date(exact), "transits",
                                                f"{mname} {aname} natal {tname}"
                                                + (" (R)" if espd < 0 else ""), round(sc, 2),
                                                {"mover": mname, "aspect": aname, "target": tname,
                                                 "retrograde": espd < 0, "in_sign": in_sign,
                                                 "mover_house": (sign_of(elon) - sign_of(t.asc)) % 12 + 1}, why))
                            prev_d[key] = d
                prev_speed, prev_sign = spd, sg
                jd += step
            # number the passes of each series (1 of 3 ...)
            for key, hits in series.items():
                if len(hits) > 1:
                    for e in ev:
                        if e.kind == "transits" and e.detail.get("mover") == mname and \
                                e.detail.get("target") == key[0] and e.detail.get("aspect") == ASPECTS[key[1]]:
                            idx = min(range(len(hits)), key=lambda i: abs(_jd(e.date[:16]) - hits[i]))
                            e.detail["pass"] = f"{idx + 1} of {len(hits)}"
                            e.title += f" [pass {idx + 1}/{len(hits)}]"

    # ---------------- eclipses
    with LOCK:
        for kind, fn, body in (("solar", swe.sol_eclipse_when_glob, swe.SUN), ("lunar", swe.lun_eclipse_when, swe.MOON)):
            jd = jd0
            while True:
                ret, tret = fn(jd, swe.FLG_SWIEPH, 0, False)
                tmax = tret[0]
                if tmax > jd1:
                    break
                lon = _lon(tmax, body, flags)[0]
                etype = ("total" if ret & swe.ECL_TOTAL else "annular" if ret & swe.ECL_ANNULAR
                         else "partial" if ret & swe.ECL_PARTIAL else "penumbral")
                hits, why, sc = [], [], SCORING["fixed"]["eclipse"]
                for p, pl in natal.items():
                    dd = sep(lon, pl)
                    if dd <= 3 or abs(dd - 180) <= 3 or abs(dd - 90) <= 1.5:
                        rel = "conj" if dd <= 3 else "opp" if abs(dd - 180) <= 3 else "square"
                        hits.append(f"{rel} {p}")
                        sc = max(sc, SCORING["fixed"]["eclipse_hit"] * SCORING["target"].get(p, 1) / 3)
                if hits:
                    why.append("eclipse on natal " + ", ".join(hits))
                h = (sign_of(lon) - sign_of(t.asc)) % 12 + 1
                ev.append(Event(_date(tmax), "eclipses",
                                f"{etype} {kind} eclipse at {lon % 30:.1f}° {SIGNS[sign_of(lon)]} (natal H{h})",
                                round(sc, 2), {"type": etype, "lon": lon, "house": h, "contacts": hits}, why))
                jd = tmax + 20

    # ---------------- profections
    y0 = int(swe.revjul(jd0)[0])
    y1 = int(swe.revjul(jd1)[0])
    for y in range(y0 - 1, y1 + 1):
        try:
            bd = birth.replace(year=y)
        except ValueError:
            bd = birth.replace(year=y, day=28)
        jd = _jd(bd)
        age = y - birth.year
        if age < 0:
            continue
        sg = (sign_of(t.asc) + age) % 12
        lord = DOMICILE[sg]
        if jd0 <= jd <= jd1:
            ev.append(Event(_date(jd), "profections",
                            f"profection year: age {age}, H{age % 12 + 1} {SIGNS[sg]}, lord of year {lord} "
                            f"(natal H{t.house(lord)})", SCORING["fixed"]["profection_year"],
                            {"age": age, "house": age % 12 + 1, "sign": SIGNS[sg], "lord": lord,
                             "planets_in_sign": [p for p in TRAD if sign_of(t.lon(p)) == sg]}))
        if monthly_profections:
            for mth in range(12):
                mjd = jd + mth * 30.4375
                if jd0 <= mjd <= jd1:
                    msg = (sg + mth) % 12
                    ev.append(Event(_date(mjd), "profections",
                                    f"profected month: {SIGNS[msg]}, lord {DOMICILE[msg]}",
                                    SCORING["fixed"]["profection_month"], {"sign": SIGNS[msg]}))

    # ---------------- firdaria & releasing
    def in_range(dtm):
        j = _jd(dtm)
        return jd0 <= j <= jd1

    for p in fird:
        if in_range(p.start):
            major = p.level == 1
            ev.append(Event(_date(_jd(p.start)), "firdaria",
                            f"firdaria {'major' if major else 'sub'} period: {p.ruler}"
                            + (f"/{p.sub_ruler}" if p.sub_ruler else "") + f" until {p.end.date()}",
                            SCORING["fixed"]["firdaria_major" if major else "firdaria_sub"],
                            {"level": p.level, "ruler": p.ruler, "sub_ruler": p.sub_ruler}))
    for lot, tl in zr.items():
        for lvl in (1, 2, 3):
            for p in tl.periods.get(lvl, []):
                if not in_range(p.start):
                    continue
                sc = SCORING["fixed"][f"zr_l{lvl}"]
                why = []
                ang = getattr(p, "angle_from_lot", None)
                if getattr(p, "is_angular", False):
                    sc += SCORING["fixed"]["zr_peak_bonus"] * (1.0 if ang == 10 else 0.5)
                    why.append(f"angular to the lot ({'10th: peak' if ang == 10 else f'{ang}th' if ang else 'angular'})")
                if getattr(p, "is_loosing_bond", False):
                    sc += SCORING["fixed"]["zr_loosing_bonus"]
                    why.append("loosing of the bond (major turning point)")
                ev.append(Event(_date(_jd(p.start)), "releasing",
                                f"ZR {lot} L{lvl}: {p.sign} ({p.ruler}) until {p.end.date()}", sc,
                                {"lot": lot, "level": lvl, "sign": p.sign, "ruler": p.ruler,
                                 "angle_from_lot": ang, "natal_house": (SIGNS.index(p.sign) - sign_of(t.asc)) % 12 + 1}, why))

    # ---------------- returns
    def find_return(body, target_lon, near_jd, speed):
        j = near_jd
        with LOCK:
            for _ in range(50):
                lon = _lon(j, body, flags)[0]
                d = ((lon - target_lon + 180) % 360) - 180
                if abs(d) < 1e-7:
                    break
                j -= d / speed
        return j

    def return_chart(jd, label):
        with LOCK:
            hfl = swe.FLG_SIDEREAL if sidereal else 0
            _, ascmc = swe.houses_ex(jd, location[0], location[1], b"W", hfl)
            asc = ascmc[0]
            pl = {p: _lon(jd, b, flags)[0] for p, b in (("Sun", swe.SUN), ("Moon", swe.MOON),
                  ("Mercury", swe.MERCURY), ("Venus", swe.VENUS), ("Mars", swe.MARS),
                  ("Jupiter", swe.JUPITER), ("Saturn", swe.SATURN))}
        rh = {p: (sign_of(v) - sign_of(asc)) % 12 + 1 for p, v in pl.items()}
        return {"label": label, "asc": f"{asc % 30:.1f}° {SIGNS[sign_of(asc)]}",
                "asc_in_natal_house": (sign_of(asc) - sign_of(t.asc)) % 12 + 1,
                "mc": f"{ascmc[1] % 30:.1f}° {SIGNS[sign_of(ascmc[1])]}",
                "angular_planets": [p for p, h in rh.items() if h in (1, 4, 7, 10)],
                "planets": {p: {"pos": f"{v % 30:.1f}° {SIGNS[sign_of(v)]}", "return_house": rh[p],
                                "natal_house": (sign_of(v) - sign_of(t.asc)) % 12 + 1} for p, v in pl.items()},
                "return_lord_of_asc": DOMICILE[sign_of(asc)]}

    nat_sun = natal["Sun"]
    for y in range(y0, y1 + 1):
        guess = _jd(birth.replace(year=y))
        jr = find_return(swe.SUN, nat_sun, guess, 0.9856)
        if jd0 <= jr <= jd1:
            rc = return_chart(jr, f"solar return {y}")
            ev.append(Event(_date(jr), "returns",
                            f"solar return: ASC {rc['asc']} (natal H{rc['asc_in_natal_house']}), angular: "
                            f"{', '.join(rc['angular_planets']) or 'none'}", SCORING["fixed"]["solar_return"], rc))
    if lunar_returns:
        nat_moon = s.positions()["Moon"].lon
        j = jd0
        while j < jd1:
            jr = find_return(swe.MOON, nat_moon, j + 1, 13.2)
            if jr <= j:
                jr = find_return(swe.MOON, nat_moon, j + 14, 13.2)
            if jd0 <= jr <= jd1:
                rc = return_chart(jr, "lunar return")
                ev.append(Event(_date(jr), "returns", f"lunar return: ASC {rc['asc']}",
                                SCORING["fixed"]["lunar_return"], rc))
            j = jr + 20

    # ---------------- secondary progressions & solar arc
    njd = s.jd_ut
    with LOCK:
        prev = None
        j = jd0
        while j <= jd1:
            pj = njd + (j - njd) / 365.2422
            pm = _lon(pj, swe.MOON, flags)[0]
            ps = _lon(pj, swe.SUN, flags)[0]
            arc = (ps - natal["Sun"]) % 360
            if prev is not None:
                ppm, pps, parc = prev
                if sign_of(pm) != sign_of(ppm):
                    h = (sign_of(pm) - sign_of(t.asc)) % 12 + 1
                    ev.append(Event(_date(j), "progressions",
                                    f"progressed Moon enters {SIGNS[sign_of(pm)]} (natal H{h}) for ~2.5 years",
                                    SCORING["fixed"]["prog_moon_sign"], {"sign": SIGNS[sign_of(pm)], "house": h}))
                if sign_of(ps) != sign_of(pps):
                    ev.append(Event(_date(j), "progressions", f"progressed Sun enters {SIGNS[sign_of(ps)]}",
                                    SCORING["fixed"]["prog_sun_sign"], {"sign": SIGNS[sign_of(ps)]}))
                for tname, tl in natal.items():
                    for ang, aname in ASPECTS.items():
                        for sgn in ((1,) if ang in (0, 180) else (1, -1)):
                            d0 = ((ppm - tl - sgn * ang + 180) % 360) - 180
                            d1 = ((pm - tl - sgn * ang + 180) % 360) - 180
                            if abs(d1) < 3 and (d0 < 0 <= d1 or d0 > 0 >= d1):
                                why = []
                                w = target_weight(tname, j, why)
                                ev.append(Event(_date(j), "progressions", f"progressed Moon {aname} natal {tname}",
                                                round(SCORING["fixed"]["prog_moon_aspect"] * w / 3 *
                                                      SCORING["aspect"][aname], 2),
                                                {"aspect": aname, "target": tname}, why))
                    if tname in ("Sun", "Moon", "ASC", "MC") or tname == asc_ruler:
                        for p_src, base in natal.items():
                            if p_src in OUTER or p_src in ("Fortune", "Spirit"):
                                continue
                            for ang, aname in ((0, "conjunction"), (90, "square"), (180, "opposition")):
                                for sgn in ((1,) if ang in (0, 180) else (1, -1)):
                                    a0 = (((base + parc) - tl - sgn * ang + 180) % 360) - 180
                                    a1 = (((base + arc) - tl - sgn * ang + 180) % 360) - 180
                                    if abs(a1) < 1 and (a0 < 0 <= a1 or a0 > 0 >= a1) and p_src != tname:
                                        ev.append(Event(_date(j), "solar_arc",
                                                        f"solar-arc {p_src} {aname} natal {tname}",
                                                        round(SCORING["fixed"]["solar_arc"] *
                                                              SCORING["aspect"][aname], 2),
                                                        {"directed": p_src, "aspect": aname, "target": tname,
                                                         "arc": round(arc, 3)}))
            prev = (pm, ps, arc)
            j += 1

    # ---------------- lunations
    if include_lunations:
        from horoskopos.lunations import lunations as _lunations
        for x in _lunations(s, start, end, location=location):
            if x.eclipse:
                continue  # already reported as an eclipse event
            where = f"H{x.natal_house}" if x.axis is None else f"axis H{x.axis[0]}/H{x.axis[1]}"
            why = [f"{c['lunation_point']} {c['aspect']} natal {c['natal']} ({c['orb']}°)" for c in x.contacts[:3]]
            why += x.time_lord_links[:2]
            ev.append(Event(x.date, "lunations", f"{x.kind} at {x.moon} ({where})",
                            round(x.score * (1.0 if x.contacts else 0.4), 2), asdict(x), why))

    ev.sort(key=lambda e: e.date)
    return Forecast(s, ev, str(start), str(end), location)
