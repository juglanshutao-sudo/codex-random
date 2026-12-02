"""Minimal executable reproduction of the BOLD portion of BIDS Example 1."""
import json
import sys
from pathlib import Path

project = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(project))
from inheritance import chains, entities, levels

root = project / "examples/raw"
sidecars = {p.relative_to(root): entities(p.name) for p in root.rglob("*bold.json")}
before = {p: json.loads((root / p).read_text()) for p in sidecars}
after = {**before, Path("task-rest_bold.json"): json.loads((project / "examples/proposal.json").read_text())}
results = []
for scan in sorted(root.rglob("*.nii.gz")):
    groups = levels(scan.relative_to(root), sidecars)
    row = []
    for version in (before, after):
        trace = chains(groups, version)
        row.append([trace[key][-1]["value"] for key in ("RepetitionTime", "EchoTime")])
    results.append(row)
    print(scan.name, "before/after [TR, TE]:", row)
assert results == [[[1, .04], [2, .04]], [[3, .04], [3, .04]]]
print("PASS independent literal expectations, both scans")
