"""Independent arithmetic checks of the hardest raw-data reconstruction."""
import sys
from pathlib import Path
from decimal import Decimal as D

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from records import records, LogError

p = ROOT / "examples/lasio-wrapped.las"
lines = list(enumerate(p.read_text().splitlines(), 1))
rows = list(records(lines[59:], 36, True))
assert [r.depth for r in rows] == [D("910"), D("909.875")]
for sample, start in zip(rows, (60, 66)):
    assert sample.lines[0] == start
    assert sample.lines[-1] == start + 5
    assert [i for i, v in enumerate(sample.values) if v == D("-999.25")] == [1, 12, 13, 15]
print("2 x 36 with NULL columns [1,12,13,15] (zero based); records on 60–65 and 66–71.")
try:
    list(records(lines[59:-1], 36, True))
except LogError as exc:
    print("Truncation correctly rejected:", exc)
else:
    raise AssertionError("truncated final row accepted")
