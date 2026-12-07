# SPDX-License-Identifier: MIT
"""HEPH ("horoskopos ephemeris") container: Chebyshev slices with integer-
quantized coefficients, column-ordered, zigzag/varint coded, LZMA2 packed.

Layout:  b"HEPH" | uint32 LE header_len | header JSON (UTF-8) | body blobs

Each body blob decodes to an int64 array (nslices, nchan, n+1); coefficient
value = int * q (km). Slice i covers [grid0 + (i0+i)*L, grid0 + (i0+i+1)*L]
(TDB). validate_header() defines exactly which header fields are required and
the ranges accepted; the C reader enforces the same rules.
"""
from __future__ import annotations

import json
import lzma
import math
import re
import struct
import zlib

import numpy as np

MAGIC = b"HEPH"
FORMAT = "HEPH1"
LZMA_FILTERS = [{"id": lzma.FILTER_LZMA2, "preset": 9 | lzma.PRESET_EXTREME}]   # encoder

# Limits shared with the C reader (c/src/heph.c)
MAX_HEADER_BYTES = 64 * 1024 * 1024
MAX_BODIES_PER_FILE = 4096
MAX_DEGREE = 255
MAX_SLICES = 1_000_000_000
MAX_BODY_BYTES = 512 * 1024 * 1024        # decoded float64 coefficients per body
NAME_RE = re.compile(r"^[A-Za-z0-9_.\-]{1,31}$")
RESERVED_NAMES = {"earth", "ssb"}          # derived/virtual in the readers
FRAMES = {"ssb", "geo", "helio", "elem"}


class FormatError(ValueError):
    """Header is malformed, inconsistent or outside the supported limits."""


class CorruptData(ValueError):
    """Body data fails CRC, length or decoding checks."""


# ---- varints ----------------------------------------------------------------
def _zigzag(a: np.ndarray) -> np.ndarray:
    a = np.asarray(a)
    if a.dtype != np.int64:
        a = a.astype(np.int64)
    return ((a << 1) ^ (a >> 63)).view(np.uint64)


def _unzigzag(u: np.ndarray) -> np.ndarray:
    return (u >> np.uint64(1)).astype(np.int64) ^ -(u & np.uint64(1)).astype(np.int64)


def _varint_encode(u: np.ndarray) -> bytes:
    """LEB128 varints, canonical (shortest) form, exact for all uint64."""
    u = np.asarray(u, dtype=np.uint64).ravel()
    if u.size == 0:
        return b""
    nbytes = np.ones(u.shape, dtype=np.int64)
    for shift in range(7, 64, 7):                 # exact integer thresholds
        nbytes += u >= (np.uint64(1) << np.uint64(shift))
    starts = np.concatenate([[0], np.cumsum(nbytes)[:-1]])
    buf = np.zeros(int(nbytes.sum()), np.uint8)
    for b in range(int(nbytes.max())):            # at most 10
        m = nbytes > b
        byte = ((u[m] >> np.uint64(7 * b)) & np.uint64(0x7F)).astype(np.uint8)
        byte |= np.where(nbytes[m] > b + 1, 0x80, 0).astype(np.uint8)
        buf[starts[m] + b] = byte
    return buf.tobytes()


def _varint_decode(buf: bytes, count: int) -> np.ndarray:
    """Exactly `count` varints that consume all of `buf`; anything else is
    CorruptData (truncation, trailing bytes, > 10 bytes, > 64 bits)."""
    a = np.frombuffer(buf, np.uint8)
    if count == 0:
        if a.size:
            raise CorruptData("unexpected varint data")
        return np.zeros(0, np.uint64)
    ends = np.flatnonzero(a < 0x80)
    if ends.size != count:
        raise CorruptData(f"varint stream holds {ends.size} values, header says {count}")
    if ends[-1] != a.size - 1:
        raise CorruptData("trailing bytes after the last varint")
    starts = np.concatenate([[0], ends[:-1] + 1])
    length = ends - starts + 1
    if length.max() > 10:
        raise CorruptData("varint longer than 10 bytes")
    ten = length == 10
    if ten.any() and (a[ends[ten]] & 0x7E).any():
        raise CorruptData("varint exceeds 64 bits")
    out = np.zeros(count, np.uint64)
    for b in range(int(length.max())):
        m = length > b
        out[m] |= (a[starts[m] + b] & 0x7F).astype(np.uint64) << np.uint64(7 * b)
    return out


