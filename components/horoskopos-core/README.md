# horoskopos-core (MIT)

A permissively licensed astronomy core for horoskopos:
- **`horoskopos_core.ephem`**: reader for HEPH1. HEPH1 is our own compressed form of JPL DE441 and JPL small-body data (public domain). Planets are kept within 0.0006″ of DE441.
- **`horoskopos_core.apparent`**: apparent geocentric ecliptic and equatorial positions, built on ERFA (BSD).
- **`c/`**: `libheph`, a C11 reader (0.2–1.5 µs per position), tested under AddressSanitizer, UBSan, ThreadSanitizer, Valgrind and fuzzing; see `c/README.md`.
- **`tools/build_ephem.py`**: the compressor. Needs the DE441 SPK files and `jplephem`.

Written from published methods only. Swiss Ephemeris (AGPL) is used solely as an external reference in tests. See `docs/ephemeris-format.md` for the format, accuracy tables and known differences.

Data comes as modular files: per group (planets, asteroids, centaurs), one lite file (1500–2500), one core file (1000–3000), and 1,000-year bolt-on tiles out to the data limits (planets −13200 to 17191). Load any combination:

```python
from horoskopos_core import Ephemeris
from horoskopos_core.apparent import apparent, longitude_speed
eph = Ephemeris("dist/")                       # or specific files, e.g. the lite ones
a = apparent(eph, "mars", 2460000.5)          # TT Julian date
a.lon, a.lat, a.dist, a.ra, a.dec
apparent(eph, "chiron", 2460000.5).lon
eph.coverage("ceres")                          # [(jd_start, jd_end)]
```

Still to come: ΔT (UT→TT), lunar nodes and Lilith, fixed stars, house systems and ayanamsas. 
