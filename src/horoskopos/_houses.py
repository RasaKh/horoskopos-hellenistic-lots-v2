"""The one house-placement rule every engine uses.

Kerykeion's ``get_planet_house`` is the only implementation of the three that is
correct when cusps run backwards (inside the polar circles, Horizon near the
equator, Polich-Page at high latitude), go non-monotonic, or coincide. Stellium's
four house finders and Immanuel's one assume forward arcs: at 69.6 N Stellium
silently returns house 1 and Immanuel raises KeyError. ``tools/vendor.py`` routes
all of them here.
"""

from __future__ import annotations


def house_index(longitude: float, cusps) -> int:
    """1-based house number for ``longitude`` given 12 cusp longitudes."""
    from horoskopos._vendor.kerykeion.utilities.core import _HOUSE_NAMES_TUPLE, get_planet_house

    cusps = list(cusps)
    if len(cusps) != 12:
        raise ValueError(f"house_index needs 12 cusps, got {len(cusps)}")
    return _HOUSE_NAMES_TUPLE.index(get_planet_house(longitude % 360.0, cusps)) + 1
