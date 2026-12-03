"""Check Google's complete reference-tag feed alongside the Kobo teaching example."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
DIGEST = "a1cf1f4e4d07f281b516d4135869419757e6cc7a937c6143f8d739548ba9b7b5"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("google_xml", type=Path)
    args = parser.parse_args()
    google = args.google_xml.resolve()
    if hashlib.sha256(google.read_bytes()).hexdigest() != DIGEST:
        parser.error("Google XML differs from the documented official sample")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, "rights.py", "audit", str(google), "examples/04-kobo-row.xml",
                        "--countries", "US,CA,BR,DE", "--out", tmp], cwd=ROOT, check=True)
        rows = json.loads((Path(tmp) / "audit.json").read_text(encoding="utf-8"))
        assert len(rows) == 8
        for row in rows:
            google_record = row["record_reference"] == "myid.9789999999991"
            assert google_record or row["record_reference"] == "KOBO-ROW-EXAMPLE"
            active = [s for s in row["statements"] if s["scope"] in {"match", "fallback"}]
            assert len(active) == 1 and not row["needs_action"]
            expected = "exclusive" if google_record or row["country"] != "DE" else "not_for_sale"
            assert row["status"] == expected
            expected_code = "01" if expected == "exclusive" else "03"
            assert active[0]["raw_type"] == expected_code
            print(row["record_reference"], row["country"], row["status"], active[0]["raw_type"], active[0]["path"])


if __name__ == "__main__":
    main()
