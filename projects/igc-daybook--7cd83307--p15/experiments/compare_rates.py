"""Compare public flight aggregates under three settings; emit no raw flight details."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import sys

expected_hash = "6cfe9ae149e49bce1daa05868047403cc57a4e205adebb9400319243ae4e425c"
flight = Path(sys.argv[1])
blob = flight.read_bytes()
if hashlib.sha256(blob).hexdigest() != expected_hash:
    raise SystemExit("different fixture digest")

records = [line for line in blob.splitlines() if line.startswith(b"B")]
assert all(len(line) == 35 and line[24:25] == b"A" for line in records)
time = [int(line[1:3])*3600 + int(line[3:5])*60 + int(line[5:7]) for line in records]
dt = [b-a for a,b in zip(time, time[1:])]
assert min(dt) > 0
root = Path(__file__).resolve().parents[1]
results = []
for gap, limit in [(30,50), (30,5), (2,5)]:
    command = [sys.executable, str(root/"daybook.py"), str(flight), "--gap", str(gap), "--rate", str(limit), "--json"]
    summary = json.loads(subprocess.check_output(command))["summary"]
    included = [index for index, elapsed in enumerate(dt) if elapsed <= gap]
    covered = sum(dt[i] for i in included)
    assert covered == summary["covered_A_span_s"]
    channels = {}
    for name, columns in [("pressure",slice(25,30)), ("gnss",slice(30,35))]:
        alt = [int(line[columns]) for line in records]
        assert min(alt) > 0
        rates = [Fraction(abs(alt[i+1]-alt[i]), dt[i]) for i in included]
        oracle = dict(intervals=len(rates), max_abs_mps=float(max(rates)), flagged_intervals=sum(r>limit for r in rates))
        assert oracle == summary["rates"][name], name
        channels[name] = oracle
    results.append(dict(gap_s=gap, rate_threshold_mps=limit, covered_s=covered, channels=channels))
print(json.dumps(dict(input_sha256=expected_hash, scenarios=results), indent=2))
