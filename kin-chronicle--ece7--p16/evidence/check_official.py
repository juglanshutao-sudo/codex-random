"""Recheck the two separately downloaded GEDCOM 7 public samples by SHA-256."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from chronicle import audit

if len(sys.argv) != 3:
    raise SystemExit("usage: python -B evidence/check_official.py maximal70.ged escapes.ged")
for filename, expected in zip(sys.argv[1:], json.loads((HERE/"v2-official.json").read_text())):
    data = Path(filename).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected["sha256"]:
        raise SystemExit(f"{filename}: input SHA-256 differs from recorded sample")
    r = audit(data.decode("utf-8-sig"))
    claims = [c for event in r["events"].values() for c in event["assertions"]]
    actual = {"url": expected["url"], "bytes": len(data), "sha256": digest,
              "people": len(r["people"]), "conflicts": len(r["conflicts"]), "pending": len(r["pending"]),
              "dates": [c["date_line"] for c in claims],
              "page_lines": [s["page_lines"] for c in claims for s in c["sources"]]}
    if expected != actual:
        raise SystemExit(json.dumps(actual))
    print(f"{expected['url']}  SHA-256 {digest}, {actual['people']} people, {actual['pending']} pending: verified")
