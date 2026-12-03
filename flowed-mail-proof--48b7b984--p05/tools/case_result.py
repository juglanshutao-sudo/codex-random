"""Run the production workflow on the actual public email without redistributing it."""
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from flowed import proof

data = Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(data).hexdigest() == "ab360a7d195c97ed77ae5d2c2c2dbd212bbab257901dd8614e35342df818ac9e"
for width in (24, 72):
    txt, encoded, report = proof(data, None, width)
    again = proof(encoded, None, width)[2]
    def meaning(r):
        return [(u["kind"], u["depth"], u["text"]) for u in r["units"]]
    assert meaning(report) == meaning(again)
    assert len(report["physical"]) == 11 and len(report["units"]) == 10
    u = report["units"][6]
    assert (u["first"], u["last"], u["kind"]) == (7, 8, "paragraph")
    print(json.dumps({"width": width, "units": len(report["units"]), "source_lines": [7,8],
                      "content_octets": len(u["text"].encode()), "proof_sha256": hashlib.sha256(txt.encode()).hexdigest(),
                      "mime_sha256": hashlib.sha256(encoded).hexdigest(), "same_on_reread": True,
                      "warnings": report["warnings"]}, ensure_ascii=False))
