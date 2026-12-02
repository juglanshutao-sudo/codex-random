"""Check that a physical-line split cannot identify this loop's rows."""
from pathlib import Path

sample = Path(__file__).resolve().parents[1] / "samples" / "survey.cif"
lines = sample.read_text().splitlines()
first = lines.index('C1 "data_apparent" 1.0 O2')
assert len(lines[first].split()) == 4
assert lines[first + 1].startswith(";")
assert lines[first + 3].startswith("; ?")
print("Width 3, first data line has 4 tokens (next row already begun).")
print("Second cell in row 2 spans lines 7-9; row 2 ends on line 9.")
print("Per-line split misplaces O2. Need token spans before row grouping.")
