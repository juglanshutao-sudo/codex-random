"""V0: does release-time replay preserve implicit deletes after backfill?"""
from decimal import Decimal
from pathlib import Path
import csv

base = Path(__file__).resolve().parents[1] / "examples" / "receipts"
releases = {}
for stamp, file, mode in [("04", "april", "full"), ("02", "february", "full"),
                         ("03", "march", "patch")]:
    with (base / (file + ".csv")).open() as f:
        releases[stamp] = mode, list(csv.DictReader(f))

def replay(cutoff):
    state = {}
    for stamp, (mode, rows) in sorted(releases.items()):
        if stamp > cutoff:
            continue
        if mode == "full":
            state.clear()
        for row in rows:
            k = (row["key"], row["period"])
            if row["op"] == "delete":
                state.pop(k, None)
            else:
                state[k] = Decimal(row["value"]) if row["op"] == "set" else None
    return state

expected = {"02": "219.35", "03": "118.35", "04": "206.10"}
for stamp, target in expected.items():
    state = replay(stamp)
    total = sum(v for v in state.values() if v is not None)
    assert total == Decimal(target)
    print(stamp, sorted(state.items()), "SUM", total)
assert ("stall", "2025-01") not in replay("04")
print("PASS backfilled addition is absent after next full snapshot")
