"""Verify four published IOF examples, supplied as positional inputs in original order."""
import argparse
import collections
import hashlib
import json
import subprocess
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("xml", nargs=4)
args = parser.parse_args()
cli = Path(__file__).resolve().parents[1] / "forkleg.py"
for ordinal, filename in enumerate(args.xml, 1):
    raw = Path(filename).read_bytes()
    run = subprocess.run([sys.executable, "-B", str(cli), "-", "-f", "json"],
                         input=raw, capture_output=True)
    print(f"ResultList{ordinal}.xml sha256={hashlib.sha256(raw).hexdigest()} exit={run.returncode}")
    if ordinal == 2:
        assert run.returncode == 2 and b"TeamResult" in run.stderr
        print("  relay: rejected as unsupported")
        continue
    assert run.returncode == 0, run.stderr
    rows = json.loads(run.stdout)
    print("  rows=", len(rows), "kinds=", dict(collections.Counter(r["kind"] for r in rows)))
    if ordinal == 1:
        assert [r["elapsed_s"] for r in rows if r["runner"] == "George Wood"] == [501,219,98,318,457,408]
        assert [(r["to_control"], r["source_time"]) for r in rows if r["kind"] == "additional"] == [
            ("32","966"), ("31","1379")]
        assert [r["reason"] for r in rows if r["kind"] == "leg" and r["result_status"] == "MissingPunch"][-3:] == [
            "missing_punch","missing_punch","previous_unavailable"]
        print("  Wood: 501,219,98,318,457,408 seconds; Martin: 2 missing, 2 additional")
    if ordinal == 3:
        late = [r for r in rows if r["reason"] == "after_finish"]
        assert [(r["race"],r["source_time"]) for r in late] == [(2,"3688"),(2,"4730")]
        print("  race 2: 3688,4730 > total 3000; two controls and finish gap suppressed")
    if ordinal == 4:
        assert len(rows) == 2 and all(r["reason"] == "no_course_splits" for r in rows)
        print("  extension sample: both results kept, no leg times fabricated")
