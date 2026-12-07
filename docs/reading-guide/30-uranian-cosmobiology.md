# 30 · Uranian astrology and Cosmobiology (Witte, Ebertin)

Use with `00` and `01`. Frame: midpoints, hard angles on a 90° dial, solar arcs. The fact
sheet's `uranian_midpoints` lists every point standing on another pair's midpoint
(0°, 45°, 90°, 135°, 180°; orb ≤1.5°).

## 1. Concepts

- **Midpoint A/B**: the halfway point between A and B (nearer side). It "contains" the
  combined meaning of A and B.
- **Planetary picture**: C = A/B (C on the midpoint, or at 45°/90°/135°/180° from it).
  Read as "A combined with B, expressed through / triggered by C".
- **90° dial**: folds the zodiac so all multiples of 45° coincide; hard aspects become
  conjunctions. Hamburg school adds 22.5° (the 16th harmonic) for fine work.
- **Personal points**: ASC (environment, others' view), MC (ego, aims, the "I"),
  Sun (vitality, men in a woman's chart in old texts), Moon (feelings, women),
  Node (connections, alliances), Aries point 0° (the world, publicity).

## 2. Orbs

- Natal pictures: ≤1.5° (≤1° tight). The fact sheet sorts by orb; lead with ≤0.5°.
- Directions / transits to midpoints: ≤1°; solar arc 1° ≈ 1 year.

## 3. How to read

1. Start with pictures involving MC, ASC, Sun, Moon, Node (they personalise).
2. Read the midpoint pair first (the theme), then the planet on it (the expression).
3. Group repeated factors: if Mars, Uranus and MC keep appearing together, that triad is
   a signature (e.g. MC = Mars/Uranus: sudden, forceful action as part of identity).
4. Mention at most 5–8 pictures in a natal reading; the list is long by design.

## 4. Keyword sketch (paraphrased from Cosmobiology usage)

| Pair | Theme |
|---|---|
| Sun/Moon | the relationship principle, inner union, partnership |
| Sun/Jupiter | success, health, recognition |
| Sun/Saturn | restraint, seriousness, separation from men/father |
| Moon/Venus | tenderness, feminine love |
| Venus/Mars | erotic love, attraction, creativity |
| Venus/Jupiter | happiness in love, enjoyment, abundance |
| Mars/Saturn | blocked energy, hardship, endurance (traditionally also danger; do not predict harm) |
| Mars/Uranus | sudden action, accidents (do not predict), innovation, impulsiveness |
| Jupiter/Saturn | changing fortune, perseverance, philosophy |
| Jupiter/Uranus | sudden luck, inventive optimism |
| Jupiter/Neptune | idealism, speculation, inspiration (or loss through it) |
| Jupiter/Pluto | drive for power, big plans, organisational force |
| Saturn/Neptune | uncertainty, chronic worries, renunciation |
| Uranus/Neptune | the unconscious, intuition, mysticism |
| Neptune/Pluto | collective transformation, spiritual forces |
| MC/ASC | the individual in their surroundings |
| Node/anything | alliances and contacts of that kind |

These are compressed cues. Phrase readings as tendencies; many classic Cosmobiology
delineations are blunt (illness, separation, accidents); never repeat those as predictions.

## 5. Timing in this school

Solar arc directions (all points move by the progressed Sun's arc ≈ 1°/year) to midpoints
and personal points, transits of slow planets to midpoints. Library: `forecast()` reports
solar-arc conjunction/square/opposition to angles, lights and the chart ruler; extend with
stellium `engines.directions` for full arc work.

## 6. Hamburg school extras

Stellium's `ChartBuilder.with_uranian()` adds the eight Hamburg hypothetical points
(Cupido, Hades, Zeus, Kronos, Apollon, Admetos, Vulkanus, Poseidon). Only use them when the
user asks for Hamburg-school work; they are not astronomical bodies.
