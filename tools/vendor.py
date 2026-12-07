"""Copy kerykeion, stellium and immanuel into horoskopos._vendor and rewire imports.

usage: python vendor.py <site-packages> <horoskopos/src/horoskopos>
"""
import re
import shutil
import sys
from pathlib import Path

SITE, DEST = Path(sys.argv[1]), Path(sys.argv[2])
VENDOR = DEST / "_vendor"
PKGS = ("kerykeion", "stellium", "immanuel")
DIALECT = {"stellium": "classic", "immanuel": "fork", "kerykeion": "classic"}
NS = "horoskopos._vendor"

pkg_alt = "|".join(PKGS)
RE_FROM = re.compile(rf"^(\s*)from ({pkg_alt})(\.[\w.]+)?(\s+import\b)", re.M)
RE_IMPORT_AS = re.compile(rf"^(\s*)import ({pkg_alt})((?:\.\w+)+)\s+as\s+(\w+)", re.M)
RE_IMPORT_DOTTED = re.compile(rf"^(\s*)import ({pkg_alt})((?:\.\w+)+)\s*$", re.M)
RE_IMPORT_BARE = re.compile(rf"^(\s*)import ({pkg_alt})\s*$", re.M)
RE_SWE = re.compile(r"^(\s*)import swisseph as (\w+)\s*$", re.M)
RE_SWE_BARE = re.compile(r"^(\s*)import swisseph\s*$", re.M)
RE_RES = re.compile(rf"""(?<![\w.])(f?["'])({pkg_alt})\.(?=[\w{{]+)""")


def rewrite(src: str, pkg: str, rel: str) -> str:
    src = RE_FROM.sub(lambda m: f"{m[1]}from {NS}.{m[2]}{m[3] or ''}{m[4]}", src)
    src = RE_IMPORT_AS.sub(lambda m: f"{m[1]}import {NS}.{m[2]}{m[3]} as {m[4]}", src)
    # `import stellium.x.y` binds the name `stellium`; keep that binding valid
    src = RE_IMPORT_DOTTED.sub(
        lambda m: f"{m[1]}import {NS}.{m[2]}{m[3]}\n{m[1]}from {NS} import {m[2]}", src)
    src = RE_IMPORT_BARE.sub(lambda m: f"{m[1]}from {NS} import {m[2]}", src)
    d = DIALECT[pkg]
    src = RE_SWE.sub(lambda m: f"{m[1]}from horoskopos._swe import {d} as {m[2]}", src)
    src = RE_SWE_BARE.sub(lambda m: f"{m[1]}from horoskopos._swe import {d} as swisseph", src)
    # dotted module paths in strings: files("stellium.data"), import_module(f"immanuel.locales...")
    src = RE_RES.sub(lambda m: f"{m[1]}{NS}.{m[2]}.", src)
    return src


PATCHES = {
    # kerykeion picks its engine with importlib; route swisseph to our shim
    ("kerykeion", "ephemeris_backend/backend.py"): [
        ("importlib.import_module(_forced_backend)",
         "(_omni_import(_forced_backend))"),
        ("importlib.import_module(_candidate)", "(_omni_import(_candidate))"),
        ("_VALID_BACKENDS = (",
         "def _omni_import(name):\n"
         "    if name == 'swisseph':\n"
         "        from horoskopos._swe import classic\n"
         "        return classic\n"
         "    return importlib.import_module(name)\n\n\n"
         "_VALID_BACKENDS = ("),
    ],
    # version lookups would fail: the dists are not installed under these names
    ("kerykeion", "__init__.py"): [
        ('__version__ = _package_version("kerykeion")', '__version__ = "{kerykeion}"'),
    ],
    # Egyptian bounds of Aquarius: Ptolemy, Tetrabiblos I.21 gives Mercury 7, Venus 6,
    # Jupiter 7, Mars 5, Saturn 5 -> Mars 20-25, Saturn 25-30. stellium 0.22.0 swaps them.
    ("stellium", "engines/dignities.py"): [
        ('            13: "Jupiter",\n            20: "Saturn",\n            25: "Mars",\n',
         '            13: "Jupiter",\n            20: "Mars",  # horoskopos fix: Tetrabiblos I.21\n            25: "Saturn",\n'),
        # Chaldean faces of Aquarius continue the sequence: Venus, Mercury, Moon
        # (stellium 0.22.0 repeats Scorpio's Mars, Sun, Venus)
        ('"decan_trip": ["Saturn", "Mercury", "Venus"],\n        "decan_chaldean": ["Mars", "Sun", "Venus"],',
         '"decan_trip": ["Saturn", "Mercury", "Venus"],\n        "decan_chaldean": ["Venus", "Mercury", "Moon"],  # horoskopos fix'),
    ],
    # one shared ephemeris directory for every engine
    ("immanuel", "settings.py"): [
        ('_DEFAULT_SWE_FILE_PATH = os.path.join(\n    os.path.dirname(__file__), "resources", "ephemeris"\n)',
         "from horoskopos._swe import EPHE_DIR as _OMNI_EPHE\n_DEFAULT_SWE_FILE_PATH = str(_OMNI_EPHE)"),
    ],
}


