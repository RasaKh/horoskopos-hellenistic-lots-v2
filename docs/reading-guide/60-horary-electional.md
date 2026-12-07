# 60 · Horary and electional

Use with `00`, `01`, `11`. Both use a chart for a moment other than birth:
horary = the moment a question is sincerely asked (and understood by the astrologer);
electional = choosing a future moment to begin something.

## 1. Horary workflow (Lilly-style)

1. **Chart** for the time and place the question is received: `Subject(...)` with that
   moment. Use whole-sign or Regiomontanus (classic for horary; `house_system="R"`).
2. **Considerations before judgment** (cautions, not prohibitions): ASC in the first
   ~3° (too early) or last ~3° (too late); Moon void of course (kerykeion
   `VoidOfCourseMoonFactory`, stellium `engines.voc`): "nothing comes of it" unless the
   question is about avoiding something; Moon in the via combusta (15° Libra – 15° Scorpio);
   Saturn in the 1st or 7th; kerykeion `HoraryIndicatorsFactory.from_subject` lists these.
3. **Significators**: querent = ASC lord (+ the Moon as co-significator); quesited = lord of
   the relevant house (7th partner, 10th job, 2nd money, 6th employee/illness, 4th property,
   5th child/pregnancy questions must be handled carefully, 11th hopes, 12th secret matters,
   8th the partner's money). Turn the chart for others' affairs (partner's job = 10th from 7th = 4th).
4. **Perfection**: does the querent's significator apply to the quesited's (or vice versa)
   by a major aspect that completes before either changes sign? Or translation /
   collection of light? (`11-medieval.md` §5). Reception improves the outcome; a
   malefic perfection or perfection without reception = "yes, but with difficulty".
5. **Obstacles**: prohibition, refranation, frustration; combustion of a significator;
   significator in the 12th/8th; afflicted Moon.
6. **Timing**: degrees to perfection converted to units by the sign quality and house:
   cardinal/angular = short units (days/weeks), mutable/succedent = medium (weeks/months),
   fixed/cadent = long (months/years). Always present as approximate.
7. **Answer format**: a clear yes/no/conditional with the 2–3 decisive testimonies, then
   nuance. Avoid horary on health, death, pregnancy, legal guilt, or other people's
   private behaviour; decline those or redirect.

## 2. Electional rules (choosing a start time)

Priorities (adjust to the purpose):
1. **Moon**: not void of course, increasing in light if growth is wanted, applying to a
   benefic, not in the via combusta, not combust, not conjunct the South Node.
2. **ASC and its lord**: strong (angular, direct, dignified, free of the beams), not
   maltreated; ASC not in the last degrees of a sign.
3. **The house of the matter and its lord** strong (10th for business launch, 7th for
   contracts/marriage, 2nd for purchases, 4th for property, 9th for travel/publishing).
4. **Benefics angular**, malefics cadent or well received; avoid the contrary malefic on
   angles or afflicting the Moon / ASC lord.
5. **Mercury** direct for contracts and communications (modern emphasis; traditional
   practice only penalises Mercury if it is a significator).
6. **Planetary day and hour** whose ruler fits the purpose (kerykeion
   `PlanetaryHoursFactory`, stellium electional `planetary_hours`).
7. Coordinate with the native's chart: avoid elections where transits hit the native's
   lord of the year badly; prefer the election ASC on a natal benefic or the natal ASC/MC.

Library: stellium `ElectionalSearch` (30+ predicates) scans time windows for conditions.
Return 2–3 candidate times with their trade-offs; real-world constraints win.
