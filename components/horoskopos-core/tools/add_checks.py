"""Add per-body crc32/raw_len to existing .heph headers (data unchanged)."""
import glob, json, os, struct, sys, zlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from horoskopos_core._heph import raw_len

for p in sys.argv[1:] if len(sys.argv) > 2 or not os.path.isdir(sys.argv[1]) else sorted(glob.glob(os.path.join(sys.argv[1], "*.heph"))):
    d = open(p, "rb").read()
    assert d[:4] == b"HEPH", p
    (hl,) = struct.unpack("<I", d[4:8]); h = json.loads(d[8:8 + hl]); data = d[8 + hl:]
    for b in h["bodies"]:
        blob = data[b["offset"]:b["offset"] + b["nbytes"]]
        b["crc32"] = zlib.crc32(blob) & 0xFFFFFFFF
        b["raw_len"] = raw_len(blob)
    nh = json.dumps(h, separators=(",", ":")).encode()
    with open(p + ".tmp", "wb") as f:
        f.write(b"HEPH" + struct.pack("<I", len(nh)) + nh + data)
    os.replace(p + ".tmp", p)
print("done")
