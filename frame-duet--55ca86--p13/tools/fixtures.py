"""Recreate authored schema/fixtures; hand-assembled bytes are independent of the codec."""
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
def save(name, value):
    (ROOT / "examples" / name).write_text(json.dumps(value, indent=2) + "\n")

note = [{"name": "delta", "type": "u16be"}, {"name": "pitch", "type": "u8", "max": 127},
        {"name": "velocity", "type": "u8", "max": 127}]
cases = {"0": [], "1": [{"name": "size", "type": "u8"},
                        {"name": "title", "type": "bytes", "size": "size", "limit": 48}],
         "2": [{"name": "count", "type": "u8"},
               {"name": "notes", "type": "array", "count": "count", "limit": 32, "fields": note}]}
for edition in (1, 2):
    variants = dict(cases)
    if edition == 2:
        del variants["0"]
    save(f"score-v{edition}.json", {"name": f"Pocket score {edition}", "fields": [
        {"name": "kind", "type": "u8"},
        {"name": "body", "type": "switch", "on": "kind", "cases": variants},
        {"name": "vendor", "type": "bytes", "size": 1}]})
notes = [(0, 60, 95), (96, 64, 75), (384, 67, 92)]
save("score-values.json", [
    {"kind": 1, "body": {"title": b"Reed".hex()}, "vendor": "e7"},
    {"kind": 2, "body": {"notes": [dict(zip(("delta","pitch","velocity"), r)) for r in notes]}, "vendor": "a5"},
    {"kind": 0, "body": {}, "vendor": "80"}])
raw = bytes.fromhex("010452656564e7") + bytes([2, len(notes)])
raw += b"".join(struct.pack(">HBB", *n) for n in notes) + bytes.fromhex("a50080")
(ROOT / "examples" / "pocket.score").write_bytes(raw)
save("sf2-phdr.json", {"name":"SoundFont preset header, 38 bytes", "fields": [
    {"name":"preset_name","type":"bytes","size":20},
    *[{"name":n,"type":"u16le"} for n in ("preset", "bank", "bag_index")],
    *[{"name":n,"type":"u32le"} for n in ("library", "genre", "morphology")]]})
