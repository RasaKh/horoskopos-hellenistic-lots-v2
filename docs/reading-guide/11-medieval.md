# 11 · Medieval / Renaissance module (Persian–Arabic, Bonatti, Lilly)

Use with `00`, `01`, ideally `10`. This layer adds degree-based aspect doctrine with
orbs and application, numeric dignity scoring, almutens, and the horary toolset.

## 1. Aspects by degree (moieties)

- Each planet has an orb; two planets "join" when their distance from an exact aspect is
  within the **sum of their half-orbs (moieties)**: Sun 7.5, Moon 6, Mercury 3.5, Venus 3.5,
  Mars 3.75, Jupiter 4.5, Saturn 4.5 (Lilly-style; authors vary slightly).
- The fact sheet's `aspects_by_degree_moiety` applies this. Out-of-sign contacts exist in
  this frame for most medieval authors, but are weaker; mention them as such.
- **Application** is everything: a faster planet applying to a slower one = the matter is
  coming; separating = it has passed. The Moon's next application describes what develops.

## 2. Essential dignity scoring (Lilly)

| Dignity | Points | Debility | Points |
|---|---|---|---|
| Domicile | +5 | Detriment | −5 |
| Exaltation | +4 | Fall | −4 |
| Triplicity (sect lord) | +3 | Peregrine (no dignity at all) | −5 |
| Bound / term | +2 | | |
| Face / decan | +1 | | |

The fact sheet reports `lilly_score` with Dorothean triplicities by default
(`triplicity_secondary` = a non-sect triplicity lord: not peregrine, no points).
Scores rank; they are not percentages. Compare planets within one chart only.

**Peregrine** planets act like wanderers: they work for whoever hosts them. Read their
domicile lord's condition and whether host and guest are in aspect.

## 3. Accidental dignity (Lilly-style table, values vary between editions)

| Condition | Typical score |
|---|---|
| In 1st or 10th house | +5 |
| In 4th, 7th, 11th | +4 |
| In 2nd, 5th | +3 |
| In 9th | +2 |
| In 3rd | +1 |
| In 6th, 8th | −2 |
| In 12th | −5 |
| Direct / swift | +4 / +2 |
| Retrograde / slow | −5 / −2 |
| Cazimi | +5 |
| Combust / under the beams | −5 / −4 |
| Partile conjunction with Jupiter or Venus | +5 |
| Partile conjunction with Saturn or Mars | −5 |
| Conjunct North Node / South Node | +4 / −4 |
| Besieged (enclosed) by malefics | −5 |
| Conjunct Regulus / Spica | +6 / +5 |
| Conjunct Algol (within 5°) | −5 |
| Moon increasing / decreasing in light | +2 / −2 |

Stellium's `AccidentalDignityComponent` computes a version of this; the fact sheet gives
the raw conditions (house, speed, retrograde, solar phase, enclosure, node contact).
Prefer qualitative statements ("strong by angularity, weakened by retrogradation").

## 4. Almutens and the "master of the chart"

- **Almuten of a degree**: the planet with the most essential-dignity points at that degree.
- **Almuten figuris** (ruler of the nativity): the planet with the most points over the
  Sun, Moon, ASC, Fortune and the prenatal lunation (some add MC). It describes the native's
  dominant manner. Library: kerykeion `DominantsFactory` (strategies: almuten figuris,
  elemental, modern), stellium `engines.almuten`.
- **Final dispositor** (`dispositors.final_dispositors`): if one planet ends every chain,
  it is a quiet chief. A mutual loop (e.g. Sun↔Mercury) means two planets share control.

## 5. Reception and perfection (also used in natal work)

- **Reception**: an applying planet in the domicile/exaltation of the planet it applies to
  is received; the receiver is well disposed to the applier's matter.
- **Perfection** (things coming about): by direct application; by **translation of light**
  (a faster planet separates from one and applies to another, carrying the matter);
  by **collection of light** (a slower planet receives applications from both).
- **Obstacles**: prohibition (a third planet perfects first), refranation (a planet turns
  retrograde before perfecting), frustration, abscission, and the Moon being void of course.

## 6. Temperament (Lilly / Ptolemaic)

Combine qualities (hot/cold, wet/dry) of: ASC sign and its lord, planets in the 1st, the
Moon's sign and phase, the Sun's season, and the lord of the nativity. Dominant
combination = choleric (hot-dry), sanguine (hot-wet), melancholic (cold-dry),
phlegmatic (cold-wet). Stellium has `Temperament`; kerykeion `dominants` (elemental).
State it as a classical typology, not a personality diagnosis.

## 7. Further tools

- **Antiscia / contra-antiscia** (stellium `components.antiscia`): mirror points around
  0° Cancer–0° Capricorn (antiscia) and 0° Aries–0° Libra (contra-antiscia); a planet on
  another's antiscion acts like a hidden conjunction (contra = hidden opposition).
- **Arabic parts** beyond the seven Hermetic lots (stellium `ArabicPartsCalculator`,
  25+): marriage, father, mother, children, etc. Use one part only for its specific topic,
  and only if the part's lord also testifies; never stack parts.
- **Planetary hours / days** (kerykeion `PlanetaryHoursFactory`, stellium electional):
  for elections and horary context.
- **Fixed stars** within 1°: see `01`.

## 8. Medieval natal checklist

1. Lord of the nativity (almuten figuris) and chart ruler: agree or conflict?
2. Strongest and weakest planets by combined essential + accidental condition.
3. House lords: placement, condition, aspect to their houses, receptions.
4. The Moon's separations (past) and applications (future), and their receptions.
5. Significators of each asked-about topic (house lord, natural ruler, part) and whether
   they perfect with the chart ruler (by aspect, translation, collection).
6. Then timing via profections, firdaria, solar revolutions and directions (`40`).
