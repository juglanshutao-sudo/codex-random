"""Independent numeric feasibility probe using the raw agency download."""
import csv
import json
from pathlib import Path

source = Path(__file__).resolve().parents[1] / "examples" / "difficult-run.csv"
with source.open() as data:
    samples = sorted((row["time"], float(row["value"])) for row in csv.DictReader(data))
flow = [value for _, value in samples]
# Work in absolute sample indices so interpolation uses real elapsed days.
minima = [min(range(i, i + 5), key=flow.__getitem__) for i in range(0, len(flow) - 4, 5)]
anchors = [b for a, b, c in zip(minima, minima[1:], minima[2:])
           if flow[b] * 0.9 < min(flow[a], flow[c])]
estimated = {}
for left, right in zip(anchors, anchors[1:]):
    for i in range(left, right + 1):
        raw = flow[left] + (flow[right] - flow[left]) * (i-left) / (right-left)
        estimated[i] = min(raw, flow[i])
assert len(flow) == 365 and len(anchors) > 10 and len(estimated) > 300
assert all(0 <= value <= flow[i] for i, value in estimated.items())
result = dict(days=len(flow), blocks=len(minima), turns=len(anchors),
              support=[samples[anchors[0]][0], samples[anchors[-1]][0]],
              supported_days=len(estimated),
              bfi=sum(estimated.values()) / sum(flow[i] for i in estimated))
print(json.dumps(result, indent=2))
