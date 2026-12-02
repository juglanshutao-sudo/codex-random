"""Normalized arithmetic from The Woobles' Chick Beak, checked against its published counts."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from stitchround import compile_pattern

graph = compile_pattern("ring 4\nR2: (sc inc)*2")
counts = [len(r["stitches"]) for r in graph["rounds"]]
assert counts == [4, 6]
assert graph["rounds"][1]["stitches"][-1]["parents"] == ["1.4"]
print("External two-round check: 4 -> 6, final child anchored at 1.4.")
