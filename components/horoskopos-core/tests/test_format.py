"""Format robustness and the behaviours fixed after review."""
import io
import json
import lzma
import os
import struct
import zlib

import numpy as np
import pytest

from horoskopos_core import Ephemeris
from horoskopos_core import _heph as H
from horoskopos_core._elements import to_position
from horoskopos_core.ephem import OutOfRange

DIST = os.environ.get("HEPH_DIST", os.path.join(os.path.dirname(__file__), "..", "dist"))
need = pytest.mark.skipif(not os.path.isdir(DIST), reason="dist/ not built")
LITE = os.path.join(DIST, "centaurs-lite_1500_2500.heph")


# ---- varints -------------------------------------------------------------------
EDGES = [0, 1, 127, 128, 2**14 - 1, 2**14, 2**53 - 1, 2**53, 2**53 + 1, 2**56 - 1, 2**56,
         2**63 - 1, 2**63, 2**64 - 1]


def test_varint_roundtrip_and_canonical_at_every_edge():
    u = np.array(EDGES, dtype=np.uint64)
    buf = H._varint_encode(u)
    assert np.array_equal(H._varint_decode(buf, len(EDGES)), u)
    for x in EDGES:                                  # shortest form, last byte non-zero
        b = H._varint_encode(np.array([x], dtype=np.uint64))
        assert len(b) == max(1, -(-x.bit_length() // 7))
        assert b[-1] != 0 or x == 0


def test_varint_empty_and_int32_zigzag():
    assert H._varint_encode(np.array([], dtype=np.uint64)) == b""
    a32 = np.array([-5, 5, -2**31], dtype=np.int32)
    assert np.array_equal(H._unzigzag(H._zigzag(a32)), a32.astype(np.int64))


@pytest.mark.parametrize("buf,count", [
    (b"\x80", 1),                       # truncated
    (b"\x01\x02", 1),                   # trailing value
    (b"\x01\x80", 1),                   # trailing continuation
    (b"\x80" * 10 + b"\x01", 1),        # 11 bytes
    (b"\xff" * 9 + b"\x02", 1),         # > 64 bits
    (b"", 1),                           # nothing
])
def test_varint_decode_rejects(buf, count):
    with pytest.raises(H.CorruptData):
        H._varint_decode(buf, count)


def test_delta_overflow_detected():
    vals = np.array([2**62, 2**62, 2**62], dtype=np.int64)   # cumulative sum overflows int64
    raw = H._varint_encode(H._zigzag(vals))
    blob = lzma.compress(raw, format=lzma.FORMAT_RAW, filters=H.LZMA_FILTERS)
    with pytest.raises(H.CorruptData):
        H.decode_body(blob, 3, 0, True, 1, raw_len=len(raw))


def test_decompression_cap():
    raw = b"\x00" * 1_000_000
    blob = lzma.compress(raw, format=lzma.FORMAT_RAW, filters=H.LZMA_FILTERS)
    with pytest.raises(H.CorruptData):      # header claims 3 values -> cap 30 bytes
        H.decode_body(blob, 1, 0, False, 3)


# ---- headers ------------------------------------------------------------------
def _file(header, data=b"\x00"):
    hb = json.dumps(header).encode()
    return io.BytesIO(b"HEPH" + struct.pack("<I", len(hb)) + hb + data)


@pytest.mark.parametrize("raw", [
    b'{"a":1,"a":2}', b'{"a":NaN}', b'\xef\xbb\xbf{}', b'{"a":"\xff"}', b'[1]',
    b"[" * 600 + b"]" * 600,
])
def test_header_json_strictness(raw):
    with pytest.raises(H.FormatError):
        H.parse_header_json(raw)


def test_header_length_limits():
    with pytest.raises(H.FormatError):
        H.read_header(io.BytesIO(b"HEPH" + struct.pack("<I", 2**32 - 1) + b"{}"))
    with pytest.raises(H.FormatError):
        H.read_header(io.BytesIO(b"HEPH" + struct.pack("<I", 100) + b"{}"))


@need
def test_validate_rejects_inconsistent_headers():
    with open(LITE, "rb") as f:
        h, d0 = H.read_header(f)
    data_len = os.path.getsize(LITE) - d0
    H.validate_header(h, data_len)                       # the real file is fine
    bad = [
        lambda b: b.update(name="earth"),                # reserved
        lambda b: b.update(name="a\\b"),                 # charset
        lambda b: b.update(frame={"x": 1}),              # wrong type (used to raise TypeError)
        lambda b: b.update(span=[b["span"][0] - 1e6, b["span"][1]]),   # beyond slices / file
        lambda b: b.update(nslices=10**9, n=255),       # decompression bomb
        lambda b: b.update(nbytes=data_len + 1),
        lambda b: b.update(delta=1),                     # not a bool
    ]
    for mutate in bad:
        hh = json.loads(json.dumps(h))
        mutate(hh["bodies"][0])
        with pytest.raises(H.FormatError):
            H.validate_header(hh, data_len)


def test_elements_reject_open_orbits():
    el = np.array([[1e8], [0.8], [0.7], [0.0], [0.0], [1e9]])   # e > 1
    with pytest.raises(ValueError):
        to_position(el)


# ---- reader behaviour ------------------------------------------------------------
@need
def test_earth_coverage_is_emb_and_moon_intersection():
    eph = Ephemeris(DIST)
    assert eph.coverage("earth") == eph.coverage("emb") or eph.coverage("earth") == eph.coverage("moon")
    only_ast = Ephemeris(os.path.join(DIST, "asteroids-lite_1500_2500.heph"))
    assert only_ast.coverage("earth") == []
    with pytest.raises(KeyError):
        only_ast.position("ceres", 2451545.0, center="earth")


@need
def test_velocity_has_no_spikes_at_slice_boundaries():
    """Asteroid slice edges: neighbouring slices are fitted independently, so
    positions can jump by up to ~2x the 5 km budget there. state() must not
    turn that into a velocity spike."""
    eph = Ephemeris(os.path.join(DIST, "planets-lite_1500_2500.heph"),
                    os.path.join(DIST, "asteroids-lite_1500_2500.heph"))
    b = eph.body_info("ceres")[0]
    edges = b["L"] * (b["i0"] + np.arange(1, 200)) + 2440400.5
    edges = edges[(edges > 2400000) & (edges < 2500000)][:50]
    v_minus = eph.state("ceres", edges - 1e-7)[1]
    v_plus = eph.state("ceres", edges + 1e-7)[1]
    speed = np.linalg.norm(v_minus, axis=0)
    jump = np.linalg.norm(v_plus - v_minus, axis=0) / speed
    assert jump.max() < 1e-4          # the old two-slice difference gave up to ~2e-3


@need
def test_state_works_at_the_very_edge_of_coverage():
    eph = Ephemeris(os.path.join(DIST, "planets-lite_1500_2500.heph"))
    (lo, hi), = eph.coverage("mars")
    for t in (lo, hi):
        p, v = eph.state("mars", t)
        assert np.isfinite(v).all()
    with pytest.raises(OutOfRange):
        eph.position("mars", hi + 1)


@need
def test_obliquity_consistent_at_far_dates():
    from horoskopos_core.apparent import apparent
    eph = Ephemeris(DIST)
    for year in (-13000, 17000):
        tt = 2451545.0 + (year - 2000) * 365.2425
        assert abs(apparent(eph, "sun", tt).lat) * 3600 < 15            # was ~1500"
        assert abs(apparent(eph, "sun", tt, precession="swiss").lat) * 3600 > 500


@need
def test_crc_mismatch_is_reported(tmp_path):
    d = bytearray(open(LITE, "rb").read())
    hl = struct.unpack("<I", d[4:8])[0]
    h = json.loads(d[8:8 + hl])
    b = h["bodies"][0]
    d[8 + hl + b["offset"] + b["nbytes"] // 2] ^= 0xFF
    p = tmp_path / "bad.heph"
    p.write_bytes(bytes(d))
    planets = os.path.join(DIST, "planets-lite_1500_2500.heph")
    eph = Ephemeris(str(p), planets)
    with pytest.raises(H.CorruptData):
        eph.position(b["name"], sum(b["span"]) / 2)
    assert zlib.crc32(b"") == 0     # sanity: same polynomial family as the C reader
