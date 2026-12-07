"""Feature registry: every capability of the merged library, who implements it, which is canonical.

Entry points are "module:attribute" relative to ``horoskopos`` (vendored engines live
under ``_vendor``). ``tests/test_capabilities.py`` imports every one of them, so this
table cannot drift from the code.

Canonical choice rule: the core layer (``horoskopos.subject``) for anything all engines
share at the numeric level; otherwise the most complete implementation, noted in ``why``.
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass

K, S, I, CORE = "kerykeion", "stellium", "immanuel", "core"


@dataclass(frozen=True)
class Capability:
    name: str
    category: str
    impls: dict  # engine -> "module:attr"
    canonical: str
    why: str = ""

    def resolve(self, engine: str | None = None):
        engine = engine or self.canonical
        mod, _, attr = self.impls[engine].partition(":")
        obj = importlib.import_module(f"horoskopos.{mod}")
        for part in filter(None, attr.split(".")):
            obj = getattr(obj, part)
        return obj


def _c(name, cat, canonical, why="", **impls):
    impls = {e: p for e, p in impls.items()}
    return Capability(name, cat, impls, canonical, why)


k = lambda p: f"_vendor.kerykeion{p}"   # noqa: E731
s = lambda p: f"_vendor.stellium{p}"    # noqa: E731
i = lambda p: f"_vendor.immanuel{p}"    # noqa: E731

CAPABILITIES: list[Capability] = [
    # ---------------------------------------------------------------- core positions
    _c("Planet / point positions", "core", CORE, "one engine, every convention explicit in Settings",
       core="subject:Subject.positions", kerykeion=k(":AstrologicalSubjectFactory"),
       stellium=s(":ChartBuilder"), immanuel=i(".charts:Natal")),
    _c("House systems (all 26 libswe letters + planet-on-first)", "core", CORE,
       "kerykeion 23, stellium 17, immanuel 13 + planet-on-first; core takes the union",
       core="subject:Subject.houses", kerykeion=k(".schemas.literals:HousesSystemIdentifier"),
       stellium=s(".engines.houses:HOUSE_SYSTEM_CODES"), immanuel=i(".tools.sweph:_SWE")),
    _c("Angles: ASC, MC, DSC, IC, Vertex, East Point, ARMC", "core", CORE,
       core="subject:Subject.angles", kerykeion=k(":AstrologicalSubjectFactory"),
       stellium=s(":ChartBuilder"), immanuel=i(".charts:Natal")),
    _c("Sidereal zodiac / ayanamsas", "core", CORE,
       "core: every libswe SIDM; kerykeion ~40; stellium 9; immanuel tropical only",
       core="subject:Settings", kerykeion=k(".schemas.literals:SiderealMode"),
       stellium=s(".core.ayanamsa:AYANAMSA_REGISTRY")),
    _c("Perspectives: geo / topo / helio / barycentric", "core", CORE,
       core="subject:Settings", kerykeion=k(".schemas.literals:PerspectiveType"),
       stellium=s(".core.builder:ChartBuilder.with_heliocentric")),
    _c("Asteroids, centaurs, TNOs, Uranian points", "core", S, "builder toggles for each group",
       stellium=s(".core.builder:ChartBuilder.with_tnos"), kerykeion=k(".schemas.literals:AstrologicalPoint"),
       immanuel=i(".settings:Config")),
    _c("Fixed stars", "core", S, "tiered registry + royal stars; kerykeion adds discovery search",
       stellium=s(".components.fixed_stars:FixedStarsComponent"),
       kerykeion=k(":FixedStarDiscoveryFactory")),
    _c("Speculum, Gauquelin sectors, local space, nutation", "core", K,
       kerykeion=k(".primary_directions.factory:SpeculumEntryModel"), stellium=s(".engines.directions")),
    _c("Unknown birth time charts", "core", S, stellium=s(".core.builder:ChartBuilder.with_unknown_time")),
    _c("Draconic / declination / out-of-bounds", "core", S, stellium=s(".core.models:CalculatedChart")),

    _c("Traditional doctrine: sign/degree aspect modes, aversion, overcoming, sect, halb/hayz", "core", CORE,
       "horoskopos layer; sign-based (Hellenistic) or moiety/modern degree orbs, out-of-sign flagged",
       core="traditional:Traditional.aspects"),
    _c("Solar phase (cazimi, combust, under beams, heliacal change), bonification/maltreatment, enclosure",
       "core", CORE, core="traditional:Traditional.testimonies"),
    _c("Hermetic lots (Fortune, Spirit, Eros, Necessity, Courage, Victory, Nemesis)", "core", CORE,
       core="traditional:Traditional.lots", stellium=s(".components.arabic_parts:ArabicPartsCalculator")),
    _c("LLM fact sheet (Markdown/JSON) with birth-time sensitivity", "output", CORE, core="facts:build_facts"),
    _c("Unified forecast timeline with convergence windows", "predictive", CORE, core="forecast:forecast"),
    _c("Lunations vs natal chart (axis, contacts, lunation chart, time lords), phase returns, progressed lunation",
       "events", CORE, core="lunations:lunations", kerykeion=k(":LunationFinderFactory"),
       immanuel=i(".tools.transit:next_new_moon")),
    _c("Relocated chart (same instant, new place)", "predictive", CORE, core="subject:Subject.relocated",
       kerykeion=k(":RelocatedChartFactory")),

    # ---------------------------------------------------------------- aspects & points
    _c("Ecliptic aspects (major, minor, harmonic)", "aspects", S, "pluggable orb engines",
       stellium=s(".engines.aspects:ModernAspectEngine"), kerykeion=k(":AspectsFactory"),
       immanuel=i(".reports.aspect:all_by_object")),
    _c("Orb models (simple / luminary / per pair)", "aspects", S, stellium=s(".engines.orbs:SimpleOrbEngine"),
       kerykeion=k(".aspects.orb_utils")),
    _c("Declination aspects (parallel / contraparallel)", "aspects", S,
       stellium=s(".core.builder:ChartBuilder.with_declination_aspects")),
    _c("Aspect patterns (grand trine, T-square, yod, stellium…)", "aspects", S,
       stellium=s(".engines.patterns:AspectPatternAnalyzer"), immanuel=i(".reports.pattern:aspect_patterns"),
       kerykeion=k(":StelliumModel")),
    _c("Mundane (house-space) aspects", "aspects", K, kerykeion=k(":MundaneAspectFactory")),
    _c("Midpoints and midpoint trees", "aspects", S, stellium=s(".components.midpoints:MidpointCalculator"),
       kerykeion=k(":MidpointFactory"), immanuel=i(".tools.midpoint:all")),
    _c("Antiscia / contra-antiscia", "aspects", S, stellium=s(".components.antiscia:AntisciaCalculator")),
    _c("Arabic parts / lots (25+, sect-aware)", "aspects", S,
       stellium=s(".components.arabic_parts:ArabicPartsCalculator"), immanuel=i(".tools.part")),

    # ---------------------------------------------------------------- dignity & strength
    _c("Essential dignities", "dignity", S, "sect-aware triplicities; immanuel = astro.com scoring",
       stellium=s(".engines.dignities:TraditionalDignityCalculator"),
       kerykeion=k(".dignities.factory"), immanuel=i(".reports.dignity")),
    _c("Accidental dignities", "dignity", S, stellium=s(".components.dignity:AccidentalDignityComponent")),
    _c("Mutual receptions", "dignity", K, kerykeion=k(":MutualReceptionsFactory"), stellium=s(".engines.dignities:MutualReceptionAnalyzer")),
    _c("Dispositor chains / final dispositor", "dignity", S, stellium=s(".engines.dispositors")),
    _c("Almuten figuris & chart dominants", "dignity", K, "3 strategies: almuten, elemental, modern",
       kerykeion=k(":DominantsFactory"), stellium=s(".engines.almuten")),
    _c("Triplicity lords", "dignity", K, kerykeion=k(":TriplicityLordsModel")),
    _c("Weightings: elements, modalities, quadrants, hemispheres", "dignity", I,
       immanuel=i(".reports.weighting"), kerykeion=k(":ElementDistributionModel")),
    _c("Sect analysis", "dignity", S, stellium=s(":analyze_sect")),
    _c("Temperament", "dignity", S, stellium=s(":Temperament")),
    _c("Chart shape & chart ruler", "dignity", S, stellium=s(".utils.chart_shape"), immanuel=i(".reports.pattern:chart_shape")),
    _c("Moon phase details", "dignity", K, kerykeion=k(":MoonPhaseDetailsFactory"), stellium=s(":PhaseData")),

    # ---------------------------------------------------------------- relationships
    _c("Synastry (bi-wheel, cross aspects)", "relationship", S, stellium=s(":ComparisonBuilder"),
       kerykeion=k(":ChartDataFactory"), immanuel=i(".charts:Natal")),
    _c("Composite (midpoint) chart", "relationship", S, stellium=s(":SynthesisBuilder"),
       kerykeion=k(":CompositeSubjectFactory"), immanuel=i(".charts:Composite")),
    _c("Davison chart", "relationship", S, stellium=s(":SynthesisBuilder")),
    _c("House overlays", "relationship", K, kerykeion=k(":HouseComparisonFactory"), stellium=s(":HouseOverlay")),
    _c("Relationship score", "relationship", K, kerykeion=k(":RelationshipScoreFactory")),

    # ---------------------------------------------------------------- predictive
    _c("Transit snapshot", "predictive", S, stellium=s(":ComparisonBuilder"),
       kerykeion=k(":ChartDataFactory"), immanuel=i(".charts:Transits")),
    _c("Transit timeline / event search", "predictive", S, "orb entry/exit windows",
       stellium=s(".engines.search"), kerykeion=k(":TransitsTimeRangeFactory"),
       immanuel=i(".tools.transit:next_aspect_to")),
    _c("Secondary progressions", "predictive", I, "3 MC methods: Naibod, solar arc, daily houses",
       immanuel=i(".charts:Progressed"), kerykeion=k(":SecondaryProgressionFactory"),
       stellium=s(".utils.progressions")),
    _c("Solar arc directions", "predictive", K, kerykeion=k(":SolarArcFactory"), stellium=s(".engines.directions")),
    _c("Primary directions", "predictive", S, "zodiacal + mundo, 3D modelling",
       stellium=s(".engines.directions"), kerykeion=k(":PrimaryDirectionsFactory")),
    _c("Returns (solar, lunar, planetary)", "predictive", S, stellium=s(":ReturnBuilder"),
       kerykeion=k(":PlanetaryReturnFactory"), immanuel=i(".charts:SolarReturn")),
    _c("Profections", "predictive", S, stellium=s(":ProfectionEngine"), kerykeion=k(":ProfectionsFactory")),
    _c("Zodiacal releasing", "predictive", S, stellium=s(".engines.releasing"),
       kerykeion=k(":ZodiacalReleasingFactory")),
    _c("Firdaria", "predictive", S, stellium=s(":FirdariaTimeline"), kerykeion=k(":FirdariaFactory")),
    _c("Length of life (hyleg, alcocoden)", "predictive", S, stellium=s(":LengthOfLifeResult")),
    _c("Relocated chart", "predictive", K, kerykeion=k(":RelocatedChartFactory")),
    _c("Astrocartography lines", "predictive", K, kerykeion=k(":AstroCartographyFactory")),

    # ---------------------------------------------------------------- sky events
    _c("Sign ingresses", "events", K, kerykeion=k(":SignIngressFactory"),
       immanuel=i(".tools.transit:next_sign_ingress")),
    _c("Retrograde stations & shadow periods", "events", K, kerykeion=k(":RetrogradeStationFactory"),
       immanuel=i(".tools.transit:next_retrograde_station")),
    _c("Lunations (new / full moon)", "events", K, kerykeion=k(":LunationFinderFactory"),
       immanuel=i(".tools.transit:next_new_moon")),
    _c("Eclipses", "events", K, kerykeion=k(":EclipseFactory"), immanuel=i(".tools.transit:next_solar_eclipse")),
    _c("Occultations", "events", K, kerykeion=k(":OccultationFactory")),
    _c("Heliacal risings / settings", "events", K, kerykeion=k(":HeliacalFactory")),
    _c("Planetary phenomena (elongation, phase, magnitude)", "events", K, kerykeion=k(":PlanetaryPhenomenaFactory")),
    _c("Planetary nodes & apsides", "events", K, kerykeion=k(":PlanetaryNodesFactory")),
    _c("Void-of-course Moon", "events", K, kerykeion=k(":VoidOfCourseMoonFactory"), stellium=s(".engines.voc")),
    _c("Planetary hours", "events", K, kerykeion=k(":PlanetaryHoursFactory"),
       stellium=s(".electional.planetary_hours")),
    _c("Sunrise / sunset / twilight", "events", K, kerykeion=k(":SunTimesFactory")),
    _c("Ephemeris tables", "events", K, kerykeion=k(":EphemerisDataFactory"), stellium=s(".visualization.ephemeris")),

    # ---------------------------------------------------------------- traditions
    _c("Horary indicators", "tradition", K, kerykeion=k(":HoraryIndicatorsFactory")),
    _c("Electional search (30+ predicates)", "tradition", S, stellium=s(":ElectionalSearch")),
    _c("Birth-time rectification (sect)", "tradition", S, stellium=s(".rectification")),
    _c("Vedic: nakshatras", "tradition", K, kerykeion=k(".vedic.nakshatra_utils")),
    _c("Vedic: North / South Indian charts", "tradition", S, stellium=s(".visualization.vedic")),
    _c("Chinese: Ba Zi (Four Pillars)", "tradition", S, stellium=s(".chinese.bazi")),
    _c("Chinese: Zi Wei Dou Shu", "tradition", S, stellium=s(".chinese.ziwei")),
    _c("Uranian dials (45 / 90 / 360)", "tradition", S, stellium=s(".visualization.dial")),

    # ---------------------------------------------------------------- output
    _c("SVG chart wheels (up to quad-wheel, 15 themes)", "output", S, stellium=s(".visualization"),
       kerykeion=k(":ChartDrawer")),
    _c("PNG export", "output", S, stellium=s(".visualization.raster")),
    _c("PDF reports, planner, atlas (Typst)", "output", S, stellium=s(":PlannerBuilder")),
    _c("Text / terminal reports", "output", S, stellium=s(":ReportBuilder"), kerykeion=k(":ReportGenerator")),
    _c("JSON serialisation", "output", K, "pydantic models", kerykeion=k(".schemas.models"),
       immanuel=i(".support.serialize:ToJSON"), stellium=s(".analysis.export")),
    _c("LLM-ready context text", "output", K, kerykeion=k(".context.serializer"),
       stellium=s(".core.models:CalculatedChart")),
    _c("DataFrames / batch statistics", "output", S, stellium=s(".analysis")),
    _c("Notable births database", "output", S, stellium=s(":get_notable_registry")),
    _c("Import AAF / CSV birth data", "output", S, stellium=s(":parse_aaf")),
    _c("Localisation", "output", K, "kerykeion many langs; stellium zh; immanuel pt/es/de",
       kerykeion=k(".settings.translations"), stellium=s(".i18n"), immanuel=i(".support.localize")),
]


def capabilities(category: str | None = None, engine: str | None = None) -> list[Capability]:
    return [c for c in CAPABILITIES
            if (category is None or c.category == category) and (engine is None or engine in c.impls)]


def unique_to(engine: str) -> list[Capability]:
    """Capabilities only one vendored engine provides (the reason it is vendored at all)."""
    return [c for c in CAPABILITIES if set(c.impls) - {CORE} == {engine}]
