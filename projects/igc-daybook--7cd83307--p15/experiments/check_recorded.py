"""Run against the individually downloaded and pinned public fixture; emit aggregates."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from statistics import median

EXPECTED = "6cfe9ae149e49bce1daa05868047403cc57a4e205adebb9400319243ae4e425c"
path = Path(sys.argv[1])
blob = path.read_bytes()
if hashlib.sha256(blob).hexdigest() != EXPECTED:
    raise SystemExit("different fixture digest")
records = [row for row in blob.splitlines() if row.startswith(b"B")]
assert all(len(row) == 35 and row[24:25] == b"A" for row in records)
clock = [3600*int(row[1:3])+60*int(row[3:5])+int(row[5:7]) for row in records]
intervals = [b-a for a,b in zip(clock, clock[1:])]
assert min(intervals) > 0
delta = [int(row[30:35])-int(row[25:30]) for row in records]
expected = dict(b_records=len(records), record_span_s=sum(intervals), gaps=sum(d>30 for d in intervals),
                covered_A_span_s=sum(d for d in intervals if d<=30), comparable_fixes=len(delta),
                median_gnss_minus_pressure_m=median(delta), max_abs_difference_m=max(map(abs,delta)))
cli = Path(__file__).resolve().parents[1] / "daybook.py"
summary = json.loads(subprocess.check_output([sys.executable, str(cli), str(path), "--json"]))["summary"]
assert all(summary[k] == v for k,v in expected.items())
print(json.dumps(dict(sha256=EXPECTED, independently_checked=expected), indent=2))