# ---- bodies -------------------------------------------------------------------
def encode_body(ints: np.ndarray, delta: bool) -> tuple[bytes, int]:
    """ints: (nslices, nchan, n+1) int64. Returns (LZMA2 blob, raw length).
    Column order = (channel, k, slice); delta codes along slices."""
    cols = np.ascontiguousarray(np.asarray(ints, dtype=np.int64).transpose(1, 2, 0))
    if delta:
        if cols.size and np.abs(cols).max() >= 2**62:
            raise OverflowError("coefficients too large for delta coding")
        cols = np.concatenate([cols[..., :1], np.diff(cols, axis=-1)], axis=-1)
    raw = _varint_encode(_zigzag(cols.ravel()))
    return lzma.compress(raw, format=lzma.FORMAT_RAW, filters=LZMA_FILTERS), len(raw)


def _decompress(blob: bytes, cap: int) -> bytes:
    """Raw LZMA2 with an output cap (no decompression bombs) and a dictionary
    no larger than needed: match distances never exceed the output produced."""
    d = lzma.LZMADecompressor(format=lzma.FORMAT_RAW,
                              filters=[{"id": lzma.FILTER_LZMA2,
                                        "dict_size": max(4096, min(cap, 1 << 30))}])
    try:
        raw = d.decompress(blob, max_length=cap + 1)
    except lzma.LZMAError as e:
        raise CorruptData(f"LZMA2 stream is corrupt: {e}") from None
    if len(raw) > cap:
        raise CorruptData("decompressed data larger than the header allows")
    if not d.eof or d.unused_data:
        raise CorruptData("LZMA2 stream is truncated or followed by junk")
    return raw


def decode_body(blob: bytes, nslices: int, n: int, delta: bool, nchan: int = 3,
                crc32: int | None = None, raw_len: int | None = None) -> np.ndarray:
    count = nchan * (n + 1) * nslices
    if crc32 is not None and (zlib.crc32(blob) & 0xFFFFFFFF) != crc32:
        raise CorruptData("body data fails its CRC-32 check")
    raw = _decompress(blob, raw_len if raw_len is not None else 10 * count)
    if raw_len is not None and len(raw) != raw_len:
        raise CorruptData("decompressed length does not match header")
    cols = _unzigzag(_varint_decode(raw, count)).reshape(nchan, n + 1, nslices)
    if delta and nslices > 1:
        big = int(np.abs(cols).max()) if cols.size else 0
        if big * nslices >= 2**63:              # cumsum could wrap: check exactly
            acc = np.cumsum(cols.astype(object), axis=-1)
            if any(abs(int(v)) >= 2**63 for v in acc.ravel()):
                raise CorruptData("delta-coded coefficients overflow int64")
            cols = acc.astype(np.int64)
        else:
            cols = np.cumsum(cols, axis=-1)
    return np.ascontiguousarray(cols.transpose(2, 0, 1))


def raw_len(blob: bytes) -> int:
    """Decompressed length of a blob (used only for legacy files)."""
    return len(lzma.decompress(blob, format=lzma.FORMAT_RAW, filters=LZMA_FILTERS))


