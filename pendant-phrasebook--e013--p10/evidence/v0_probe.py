"""Run from project root: python -B evidence/v0_probe.py."""
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import solve, sounding, validate

base = json.loads(Path("examples/reed-walk.json").read_text())
for label, patch, expected in [
    ("complete octave", {}, [-2]),
    ("span exceeds octave", {"bars": ["C4/4 D5/4"]}, []),
    ("fits range but every mapping has a hole",
     {"chart": {"C4": "xxxx", "D4": "xoxx"}, "bars": ["C4/2 Db4/2 D4/4"]}, []),
]:
    chart, seq = validate({**base, **patch})
    proof = solve(chart, seq)
    print(label, json.dumps(proof))
    assert proof["legal_shifts"] == expected
    if label == "complete octave":
        continuous = [(e.start,e.length) for e in sounding(seq) if e.length > 2]
        print("held or dotted spans (eighth units)", continuous)
        assert (14,3) in continuous and (22,4) in continuous
