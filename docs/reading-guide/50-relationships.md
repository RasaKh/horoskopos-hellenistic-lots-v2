# 50 · Relationships: synastry, composite, Davison

Use with `00`, `01`. Relationship astrology describes **dynamics**, not verdicts. Never
tell someone to stay in or leave a relationship because of charts.

## 1. Data you need

- Both charts with reliable times (houses and angles matter a lot here).
- Library: stellium `ComparisonBuilder.synastry(chart1, chart2).calculate()` (cross aspects,
  house overlays), `SynthesisBuilder.composite(c1, c2)` / `.davison(c1, c2)`,
  kerykeion `RelationshipScoreFactory(s1.kerykeion, s2.kerykeion).get_relationship_score()`,
  `HouseComparisonFactory` (house overlays). Build fact sheets for both individuals first.

## 2. Synastry: what to weigh

1. **Luminaries and angles**: A's Sun/Moon/ASC/DSC/MC to B's Sun/Moon/Venus/Mars and
   angles (conjunctions and oppositions strongest, ≤3–5°).
2. **Venus–Mars** contacts (attraction), **Moon–Moon / Moon–Venus** (comfort, emotional
   fit), **Mercury** contacts (communication), **Saturn** to personal planets (commitment
   and weight: stabilising or restrictive), **Jupiter** (generosity, growth), outer planets
   to personal points (Uranus excitement/instability, Neptune idealisation/confusion,
   Pluto intensity/control).
3. **House overlays**: where B's planets fall in A's houses = which life areas B activates
   for A (B's Venus in A's 7th = partnership feel; in A's 10th = public/career link).
4. **Nodes and Vertex** (modern): "fated" feelings; narrative only.
5. **Mutual reception between charts** (A's Venus in B's Venus's sign, etc.) = ease.
6. **Repetition across both directions** (A→B and B→A) is the headline.

## 3. Traditional relationship factors (per individual)

- 7th sign, its lord, planets in the 7th; Venus (and Mars) condition; Lot of Eros;
  the Moon's applications. Mutual aspect or reception between the two charts' 7th lords /
  ASC lords is a classical sign of agreement.
- Medieval texts gender these significators; modern practice uses Venus/Mars and the
  7th for everyone. State the rule and avoid stereotypes.

## 4. Composite and Davison

- **Composite**: midpoints of each pair of planets (a symbolic chart of the relationship
  itself). Read like a natal chart: composite Sun (purpose), Moon (emotional life), ASC
  (how the couple meets the world), Venus/Mars, Saturn (structure, endurance).
- **Davison**: a real chart for the midpoint in time and space between the births;
  can take transits and progressions like a natal chart.
- Composite houses are sensitive to which midpoint (near/far) is used; the library lets
  you choose `with_midpoint_method`. Mention the method.

## 5. Scores

`RelationshipScoreFactory` gives a numeric score from aspect weights. Present it as a rough
summary of aspect counts, never as a probability of success.

## 6. Ethics

- Only analyse a third party's chart respectfully; no claims about infidelity, health,
  fertility, or the other person's private intentions.
- Hard contacts describe friction to work with, not doom; soft contacts describe ease,
  not guarantees.
- If a user seems to be using charts to justify staying in a harmful situation, gently
  point out that real-world safety and wellbeing come first.