# Replace a function's body (after its docstring) with a call into horoskopos.
# (pkg, file) -> [(def-name, body lines)]
BODY_OVERRIDES = {
    ("stellium", "engines/houses.py"): [
        ("_find_house", ["from horoskopos._houses import house_index",
                         "return house_index(longitude, cusps)"])],
    ("stellium", "utils/houses.py"): [
        ("find_house_for_longitude", ["from horoskopos._houses import house_index",
                                      "return house_index(longitude, cusps)"])],
    ("stellium", "engines/dispositors.py"): [
        ("_longitude_to_house", ["from horoskopos._houses import house_index",
                                 "return house_index(longitude, houses.cusps)"])],
    ("stellium", "planner/almanac.py"): [
        ("house_for_longitude", ["from horoskopos._houses import house_index",
                                 "try:", "    houses = chart.get_houses()",
                                 "except Exception:", "    return None",
                                 "if houses is None:", "    return None",
                                 "return house_index(longitude, houses.cusps)"])],
    ("immanuel", "tools/position.py"): [
        ("house", ["from horoskopos._houses import house_index",
                   'lon = object["lon"] if isinstance(object, dict) else object',
                   "hs = list(houses.values())",
                   "if len(hs) != 12:",
                   "    return {}",
                   'return hs[house_index(lon, [h["lon"] for h in hs]) - 1]'])],
}


def override_body(src: str, fname: str, body: list[str]) -> str:
    lines = src.split("\n")
    start = next((i for i, l in enumerate(lines) if re.match(rf"\s*def {fname}\(", l)), None)
    if start is None:
        raise SystemExit(f"def {fname} not found")
    indent = len(lines[start]) - len(lines[start].lstrip())
    j = start
    while not lines[j].rstrip().endswith(":"):  # multi-line signatures
        j += 1
    j += 1
    body_indent = " " * (indent + 4)
    if lines[j].strip().startswith(('"""', "'''")):
        q = lines[j].strip()[:3]
        if not (lines[j].strip().count(q) >= 2 and len(lines[j].strip()) > 3):
            j += 1
            while q not in lines[j]:
                j += 1
        j += 1
    end = j
    while end < len(lines) and (not lines[end].strip() or len(lines[end]) - len(lines[end].lstrip()) > indent):
        end += 1
    while end > j and not lines[end - 1].strip():
        end -= 1
    new = [body_indent + "# horoskopos: canonical house rule (see horoskopos/_houses.py)"]
    new += [body_indent + b for b in body]
    return "\n".join(lines[:j] + new + lines[end:])


def version_of(pkg: str) -> str:
    dist = next(SITE.glob(f"{pkg}-*.dist-info"))
    return dist.name.split("-")[1].removesuffix(".dist")


def main() -> None:
    versions = {p: version_of(p) for p in PKGS}
    if VENDOR.exists():
        shutil.rmtree(VENDOR)
    VENDOR.mkdir(parents=True)
    (VENDOR / "__init__.py").write_text(
        '"""Vendored engines (AGPL-3.0). Versions: ' + ", ".join(f"{k} {v}" for k, v in versions.items()) + '"""\n'
        f"VERSIONS = {versions!r}\n")

    for pkg in PKGS:
        shutil.copytree(
            SITE / pkg, VENDOR / pkg,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.se1", "ephemeris", "ephe"))
        n = 0
        for py in (VENDOR / pkg).rglob("*.py"):
            rel = py.relative_to(VENDOR / pkg).as_posix()
            src = py.read_text(encoding="utf-8")
            new = rewrite(src, pkg, rel)
            for old, rep in PATCHES.get((pkg, rel), []):
                rep = rep.replace("{kerykeion}", versions["kerykeion"])
                if old not in new:
                    raise SystemExit(f"patch anchor missing in {pkg}/{rel}: {old[:60]!r}")
                new = new.replace(old, rep, 1)
            for fname, body in BODY_OVERRIDES.get((pkg, rel), []):
                new = override_body(new, fname, body)
            if new != src:
                py.write_text(new, encoding="utf-8")
                n += 1
        lic = next(SITE.glob(f"{pkg}-*.dist-info")) / "licenses"
        if lic.exists():
            shutil.copytree(lic, DEST.parent.parent / "LICENSES" / pkg, dirs_exist_ok=True)
        print(f"{pkg} {versions[pkg]}: rewrote {n} files")

    # shared ephemeris: immanuel's DE441 set + stellium's fixed-star catalogue
    ephe = DEST / "ephe"
    ephe.mkdir(exist_ok=True)
    for f in (SITE / "immanuel/resources/ephemeris").glob("*.se1"):
        shutil.copy2(f, ephe / f.name)
    shutil.copy2(SITE / "stellium/data/swisseph/ephe/sefstars.txt", ephe / "sefstars.txt")
    # stellium also expects its own bundled dir to exist; point it at the shared files
    st = VENDOR / "stellium/data/swisseph/ephe"
    st.mkdir(parents=True, exist_ok=True)
    for f in ephe.iterdir():
        shutil.copy2(f, st / f.name) if f.suffix == ".txt" else None
    print("ephe:", sorted(p.name for p in ephe.iterdir()))


if __name__ == "__main__":
    main()
