# 80 · Library API for interpreters and agents

Every snippet here is executed by `tests/test_docs_examples.py`.

## Inputs

```python
from horoskopos import Subject

s = Subject(1990, 7, 15, 10, 30, lat=41.0082, lon=28.9784, tz="Europe/Istanbul",
            name="Example",
            house_system="P",       # any libswe letter, or "Sun on first" etc.
            zodiac="tropical",      # or "sidereal" + ayanamsa="LAHIRI"
            node="true", lilith="mean", perspective="geocentric")
```

Local time + IANA time zone; historical DST is handled by the tz database. If the user
gives only a city, ask for or look up coordinates; do not guess a time zone.

## Facts for interpretation

```python
from horoskopos.facts import build_facts, to_markdown, to_json

f = build_facts(s, schools=("traditional", "modern", "uranian"), when="2026-12-06T12:00")
text = to_markdown(f)        # compact Markdown for the LLM context
data = to_json(f)            # full structured JSON
```

## Traditional doctrine directly

```python
from horoskopos.traditional import Traditional

t = Traditional(s)
t.aspects(mode="sign")                       # whole-sign aspects, overcoming, applying
t.aspects(mode="degree", orbs="moiety")      # medieval moieties; out_of_sign flagged
t.aspects(mode="degree", orbs="modern", include_outer=True)
t.aversions(); t.dignities(); t.solar_phase(); t.sect(); t.lots()
t.house_rulers(); t.receptions(); t.dispositors(); t.testimonies(); t.enclosures()
```

## Timing

```python
from horoskopos.forecast import forecast

fc = forecast(s, "2026-07-15", "2027-07-15",
              location=(41.0082, 28.9784),   # where returns are cast (default: birthplace)
              include_mars=False, monthly_profections=True, lunar_returns=False)
md = fc.to_markdown(min_score=2)             # events + strongest windows
windows = fc.clusters(window_days=30, n=5)
top = fc.top(10)
```

## Lunations

```python
from horoskopos.lunations import lunations, progressed_lunation, to_markdown as lunations_md

ls = lunations(s, "2026-12-01", "2027-06-01", location=(41.0082, 28.9784), phase_returns=False)
lun_text = lunations_md(ls, min_score=2)
pl = progressed_lunation(s, "2026-12-06")     # phase, last/next progressed new & full moon
```

## Places

```python
r = s.relocated(52.52, 13.405)               # same instant, Berlin: new angles/houses
lines = __import__("horoskopos").kerykeion.AstroCartographyFactory.compute(s.kerykeion, step=2.0)
```

## Relationships

```python
from horoskopos import stellium as S
other = Subject(1992, 3, 2, 18, 0, lat=38.08, lon=46.29, tz="Asia/Tehran", name="Other")
syn = S.ComparisonBuilder.synastry(s.stellium, other.stellium).calculate()
comp = S.SynthesisBuilder.composite(s.stellium, other.stellium).calculate()
dav = S.SynthesisBuilder.davison(s.stellium, other.stellium).calculate()
```

## Cross-checks and native engines

```python
from horoskopos.crossval import compare
print(compare(s).table())        # core vs kerykeion / stellium / immanuel, arcseconds
s.kerykeion, s.stellium, s.immanuel   # native objects for anything else
from horoskopos import capabilities
[c.name for c in capabilities("events")]
```

## Known limits (tell the user when relevant)

- No Vimshottari dashas or divisional charts.
- Kerykeion's default engine: dates 1850–2150 only; asteroids approximate offline. The current `Subject` backend uses Swiss Ephemeris data. A separate MIT-licensed
  `horoskopos_core` package now provides a HEPH1 reader and ERFA apparent-position
  pipeline over its packaged DE441-derived data; it is not yet the `Subject` backend.
- Quadrant houses fail at some polar moments (`PolarHousesError`; pass `polar_fallback`).
- Immanuel: tropical, geocentric only. Stellium: no topocentric.
- Parans and local-space lines are not computed.