# ---- container --------------------------------------------------------------
def write(path, header: dict, blobs: list[bytes], raw_lens: list[int] | None = None):
    """Per body the header records offset/nbytes of its blob, the CRC-32
    (zlib polynomial) of the compressed blob and its decompressed length, so
    readers can verify integrity before decoding and size buffers exactly."""
    off = 0
    for i, (b, blob) in enumerate(zip(header["bodies"], blobs)):
        b["offset"], b["nbytes"] = off, len(blob)
        b["crc32"] = zlib.crc32(blob) & 0xFFFFFFFF
        b["raw_len"] = raw_lens[i] if raw_lens is not None else raw_len(blob)
        off += len(blob)
    header["format"] = FORMAT
    h = json.dumps(header, separators=(",", ":"), allow_nan=False).encode()
    if len(h) > MAX_HEADER_BYTES:
        raise FormatError("header too large")
    with open(path, "wb") as f:
        f.write(MAGIC + struct.pack("<I", len(h)) + h)
        for blob in blobs:
            f.write(blob)


def read_header(f):
    """Returns (header dict, offset of the data section). Validates framing
    only; call validate_header() for the contents."""
    head = f.read(8)
    if len(head) != 8 or head[:4] != MAGIC:
        raise FormatError("not a .heph file")
    (hl,) = struct.unpack("<I", head[4:8])
    if hl == 0 or hl > MAX_HEADER_BYTES:
        raise FormatError(f"header length {hl} outside 1..{MAX_HEADER_BYTES}")
    raw = f.read(hl)
    if len(raw) != hl:
        raise FormatError("file shorter than its header length")
    return parse_header_json(raw), 8 + hl


MAX_JSON_DEPTH = 512


MAX_OBJECT_KEYS = 4096


def _no_duplicates(pairs):
    if len(pairs) > MAX_OBJECT_KEYS:
        raise FormatError("header object has too many keys")
    d = {}
    for k, v in pairs:
        if k in d:
            raise FormatError(f"duplicate key {k!r} in header")
        d[k] = v
    return d


def _reject_constant(name):
    raise FormatError(f"{name} is not valid JSON")


def parse_header_json(raw: bytes) -> dict:
    """Strict JSON, identical to the C reader's rules: UTF-8 without BOM, no
    NaN/Infinity, no duplicate keys, nesting depth <= MAX_JSON_DEPTH."""
    try:
        text = raw.decode("utf-8")                     # strict: rejects invalid UTF-8
        header = json.loads(text, object_pairs_hook=_no_duplicates,
                            parse_constant=_reject_constant)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as e:
        raise FormatError(f"header is not valid JSON: {e}") from None
    if not isinstance(header, dict):
        raise FormatError("header is not a JSON object")
    stack = [(header, 1)]                              # iterative depth check
    while stack:
        v, depth = stack.pop()
        if depth > MAX_JSON_DEPTH:
            raise FormatError("header nests too deeply")
        if isinstance(v, dict):
            stack.extend((x, depth + 1) for x in v.values())
        elif isinstance(v, list):
            stack.extend((x, depth + 1) for x in v)
    return header


def _num(x, what, positive=False):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise FormatError(f"{what} must be a finite number")
    if positive and not x > 0:
        raise FormatError(f"{what} must be > 0")
    return float(x)


def _int(x, what, lo, hi):
    if type(x) is not int or not lo <= x <= hi:
        raise FormatError(f"{what} must be an integer in {lo}..{hi}")
    return x


def _span(x, what):
    if not isinstance(x, list) or len(x) != 2:
        raise FormatError(f"{what} must be [start, end]")
    lo, hi = _num(x[0], what), _num(x[1], what)
    if not lo < hi:
        raise FormatError(f"{what} start must precede end")
    return lo, hi


