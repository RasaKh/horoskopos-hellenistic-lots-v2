# horoskopos

Kerykeion 6.1.1 + Stellium 0.22.0 + Immanuel 1.9.0, merged into one package with
one shared chart/convention layer. The package now also ships `horoskopos_core`, a
separate MIT-licensed DE441/HEPH1 astronomy engine. The existing `Subject` chart layer
continues to use the Swiss Ephemeris backend for its full feature set; migration to the
new engine is deliberately not claimed until houses, time-scale conversion and the
remaining chart conventions have equivalent implementations and cross-validation.

```python
from horoskopos import Subject

s = Subject(1990, 7, 15, 10, 30, lat=41.0082, lon=28.9784, tz="Europe/Istanbul",
            house_system="P", zodiac="tropical", node="true", lilith="mean")

s.positions()["Moon"]        # Position(lon, lat, distance, speed, ra, dec, sign, degree, retrograde)
s.houses(); s.angles()       # cusps; ASC MC DSC IC Vertex East Point ARMC
s.house_placements()         # one house rule for everything (see "Fixes")

s.kerykeion                  # native AstrologicalSubject, built with the same Settings
s.stellium                   # native CalculatedChart
s.immanuel                   # native Natal chart
s.stellium_builder()         # configured ChartBuilder: add components, then .calculate()

from horoskopos import capabilities
capabilities("predictive")   # 76 features: who implements each, which one is canonical

from horoskopos.crossval import compare
print(compare(s).table())    # every point and cusp, Subject reference layer vs each engine, in arcseconds

from horoskopos.traditional import Traditional
t = Traditional(s)
t.aspects(mode="sign")       # whole-sign (Hellenistic): aversions, overcoming, applying
t.aspects(mode="degree")     # moieties or modern orbs; out-of-sign hits flagged
t.dignities(); t.sect(); t.solar_phase(); t.lots(); t.receptions(); t.testimonies()

from horoskopos.facts import build_facts, to_markdown
print(to_markdown(build_facts(s, when="2026-12-06")))   # LLM-ready fact sheet

from horoskopos.forecast import forecast
fc = forecast(s, "2026-09-05", "2027-09-05", location=(41.01, 28.98))
print(fc.to_markdown(min_score=2))                      # ranked timeline + strongest windows

s.relocated(52.52, 13.405)   # same instant, another place

from horoskopos.lunations import lunations, progressed_lunation
lunations(s, "2026-12-01", "2027-06-01", location=(41.01, 28.98))   # new/full moons vs natal chart
progressed_lunation(s, "2026-12-06")                               # ~30-year progressed cycle
```

## Reading guide for LLMs

`docs/reading-guide/` is a modular rulebook any LLM can be given together with the fact
sheet: a core contract (`00`), shared significations (`01`), a scenario playbook (`05`), and
modules for Hellenistic, medieval, modern, Uranian, timing, places, relationships,
horary/electional, mundane and Vedic work, plus API notes, output templates and a ready
system prompt (`PROMPT.md`). See its README for which files to load for which task.

If an engine cannot honour a setting (Immanuel has no sidereal mode, Stellium no
topocentric), building it raises `Unsupported` rather than quietly using its own default.

## Layout

| Path | What |
|---|---|
| `_swe.py` | Existing `Subject` backend: one Swiss Ephemeris library, both binding dialects, one shared ephemeris path, and a lock for libswe global state |
| `ephe/` | Swiss Ephemeris data used by the current `Subject` implementation, plus fixed-star catalogue |
| `src/horoskopos_core/` | New MIT-licensed HEPH1 reader and ERFA apparent-position pipeline; includes packaged `.heph` datasets |
| `components/horoskopos-core/` | Standalone core source material: C reader, tests, build tools, format documentation and license |
| `subject.py` | `Settings`, `Subject`, the canonical chart layer and engine adapters |
| `_houses.py` | The single house-placement rule (Kerykeion's) |
| `capabilities.py` | Feature registry; a test imports every entry point |
| `crossval.py` | Subject reference layer vs engine comparison |
| `traditional.py` | Sign/degree aspect modes, dignity tables, sect, solar phase, lots, receptions, testimony |
| `facts.py` | Chart → Markdown/JSON fact sheet for interpreters (with birth-time sensitivity) |
| `lunations.py` | New/full moons against the natal chart: axis, contacts, lunation chart, time-lord links; phase returns; progressed lunation cycle |
| `forecast.py` | Profections, firdaria, releasing, transits, stations, ingresses, eclipses, returns, progressions, solar arc → one ranked timeline |
| `_vendor/` | The three libraries, copied unchanged except for import rewiring and the fixes below |
| `tools/vendor.py` | Regenerates `_vendor/` from installed upstream versions, reapplying every patch |

## What the merge found

Measured with `tests/` and `crossval.compare`.

**They agree.** Planets, nodes, Lilith, angles and all cusps: the existing Subject reference layer vs Stellium and Immanuel
0.000″; vs Kerykeion < 0.05″ tropical, < 0.9″ sidereal. Checked in 5 charts × 25 house
systems × 4 ayanamsas × perspective/node/Lilith variants. With Kerykeion switched to its
Swiss Ephemeris backend the difference is exactly 0.

**Two ephemeris engines, not one.** Kerykeion 6 defaults to `libephemeris`, a Rust engine
over NASA DE440/441. Stellium and Immanuel use Swiss Ephemeris.

**Kerykeion's default engine limits.**
- It only covers 1850–2150 with the bundled data. The existing Subject Swiss Ephemeris data covers 1200–5400.
- Its asteroids are off offline: without JPL asteroid files it uses an orbital-element
  approximation. Measured over 1850–2150: Juno up to 1.16°, Pallas 0.57°, Ceres 0.53°,
  Vesta 0.15°, Chiron 0.05°. The current `Subject` backend uses Swiss Ephemeris' integrated asteroid files.

**Conflicts between the libraries.**
- *Bindings:* `pyswisseph` and `pysweph` install the same `swisseph` module with
  different shapes. `pysweph` pads cusp tuples with a dummy index 0 (13 / 37) and adds an
  error string to `calc_ut`. Installing Immanuel breaks Stellium, and the reverse.
  Fixed by `_swe.classic` / `_swe.fork` views over one loaded library.
- *Ephemeris data:* Stellium bundles DE431 files (2014), Immanuel DE441 (2026), and both
  call the global `set_ephe_path`, so whichever loaded last decided for both. Now there
  is one directory.
- *Lilith default:* Immanuel uses true (osculating) Lilith; Stellium and Kerykeion use
  mean. The two can differ by about 30°. Now it follows `Settings.lilith` everywhere.
- *timezonefinder:* Stellium needs ≥ 6.5, Immanuel pins ~= 5.2. Both only call
  `timezone_at(lat=, lng=)`, so ≥ 6.5 is used.

**Bug fixed: polar house placement.** Inside the polar circles, quadrant-system cusps can
run *backwards* along the ecliptic (Tromsø, 21 Dec 2000, Campanus). Stellium's four house
finders and Immanuel's one assume forward arcs. Unpatched, Stellium silently puts every
planet in house 1 and Immanuel raises `KeyError: 'index'`. All of them now go through
`_houses.house_index`, which is Kerykeion's direction-aware rule, and all four agree.

**Bug fixed: Stellium's Aquarius tables.** Stellium 0.22.0 swaps Mars and Saturn in the
Egyptian bounds of Aquarius (Ptolemy, Tetrabiblos I: Mercury 7, Venus 6, Jupiter 7, Mars 5,
Saturn 5) and repeats Scorpio's faces for Aquarius (correct Chaldean sequence: Venus,
Mercury, Moon). Kerykeion's and Immanuel's tables agree with the corrected values; a test
checks all three.

