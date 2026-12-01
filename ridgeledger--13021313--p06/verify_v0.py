"""Replay the manually marked initial experiment."""
import json
from pathlib import Path
from swings import trace_swings

root = Path(__file__).resolve().parent
case = json.loads((root / "samples/v0-profile.json").read_text())
points = list(enumerate(case["metres"], 1))
for policy in ("qualified", "include"):
    turns = trace_swings(points, case["threshold_m"], policy)
    marks = [[turn[k] for k in ("from_point", "to_point", "decision_point", "delta_m")] for turn in turns]
    assert marks == case[policy], marks
    print(policy, marks)
