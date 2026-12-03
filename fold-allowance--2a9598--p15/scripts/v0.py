"""Executable feasibility gate for reader-order pairing and the Adobe example."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geometry import PT_PER_MM, faces, layers

values = [round(x * PT_PER_MM, 7) for x in layers(4, {"spread_pt": 24})]
pairs = list(faces(1, 4))
assert values == [0, 4, 8, 12]
assert pairs == [((16, 1), (2, 15)), ((14, 3), (4, 13)),
                 ((12, 5), (6, 11)), ((10, 7), (8, 9))]
assert list(faces(17, 1)) == [((20, 17), (18, 19))]
print("4 sheets, 24 pt spread. Single-page offsets in pt:", values)
print("Recto / verso, outside to centre:", pairs)
print("Next signature starts with zero offset:", layers(1, {"caliper_mm": .15}))
