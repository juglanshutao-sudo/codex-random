"""Count independently expected citation/scope rows visible in the CLI's JSON output."""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
file = root / "examples/adoption-sources.ged"
rows = file.read_text().split("\n")
expected = {
    "A": (None, set()),
    "B": ("@S1@", {8, 9, 10, 11, 12, 41, 42}),
    "D": ("@S2@", {13, 14, 15, 16, 17, 43, 44}),
    "E": ("@S3@", {20, 21, 22, 23, 24, 45, 46}),
}
for person, (source, physical) in expected.items():
    raw = subprocess.check_output([sys.executable, str(root / "kinship.py"), "path",
                                   str(file), "C", person, "--json"])
    report = json.loads(raw)
    citations = report["paths"][0][0]["citations"]
    assert [c["source"] for c in citations] == ([source] if source else [])
    verified = set()
    if citations:
        c = citations[0]
        # Each row must appear with both its location and its original GEDCOM text.
        for row in c.get("evidence", []):
            assert rows[row["line"]-1] == row["text"]
            verified.add(row["line"])
    assert not verified - physical
    missing = sorted(physical - verified)
    print(f'C -> {person}: source={source or "-"}; exact rows={len(verified)}/{len(physical)}; missing={missing}')
