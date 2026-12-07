# 20 · Modern psychological and evolutionary module

Use with `00` and `01`. Frame: Placidus (or Koch/Porphyry) houses from the fact sheet's
`modern.quadrant_houses`, ten planets, modern orbs (`modern.aspects_modern_orbs`), modern
co-rulers (Pluto/Scorpio, Uranus/Aquarius, Neptune/Pisces). Influences: Rudhyar, Liz Greene,
Stephen Arroyo, Robert Hand, Steven Forrest, Jeffrey Wolf Green (paraphrased).

## 1. Principles

- The chart describes **psychological dynamics and potentials**, not events. Language of
  choice and growth: "the challenge here is…", "you may find…".
- Every placement has a constructive and a shadow expression; describe both.
- Signs = style ("how"), planets = drives ("what"), houses = arenas ("where"),
  aspects = how drives talk to each other.

## 2. What to look at, in order

1. **Big three**: Sun (identity, purpose), Moon (emotional needs, security), ASC (approach
   to life, persona). Their elements and how they relate.
2. **Chart ruler** (modern ruler of the ASC sign) and its house.
3. **Angular planets** (near ASC, MC, DSC, IC within ~8°): the most visible energies.
4. **Tight aspects to the luminaries and personal planets** (≤3°), especially from Saturn
   and the outer planets.
5. **Aspect patterns** (below) and **stelliums** (3+ planets in a sign/house).
6. **Element & modality balance** (`balance`): emphasis and missing elements.
7. **Hemisphere/quadrant emphasis**: east (self-directed) vs west (other-oriented); above
   (public, outward) vs below (private, inward).
8. **Nodes** and **Chiron**, then asteroids if requested.

## 3. Aspect patterns (modern orbs)

| Pattern | Shape | Reading |
|---|---|---|
| Grand trine | three planets ~120° apart, one element | talent and ease; can mean complacency |
| T-square | opposition + both square a third (apex) | drive under pressure; apex planet is the outlet |
| Grand cross | two oppositions squaring | tension in all directions, high energy, need to balance |
| Yod (Finger of God) | two quincunxes to an apex + sextile | special adjustment, a "mission" theme at the apex |
| Kite | grand trine + opposition to one point | talent given a direction |
| Mystic rectangle | two oppositions linked by trines/sextiles | tension resolved through cooperation |
| Stellium | 3+ planets in a sign/house | concentration, specialisation |

Stellium (library) finds patterns: `engines.patterns.AspectPatternAnalyzer`.

## 4. Chart shapes (Marc Edmund Jones)

Bundle (all within ~120°: focus), bowl (half the chart: self-contained, mission), bucket
(bowl + a singleton "handle": the handle planet channels the chart), locomotive (empty
third: drive), seesaw (two groups opposite: balancing), splash (spread: versatility),
splay (irregular clusters: individualism). Stellium `utils.chart_shape`.

## 5. Outer planets

Generational by sign; personal when:
- on an angle (±5–8°), conjunct/opposite/square a luminary or chart ruler (≤3–5°),
- or the ruler of the ASC/MC by modern rulership.

Uranus: individuality, disruption, sudden insight, need for freedom.
Neptune: imagination, compassion, idealism, blurring, escapism.
Pluto: intensity, power issues, depth psychology, crisis and renewal.

## 6. Retrogrades, interceptions, Moon phase

- Retrograde personal planets: internalised, reflective, delayed or revisited expression.
- Intercepted signs (quadrant houses): a sign fully inside a house without a cusp; its
  themes are harder to access. Only in quadrant systems.
- Lunation phase (`lunation.phase`, Rudhyar's eight): new (instinctive start), crescent
  (struggle to establish), first quarter (crisis in action), gibbous (refinement),
  full (awareness, relationship), disseminating (sharing), last quarter (crisis in
  consciousness, reorientation), balsamic (release, visionary).

## 7. Evolutionary astrology (label it as such)

- **South Node**: familiar patterns, inherited skills, the comfortable default.
- **North Node**: growth direction, unfamiliar but fulfilling.
- Read the nodes' signs, houses, rulers and planets aspecting them (squares to the nodes
  = "skipped steps"). Pluto's house/sign = deep drive and wound; its polarity point
  (opposite) = growth.
- This is a narrative framework; present it as one lens, never as a past-life fact.

## 8. Psychological significators by topic

| Topic | Look at |
|---|---|
| Self-image, vitality | Sun, ASC, chart ruler, 1st |
| Emotional needs, home | Moon, 4th, IC, Cancer emphasis |
| Thinking, learning | Mercury, 3rd, 9th, air emphasis |
| Love style, values | Venus, 5th, 7th, Libra/Taurus emphasis |
| Desire, anger, sexuality | Mars, Pluto, 8th |
| Growth, belief | Jupiter, 9th |
| Fear, maturity, mastery | Saturn, 10th, Capricorn |
| Change, freedom | Uranus, 11th |
| Ideals, spirituality, illusion | Neptune, 12th |
| Wounds and healing | Chiron |

## 9. Modern pitfalls

- Treating sun-sign generalities as a reading.
- Stacking many soft placements into flattery; state the tensions too.
- Fatalistic outer-planet language ("Pluto will destroy…"): describe processes.
- Using out-of-sign aspects without noting they are weaker / disputed.
