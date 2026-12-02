"""Rebuild the counter-grid record from actual CLI event streams."""
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_courier import SOURCE, TABLE, invoke

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["A", "B", "checked_boundaries", "target_steps", "last_A", "last_B", "last_integer", "raw_last"])
for a in range(5):
    for b in range(5):
        status, trace = invoke("compare", SOURCE, TABLE, "--a", str(a), "--b", str(b))
        raw_status, raw = invoke("raw", TABLE, str(5 * 2**a * 3**b))
        last = trace[-1]
        assert status == raw_status == 0 and last["integer"] == raw[-1]["integer"]
        writer.writerow([a, b, sum(e["event"] == "boundary" for e in trace), last["micro"],
                         last["A"], last["B"], last["integer"], raw[-1]["integer"]])
