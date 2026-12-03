"""Prove all three fixed mask alignments, reversible travel and sheet coverage."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from geometry import CUES, LEADER, LENGTH, MASK, OVERLAP, SCALE, SHEET_STEP
# Independently authored physical design: horizontal anchor 111.36 mm.
mount = 111.36
# Physical positions of the bridge capital, canopy post midpoint, and lantern.
for name, centre, left in zip(("pier", "canopy", "lamp"), (293.76,476.16,658.56), CUES[1:4]):
    offset = centre - left*SCALE
    assert abs(offset-mount)<0.002
    print(f"{name}: stage centre {offset:.2f} mm, error {abs(offset-mount):.3f} mm")
position = 0
for change in (811, -51, 760, -760):
    position = max(0, min(CUES[-1], position+change))
assert position == CUES[1]
assert 4*SHEET_STEP == LENGTH + 2*LEADER
assert 0 < OVERLAP*SCALE < 10 and MASK.startswith("M421")
print(f"4 sheets cover {(4*SHEET_STEP)*SCALE:.1f} mm; overlap {OVERLAP*SCALE:.1f} mm; reverse returned to cue II")
