# 41 · Places: relocation, astrocartography, where to be

Use with `00`, `01`. Location changes **angles and houses**, never planet positions or
aspects between planets. A natal promise does not disappear by moving; relocation
changes which parts of the chart are emphasised in daily life.

## 1. Relocated chart

- Same birth instant (UTC), new coordinates: `Subject.relocated(lat, lon)` or kerykeion
  `RelocatedChartFactory.relocate(...)`.
- Compare natal vs relocated: new rising sign and chart ruler, planets that become angular
  (within ~5° of ASC/MC/DSC/IC, or in whole-sign houses 1/10/7/4), and which houses the
  key planets move into.
- Rules of thumb:
  - Benefics (esp. the benefic of sect) angular in the relocated chart = easier, visible support.
  - The malefic contrary to sect angular = that place makes its themes louder.
  - A well-dignified chart ruler in the relocated 1st/10th = feeling capable there.
  - Career: relocated MC sign and planets near it. Home/roots: IC. Relationships: DSC.
- Traditional caveat: many traditional astrologers hold that the natal chart's houses stay
  the native's houses for life and relocation only modifies; modern practice gives
  relocation more weight. Say which view you are using.

## 2. Astrocartography (Jim Lewis, ACG)

- Lines on the map where a planet was rising (ASC line), setting (DSC), culminating (MC)
  or anti-culminating (IC) at birth. Library: kerykeion
  `AstroCartographyFactory.compute(subject.kerykeion, step=1.0, planets=[...])`.
- Influence is strongest within ~300–500 km of a line (authors differ; MC/IC lines are
  meridians, ASC/DSC lines curve).
- Meanings combine planet × angle: Venus MC = recognition through art, charm, pleasant
  public life; Saturn ASC = seriousness, burdens, discipline; Jupiter DSC = beneficial
  partners; Mars IC = conflict or energy at home; Sun MC = visibility, leadership; Moon IC
  = feeling at home; Uranus = disruption/innovation; Neptune = inspiration/confusion;
  Pluto = intensity/power struggles.
- Parans (latitude crossings) and local space lines exist in other software; the library
  does not compute them. Do not invent them.

## 3. Choosing a place for a goal

1. Define the goal → angle: career = MC; self/health/new start = ASC; partnership = DSC;
   home/family/property = IC.
2. Find places where the relevant natal significators (house lord, natural ruler, benefic of
   sect, chart ruler) become angular, and where the contrary malefic does not.
3. Check the relocated chart's condition of the chart ruler and of the goal's house lord.
4. Optional: check the forecast's transits/eclipses to the relocated angles for the planned
   period.
5. Present 2–3 options with trade-offs. Practical realities (visas, language, work, cost,
   safety, family) always outrank chart factors; say so.

## 4. Solar-return location ("birthday travel")

- Casting the solar return for where you are at the birthday changes the return's angles
  (not its planets). Some practitioners deliberately travel so that benefics fall on the
  return angles for the coming year.
- Library: `forecast(s, start, end, location=(lat, lon))` casts returns there; compare
  several candidate locations by their return ASC sign (and its natal house), angular planets
  and return chart ruler.
- Disclose that the effect is debated even among astrologers.

## 5. Mundane location

For questions about a city or country's prospects, see `61-mundane.md` (ingress charts,
foundation charts). A personal chart's relocation and a place's own chart are different things.
