# 70 · Vedic (Jyotish) orientation

Use with `00`, `01`. horoskopos supports the sidereal zodiac (many ayanamsas), whole-sign
houses and nakshatras (kerykeion). It does **not** compute Vimshottari or other dashas,
divisional charts (D9 navamsa etc.), shadbala, or yogas. Never invent those values;
say they are not computed, or describe the method in general terms only.

## Setup

- `Subject(..., zodiac="sidereal", ayanamsa="LAHIRI", house_system="W")`. Lahiri
  (Chitrapaksha) is the Indian government standard; KP uses Krishnamurti; Raman is
  older South Indian practice. Sidereal positions are ~24° earlier than tropical today.
- Nine grahas: Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu (North Node),
  Ketu (South Node). Outer planets are not used.
- Lagna (ascendant) = 1st bhava; bhavas are whole signs.

## Core doctrine (summary)

- **Dignity**: exaltation (with deep-exaltation degrees), moolatrikona, own sign, friend's /
  neutral / enemy's sign (Parashari natural friendships), debilitation.
- **Aspects (graha drishti)**: every graha aspects the 7th sign from itself; Mars also the
  4th and 8th, Jupiter the 5th and 9th, Saturn the 3rd and 10th (Rahu/Ketu by some
  schools like Jupiter). This is different from Western sign aspects.
- **House groups**: kendras (1, 4, 7, 10: strength), trikonas (1, 5, 9: fortune),
  dusthanas (6, 8, 12: difficulty), upachayas (3, 6, 10, 11: improve with time).
- **Lords**: lords of kendras and trikonas combining = raja yoga (status); lords of
  dusthanas in dusthanas = viparita raja yoga (rise through adversity), etc.
- **Karakas**: Sun soul/father, Moon mind/mother, Mars siblings/courage, Mercury
  intellect, Jupiter wisdom/children/teacher, Venus spouse/pleasure, Saturn longevity/work.
- **Nakshatras**: 27 lunar mansions of 13°20′, each with a lord (the dasha sequence starts
  from the Moon's nakshatra lord) and four padas. Kerykeion: `calculate_nakshatra=True`.

## Timing (not computed; describe only)

Vimshottari dasha: a 120-year cycle (Ketu 7, Venus 20, Sun 6, Moon 10, Mars 7, Rahu 18,
Jupiter 16, Saturn 19, Mercury 17), starting from the Moon's nakshatra lord, with the
balance at birth from the Moon's position in that nakshatra. Gochara (transits) are read
from the Moon sign as well as the lagna; Sade Sati = Saturn transiting the 12th, 1st and
2nd from the natal Moon (~7.5 years).

If the user wants dashas, say the library does not compute them yet; give the general
method or suggest dedicated Jyotish software. Do not mix Western time lords into a Vedic
reading without saying so.
