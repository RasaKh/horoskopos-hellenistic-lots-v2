"""Subject: one set of inputs + conventions, every engine configured identically.

Canonical (engine-independent) layer
    positions(), houses(), angles() are computed here directly on the Swiss
    Ephemeris core with every convention explicit in ``Settings``. This is the
    single source of truth that the three vendored engines are tested against.

Native layer
    .kerykeion / .stellium / .immanuel build each engine's own chart object
    from the same inputs and the same Settings. If an engine cannot honour a
    setting it raises ``Unsupported`` instead of silently using its default.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field, replace
from functools import cached_property
from zoneinfo import ZoneInfo

from horoskopos._swe import LOCK, classic as swe

SIGNS = ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
         "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces")

# Every house system libswe implements. Coverage per engine is in capabilities.py.
HOUSE_SYSTEMS = {
    "A": "Equal (Asc)", "B": "Alcabitius", "C": "Campanus", "D": "Equal (MC)",
    "E": "Equal (Vertex)", "F": "Carter poli-equatorial", "G": "Gauquelin sectors (36)",
    "H": "Horizontal / azimuthal", "I": "Sunshine (Makransky)", "i": "Sunshine (Treindl)",
    "J": "Savard-A", "K": "Koch", "L": "Pullen SD", "M": "Morinus", "N": "Equal (0 Aries)",
    "O": "Porphyry", "P": "Placidus", "Q": "Pullen SR", "R": "Regiomontanus", "S": "Sripati",
    "T": "Polich/Page (topocentric)", "U": "Krusinski-Pisa-Goelzer", "V": "Vehlow equal",
    "W": "Whole sign", "X": "Axial rotation / meridian", "Y": "APC",
}
PLANET_ON_FIRST = ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn",
                   "Uranus", "Neptune", "Pluto")  # immanuel-only: equal houses from a planet

_BODY = {
    "Sun": swe.SUN, "Moon": swe.MOON, "Mercury": swe.MERCURY, "Venus": swe.VENUS,
    "Mars": swe.MARS, "Jupiter": swe.JUPITER, "Saturn": swe.SATURN, "Uranus": swe.URANUS,
    "Neptune": swe.NEPTUNE, "Pluto": swe.PLUTO, "Chiron": swe.CHIRON, "Pholus": swe.PHOLUS,
    "Ceres": swe.CERES, "Pallas": swe.PALLAS, "Juno": swe.JUNO, "Vesta": swe.VESTA,
    "Earth": swe.EARTH,
}
DEFAULT_OBJECTS = ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus",
                   "Neptune", "Pluto", "North Node", "South Node", "Lilith", "Chiron")


class Unsupported(NotImplementedError):
    """An engine cannot honour one of the requested Settings."""


class PolarHousesError(ValueError):
    """The requested quadrant house system is undefined at this latitude and moment."""


@dataclass(frozen=True)
class Settings:
    """Every convention that changes a chart's numbers. Defaults = the common Western standard."""

    house_system: str = "P"            # libswe letter (see HOUSE_SYSTEMS) or "<Planet> on first"
    zodiac: str = "tropical"           # "tropical" | "sidereal"
    ayanamsa: str = "LAHIRI"           # libswe SIDM_* name, used when zodiac == "sidereal"
    perspective: str = "geocentric"    # "geocentric" | "topocentric" | "heliocentric" | "barycentric"
    position: str = "apparent"         # "apparent" (light-time+aberration+nutation) | "true" | "astrometric"
    node: str = "true"                 # "true" (osculating) | "mean"
    lilith: str = "mean"               # "mean" | "true" (osculating apogee) | "interpolated"
    altitude_m: float = 0.0            # observer height, topocentric only
    polar_fallback: str | None = None  # None = raise inside the polar circle; or a letter, e.g. "O" (Porphyry)

    def flags(self) -> int:
        f = swe.FLG_SWIEPH | swe.FLG_SPEED
        if self.perspective == "topocentric":
            f |= swe.FLG_TOPOCTR
        elif self.perspective == "heliocentric":
            f |= swe.FLG_HELCTR
        elif self.perspective == "barycentric":
            f |= swe.FLG_BARYCTR
        if self.position == "true":
            f |= swe.FLG_TRUEPOS
        elif self.position == "astrometric":
            f |= swe.FLG_NOABERR | swe.FLG_NOGDEFL
        if self.zodiac == "sidereal":
            f |= swe.FLG_SIDEREAL
        return f


