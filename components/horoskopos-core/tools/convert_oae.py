"""Convert pre-rename .oae files (OAE1) to .heph (HEPH1) in place: the magic,
the header's "format" field and per-body CRC-32/raw_len are updated; data is
untouched.

usage: python convert_oae.py FOLDER_OR_FILES...
"""
import glob
import json
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from horoskopos_core._heph import raw_len  # noqa: E402

paths = []
for a in sys.argv[1:]:
    paths += sorted(glob.glob(os.path.join(a, "*.oae"))) if os.path.isdir(a) else [a]
for p in paths:
    d = open(p, "rb").read()
    if d[:4] != b"OAE1":
        print("skip (not OAE1):", p)
        continue
    (hl,) = struct.unpack("<I", d[4:8])
    h = json.loads(d[8:8 + hl])
    h["format"] = "HEPH1"
    data = d[8 + hl:]
    for b in h["bodies"]:   # add integrity fields (CRC-32, decompressed length)
        blob = data[b["offset"]:b["offset"] + b["nbytes"]]
        b["crc32"] = zlib.crc32(blob) & 0xFFFFFFFF
        b["raw_len"] = raw_len(blob)
    nh = json.dumps(h, separators=(",", ":")).encode()
    out = p[:-4] + ".heph"
    with open(out, "wb") as f:
        f.write(b"HEPH" + struct.pack("<I", len(nh)) + nh + d[8 + hl:])
    os.remove(p)
    print(os.path.basename(p), "->", os.path.basename(out))