def validate_header(h: dict, data_len: int) -> None:
    """Raise FormatError unless the header is well-formed and self-consistent.
    Required top level: format, grid0, span, bodies. Optional: constants
    (positive numbers), group, source, kind, years, scale, timescale, ...
    Required per body: name, id, frame, n, nchan, L, q, i0, nslices, delta,
    offset, nbytes; elem bodies also mu, t0, L0, nmot, scale[6].
    Optional per body: crc32, raw_len, span, precise_span, usable_span."""
    if not isinstance(h.get("format"), str) or h["format"] != FORMAT:
        raise FormatError(f"unsupported format {h.get('format')!r}")
    grid0 = _num(h.get("grid0"), "grid0")
    flo, fhi = _span(h.get("span"), "span")
    c = h.get("constants", {})
    if not isinstance(c, dict):
        raise FormatError("constants must be an object")
    for k, v in c.items():
        _num(v, f"constants.{k}", positive=True)
    bodies = h.get("bodies")
    if not isinstance(bodies, list) or not 1 <= len(bodies) <= MAX_BODIES_PER_FILE:
        raise FormatError("bodies must be a non-empty list")
    seen = set()
    for b in bodies:
        if not isinstance(b, dict):
            raise FormatError("body entry is not an object")
        name = b.get("name")
        if not isinstance(name, str) or not NAME_RE.match(name) or name in RESERVED_NAMES:
            raise FormatError(f"invalid or reserved body name {name!r}")
        if name in seen:
            raise FormatError(f"duplicate body {name!r}")
        seen.add(name)
        w = f"body {name}"
        _int(b.get("id"), f"{w}.id", -2**63, 2**63 - 1)
        if not isinstance(b.get("frame"), str) or b["frame"] not in FRAMES:
            raise FormatError(f"{w}.frame must be one of {sorted(FRAMES)}")
        n = _int(b.get("n"), f"{w}.n", 0, MAX_DEGREE)
        nchan = _int(b.get("nchan"), f"{w}.nchan", 3, 6)
        if nchan != (6 if b["frame"] == "elem" else 3):
            raise FormatError(f"{w}.nchan does not match its frame")
        L = _num(b.get("L"), f"{w}.L", positive=True)
        _num(b.get("q"), f"{w}.q", positive=True)
        i0 = _int(b.get("i0"), f"{w}.i0", -MAX_SLICES, MAX_SLICES)
        ns = _int(b.get("nslices"), f"{w}.nslices", 1, MAX_SLICES)
        if type(b.get("delta")) is not bool:
            raise FormatError(f"{w}.delta must be true/false")
        off = _int(b.get("offset"), f"{w}.offset", 0, data_len)
        nb = _int(b.get("nbytes"), f"{w}.nbytes", 1, data_len)
        if off + nb > data_len:
            raise FormatError(f"{w} data extends past the end of the file")
        count = ns * nchan * (n + 1)
        if count * 8 > MAX_BODY_BYTES:
            raise FormatError(f"{w} would decode to more than {MAX_BODY_BYTES >> 20} MiB")
        if "crc32" in b:
            _int(b["crc32"], f"{w}.crc32", 0, 2**32 - 1)
        if "raw_len" in b:
            _int(b["raw_len"], f"{w}.raw_len", count, 10 * count)
        lo, hi = _span(b["span"], f"{w}.span") if "span" in b else (flo, fhi)
        if lo < flo or hi > fhi:
            raise FormatError(f"{w}.span lies outside the file span")
        slo, shi = grid0 + i0 * L, grid0 + (i0 + ns) * L
        eps = 1e-9 * max(1.0, abs(slo), abs(shi))
        if lo < slo - eps or hi > shi + eps:
            raise FormatError(f"{w} coverage extends beyond its slices")
        for k in ("precise_span", "usable_span"):
            if k in b:
                _span(b[k], f"{w}.{k}")
        if b["frame"] == "elem":
            _num(b.get("mu"), f"{w}.mu", positive=True)
            for k in ("t0", "L0", "nmot"):
                _num(b.get(k), f"{w}.{k}")
            s = b.get("scale")
            if not isinstance(s, list) or len(s) != 6:
                raise FormatError(f"{w}.scale must have 6 numbers")
            for v in s:
                if _num(v, f"{w}.scale") == 0.0:
                    raise FormatError(f"{w}.scale entries must be non-zero")
