"""Verify the public pympi sample by source hash; publish counts only."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tier_relay import export_rows

path = Path(sys.argv[1])
digest = hashlib.sha256(path.read_bytes()).hexdigest()
if digest != "05a396cd3c80f14ed091159bb24c49c3ad7f4860eb5581b10b1d29566466375e":
    raise SystemExit("sample differs from the tested EAF")
rows = export_rows(path)
sample = next(row for row in rows if row["id"] == "a6784")
assert sample["chain"] == ["a6784", "a2395", "a1"]
assert (sample["begin"], sample["end"]) == (2000, 5000)
summary = {
    "source": "pympi/test/sample_3.0.eaf",
    "commit": "e9eccc4ec37a142f1d0d643f74fa12d342a95c8f",
    "sha256": digest, "rows": len(rows), "tiers_with_rows": len({r["tier"] for r in rows}),
    "by_timing": Counter(r["timing"] for r in rows),
    "rows_with_issues": sum(bool(r["issues"]) for r in rows),
    "by_issue": Counter(i for r in rows for i in r["issues"]),
    "verified_example": {k: sample[k] for k in ("chain", "begin_slot", "end_slot", "begin", "end", "unit")}
}
assert summary["rows"] == 8778
assert summary["by_timing"] == {"inherited": 3990, "direct": 2823, "unresolved": 1965}
print(json.dumps(summary, ensure_ascii=False, indent=2))