@dataclass(frozen=True)
class Position:
    name: str
    lon: float
    lat: float
    distance: float
    speed: float
    ra: float
    dec: float
    sign: str = field(init=False)
    degree: float = field(init=False)
    retrograde: bool = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, "sign", SIGNS[int(self.lon // 30) % 12])
        object.__setattr__(self, "degree", self.lon % 30)
        object.__setattr__(self, "retrograde", self.speed < 0)


class Subject:
    def __init__(self, year, month, day, hour=12, minute=0, second=0.0, *, lat, lon,
                 tz="UTC", name="Subject", settings: Settings | None = None, **overrides):
        self.name = name
        self.lat, self.lon = float(lat), float(lon)
        self.tz = tz
        sec = int(second)
        self.local = _dt.datetime(year, month, day, hour, minute, sec,
                                  int(round((second - sec) * 1e6)), tzinfo=ZoneInfo(tz))
        self.utc = self.local.astimezone(_dt.timezone.utc)
        self.settings = replace(settings or Settings(), **overrides)
        u = self.utc
        self.jd_ut = swe.julday(u.year, u.month, u.day,
                                u.hour + u.minute / 60 + (u.second + u.microsecond / 1e6) / 3600)

    # ------------------------------------------------------------------ core
    def _globals(self):
        s = self.settings
        if s.zodiac == "sidereal":
            swe.set_sid_mode(getattr(swe, f"SIDM_{s.ayanamsa.upper()}"), 0, 0)
        if s.perspective == "topocentric":
            swe.set_topo(self.lon, self.lat, s.altitude_m)

    def _calc(self, body: int, flags: int):
        xx, _ = swe.calc_ut(self.jd_ut, body, flags)
        eq, _ = swe.calc_ut(self.jd_ut, body, (flags | swe.FLG_EQUATORIAL) & ~swe.FLG_SIDEREAL)
        return xx, eq

    @cached_property
    def _positions(self) -> dict[str, Position]:
        s = self.settings
        out = {}
        with LOCK:
            self._globals()
            fl = s.flags()
            for name in DEFAULT_OBJECTS + ("Ceres", "Pallas", "Juno", "Vesta", "Pholus"):
                if name in ("North Node", "South Node"):
                    body = swe.TRUE_NODE if s.node == "true" else swe.MEAN_NODE
                elif name == "Lilith":
                    body = {"mean": swe.MEAN_APOG, "true": swe.OSCU_APOG,
                            "interpolated": swe.INTP_APOG}[s.lilith]
                else:
                    body = _BODY[name]
                if s.perspective == "heliocentric" and name in ("Sun", "North Node", "South Node", "Lilith"):
                    continue
                xx, eq = self._calc(body, fl)
                lon, ra = xx[0], eq[0]
                if name == "South Node":
                    lon, ra = (lon + 180) % 360, (ra + 180) % 360
                    xx = (lon, -xx[1], xx[2], xx[3], xx[4], xx[5])
                    eq = (ra, -eq[1], *eq[2:])
                out[name] = Position(name, lon, xx[1], xx[2], xx[3], ra, eq[1])
        return out

    def positions(self) -> dict[str, Position]:
        return dict(self._positions)

    @cached_property
    def _houses(self):
        s = self.settings
        with LOCK:
            self._globals()
            fl = swe.FLG_SIDEREAL if s.zodiac == "sidereal" else 0
            if s.house_system.endswith(" on first"):
                planet = s.house_system.removesuffix(" on first")
                if planet not in PLANET_ON_FIRST:
                    raise ValueError(f"unknown planet-on-first system {s.house_system!r}")
                _, ascmc = swe.houses_ex(self.jd_ut, self.lat, self.lon, b"P", fl)
                start = self._positions[planet].lon
                cusps = tuple((start + 30 * i) % 360 for i in range(12))
            else:
                if s.house_system not in HOUSE_SYSTEMS:
                    raise ValueError(f"unknown house system {s.house_system!r}")
                try:
                    cusps, ascmc = swe.houses_ex(self.jd_ut, self.lat, self.lon, s.house_system.encode(), fl)
                    self.house_system_used = s.house_system
                except swe.Error as ex:
                    if not s.polar_fallback:
                        raise PolarHousesError(
                            f"{HOUSE_SYSTEMS[s.house_system]} cannot be computed at latitude {self.lat:.2f} "
                            f"for this moment (circumpolar ecliptic). Pass polar_fallback='O' (Porphyry) "
                            f"or another system to fall back explicitly.") from ex
                    cusps, ascmc = swe.houses_ex(self.jd_ut, self.lat, self.lon, s.polar_fallback.encode(), fl)
                    self.house_system_used = s.polar_fallback
        return tuple(cusps), tuple(ascmc)

    @property
    def effective_house_system(self) -> str:
        """The house system actually used (differs from Settings only after an explicit polar_fallback)."""
        self._houses
        return getattr(self, "house_system_used", self.settings.house_system)

    def houses(self) -> tuple[float, ...]:
        """House cusps (12, or 36 Gauquelin sectors for 'G'), 1-indexed order."""
        return self._houses[0]

    def angles(self) -> dict[str, float]:
        a = self._houses[1]
        return {"ASC": a[0], "MC": a[1], "ARMC": a[2], "Vertex": a[3], "East Point": a[4],
                "DSC": (a[0] + 180) % 360, "IC": (a[1] + 180) % 360}

    def houses_reversed(self) -> bool:
        """True when cusps run backwards along the ecliptic (happens inside the polar circles)."""
        c = self.houses()
        return sum((c[(i + 1) % len(c)] - c[i]) % 360 for i in range(len(c))) > 360 + 1e-6

    def house_of(self, lon: float) -> int:
        """House number containing ecliptic longitude ``lon`` (cusp belongs to its own house).

        Works for reversed cusp order too: then house n runs from cusp n *backwards* to cusp n+1.
        """
        cusps = self.houses()
        n = len(cusps)
        if n == 12:
            from horoskopos._houses import house_index
            return house_index(lon, cusps)
        rev = self.houses_reversed()  # 36 Gauquelin sectors
        for i in range(n):
            a, b = cusps[i], cusps[(i + 1) % n]
            if rev:
                if (a - lon) % 360 < (a - b) % 360:
                    return i + 1
            elif (lon - a) % 360 < (b - a) % 360:
                return i + 1
        return n

    def house_placements(self) -> dict[str, int]:
        return {name: self.house_of(p.lon) for name, p in self._positions.items()}

    # ------------------------------------------------------------- engines
    @cached_property
    def kerykeion(self):
        from horoskopos._vendor.kerykeion import AstrologicalSubjectFactory
        s = self.settings
        hs = self.effective_house_system
        if hs not in "ABCDFHIiKLMNOPQRSTUVWXY" or len(hs) != 1:
            raise Unsupported(f"kerykeion has no house system {hs!r}")
        if s.position != "apparent":
            raise Unsupported("kerykeion only computes apparent positions")
        persp = {"geocentric": "Apparent Geocentric", "topocentric": "Topocentric",
                 "heliocentric": "Heliocentric"}.get(s.perspective)
        if persp is None:
            raise Unsupported(f"kerykeion has no {s.perspective} perspective")
        loc = self.local
        node = "True" if s.node == "true" else "Mean"
        lil = {"mean": "Mean_Lilith", "true": "True_Lilith", "interpolated": "Interpolated_Lilith"}[s.lilith]
        points = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune",
                  "Pluto", f"{node}_North_Lunar_Node", f"{node}_South_Lunar_Node", lil, "Chiron",
                  "Ceres", "Pallas", "Juno", "Vesta", "Pholus", "Ascendant", "Medium_Coeli",
                  "Descendant", "Imum_Coeli", "Vertex"]
        return AstrologicalSubjectFactory.from_birth_data(
            self.name, loc.year, loc.month, loc.day, loc.hour, loc.minute, seconds=loc.second,
            lng=self.lon, lat=self.lat, tz_str=self.tz, online=False, altitude=s.altitude_m,
            zodiac_type="Sidereal" if s.zodiac == "sidereal" else "Tropical",
            sidereal_mode=s.ayanamsa.upper() if s.zodiac == "sidereal" else None,
            houses_system_identifier=hs, perspective_type=persp, active_points=points,
            suppress_geonames_warning=True)

    def stellium_builder(self):
        """A configured stellium ChartBuilder; add components/analyzers, then .calculate()."""
        from horoskopos._vendor.stellium import ChartBuilder
        from horoskopos._vendor.stellium.core.native import Native
        from horoskopos._vendor.stellium.engines import houses as H
        s = self.settings
        if s.perspective == "topocentric" or s.position != "apparent":
            raise Unsupported("stellium builder computes apparent geocentric/heliocentric only")
        by_code = {v.decode(): k for k, v in H.HOUSE_SYSTEM_CODES.items()}
        hs = self.effective_house_system
        if hs not in by_code:
            raise Unsupported(f"stellium has no house system {hs!r}")
        engine = next(c() for c in vars(H).values()
                      if isinstance(c, type) and issubclass(c, H.SwissHouseSystemBase)
                      and c is not H.SwissHouseSystemBase and c().system_name == by_code[hs])
        b = ChartBuilder.from_native(Native(self.local, (self.lat, self.lon), name=self.name))
        b = b.with_name(self.name).with_house_systems([engine])
        if s.zodiac == "sidereal":
            b = b.with_sidereal(s.ayanamsa.lower())
        if s.perspective == "heliocentric":
            b = b.with_heliocentric()
        return b

    @cached_property
    def stellium(self):
        with LOCK:
            return self.stellium_builder().calculate()

    def immanuel_subject(self):
        from horoskopos._vendor.immanuel import charts
        return charts.Subject(date_time=self.local.replace(tzinfo=None).isoformat(" "),
                              latitude=self.lat, longitude=self.lon, timezone=self.tz)

    def immanuel_config(self):
        from horoskopos._vendor.immanuel.const import chart as C
        from horoskopos._vendor.immanuel.settings import Config
        from horoskopos._vendor.immanuel.tools import sweph
        s = self.settings
        if s.zodiac != "tropical" or s.perspective != "geocentric" or s.position != "apparent":
            raise Unsupported("immanuel is tropical, apparent geocentric only")
        cfg = Config()
        hs = self.effective_house_system
        if hs.endswith(" on first"):
            cfg.house_system = getattr(C, hs.removesuffix(" on first").upper() + "_ON_FIRST")
        else:
            rev = {v: k for k, v in sweph._SWE.items() if isinstance(v, bytes)}
            code = hs.encode()
            if code not in rev:
                raise Unsupported(f"immanuel has no house system {hs!r}")
            cfg.house_system = rev[code]
        cfg.objects = list(cfg.objects)
        node_true, node_mean = C.TRUE_NORTH_NODE, C.NORTH_NODE
        cfg.objects = [o for o in cfg.objects if o not in (node_true, node_mean, C.TRUE_SOUTH_NODE, C.SOUTH_NODE)]
        cfg.objects += ([C.TRUE_NORTH_NODE, C.TRUE_SOUTH_NODE] if s.node == "true" else [C.NORTH_NODE, C.SOUTH_NODE])
        # immanuel defaults to *true* Lilith; everyone else to mean - make it follow Settings
        liliths = (C.LILITH, C.TRUE_LILITH, C.INTERPOLATED_LILITH)
        cfg.objects = [o for o in cfg.objects if o not in liliths]
        cfg.objects.append({"mean": C.LILITH, "true": C.TRUE_LILITH, "interpolated": C.INTERPOLATED_LILITH}[s.lilith])
        cfg.objects += [C.CERES, C.PALLAS, C.JUNO, C.VESTA]
        return cfg

    @cached_property
    def immanuel(self):
        from horoskopos._vendor.immanuel import charts
        with LOCK:
            return charts.Natal(self.immanuel_subject(), config=self.immanuel_config())

    def relocated(self, lat: float, lon: float, name: str | None = None) -> "Subject":
        """The same birth moment (same UTC instant) seen from another place: planets
        unchanged, angles and houses recomputed. Used for relocation / 'places' work."""
        u = self.utc
        return Subject(u.year, u.month, u.day, u.hour, u.minute, u.second + u.microsecond / 1e6,
                       lat=lat, lon=lon, tz="UTC", name=name or f"{self.name} (relocated)",
                       settings=self.settings)

    def __repr__(self):
        return f"Subject({self.name!r}, {self.local.isoformat()}, {self.lat}, {self.lon}, {self.settings})"
