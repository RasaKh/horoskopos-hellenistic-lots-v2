# Ephemeris core status and migration boundary

Status: 2026-12-07

## What changed in this update

The newer `horoskopos-core` source tree has been incorporated into the larger
`horoskopos` distribution as the importable `horoskopos_core` package. Its MIT license,
HEPH1 format documentation, C implementation, tests, build tools and packaged `.heph`
data are retained. The root build now discovers both Python packages and declares the
core's NumPy/ERFA runtime dependencies.

## Two distinct layers currently coexist

- `horoskopos_core.Ephemeris` reads HEPH1 files containing DE441-derived planetary and
  small-body data. `horoskopos_core.apparent` computes apparent geocentric positions
  from TT Julian dates using ERFA.
- `horoskopos.Subject` remains the integrated astrology API. Its canonical positions,
  houses, angles, nodes, Lilith and adapter configuration still use `horoskopos._swe`.
  The forecast, lunation and traditional modules therefore continue to consume the
  existing `Subject` contract.

These are not interchangeable engines yet. The new core README explicitly lists
ΔT/UT-to-TT, lunar nodes and Lilith, fixed stars, house systems and ayanamsas as future
work. It also currently exposes geocentric apparent positions, not all perspective and
position modes represented by `Settings`.

## Requirements before switching `Subject`

1. Define and implement UT↔TT/ΔT policy, including historical/future validity and
   uncertainty handling.
2. Implement houses and angles with the existing 26-system API, polar behavior and
   explicit fallback semantics.
3. Implement or deliberately scope true/mean nodes, Lilith variants, fixed stars,
   sidereal modes/ayanamsas, topocentric/heliocentric/barycentric positions, and the
   existing speed/retrograde conventions.
4. Add a backend abstraction without changing public `Position`, `Settings` or
   `Subject` semantics.
5. Cross-validate against DE441 truth and the existing Swiss Ephemeris results over
   representative dates, edge-of-coverage dates, polar charts, and all supported
   settings. Differences must be measured and documented, not assumed away.
6. Only then change the canonical backend and update adapter/capability claims.

Until those conditions are met, the new core is available for direct use and testing,
while the integrated astrology package remains behaviorally unchanged. This is an
intentional staged migration, not a claim that the entire astrology stack has already
moved off Swiss Ephemeris.