**Polar houses are explicit.** Placidus, Koch and Sunshine (Treindl) are undefined at some
polar moments. The existing Subject layer raises `PolarHousesError` unless you pass e.g.
`polar_fallback="O"`. The engines then use whatever system the Subject layer actually used
(`s.effective_house_system`).

## House systems

All 26 libswe systems are exposed by the Subject layer. Kerykeion has 23 (no E, G, J), Stellium 17 (no F,
I, i, J, L, N, Q, S), Immanuel 13 plus "planet on first" (e.g. `house_system="Sun on first"`).

## Unique capabilities kept through the vendored engines

- **Stellium only (21):** Davison, primary directions with 3D modelling, length of life,
  electional search, rectification, Ba Zi, Zi Wei, Uranian dials, Vedic chart drawing,
  PDF/planner/atlas, PNG, DataFrames, notables database, AAF/CSV import, declination
  aspects, antiscia, sect, temperament, accidental dignities, dispositors, unknown-time charts.
- **Kerykeion only (12):** relationship score, mundane aspects, astrocartography,
  relocated charts, occultations, heliacal events, planetary phenomena, planetary
  nodes/apsides, sunrise/sunset, horary indicators, nakshatras, speculum/Gauquelin/local space.
- **Immanuel's distinct pieces:** three progressed-MC methods (Naibod, solar arc, daily
  houses), astro.com-style dignity scores, planet-on-first houses, weightings.

`capabilities()` lists all 76 with entry points.

## The independent DE441 core

The newer astronomy implementation is available independently of `Subject`:

```python
from horoskopos_core import Ephemeris
from horoskopos_core.apparent import apparent, longitude_speed

eph = Ephemeris("src/horoskopos_core/dist/")
p = apparent(eph, "mars", 2460000.5)  # TT Julian date
print(p.lon, p.lat, p.dist, p.ra, p.dec)
print(eph.coverage("chiron"))
```

`horoskopos_core` reads HEPH1 files generated from JPL DE441 and small-body data. Its
standalone format, accuracy, coverage and C implementation are documented in
[`components/horoskopos-core/README.md`](components/horoskopos-core/README.md) and
[`components/horoskopos-core/docs/ephemeris-format.md`](components/horoskopos-core/docs/ephemeris-format.md).
The core currently provides geometric ephemeris access and apparent geocentric positions.
It does **not** yet provide the complete `Subject` contract (UT-to-TT/ΔT, houses, all
perspectives, nodes, Lilith, fixed stars, ayanamsas and chart conventions). Consequently
`Subject`, forecasts, lunations and the three adapter engines have not silently switched
backend. See [`docs/architecture/ephemeris-core-status.md`](docs/architecture/ephemeris-core-status.md).

## Tests

```
pip install -e .[dev]
pytest -q          # 107 passed, 3 skipped (house systems undefined at polar moments)
```

## License

The integrated `horoskopos` application remains AGPL-3.0 because of its vendored upstream
libraries and active Swiss Ephemeris backend. The separately maintained `horoskopos_core`
component is MIT-licensed; its license is in `components/horoskopos-core/LICENSE`. The
application-level licensing obligations are not removed by the presence of the MIT core.
Upstream notices are in `LICENSES/`.
