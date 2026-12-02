"""Independent arithmetic prototype, executed before the production CLI."""
import csv
from pathlib import Path

sample = Path(__file__).resolve().parents[1] / "examples" / "deer-creek"
with (sample / "observations.csv").open() as f:
    observations = list(csv.DictReader(f))
with (sample / "published.csv").open() as f:
    published = [float(r["flow_cfs"]) for r in csv.DictReader(f)]
xs = [float(r["position"]) for r in observations]
widths = [(right - left) / 2 for left, right in zip([xs[0]] + xs[:-1], xs[1:] + [xs[-1]])]
areas = [w * float(r["depth"]) for w, r in zip(widths, observations)]
flows = [a * float(r["v06"] or 0) for a, r in zip(areas, observations)]
delta = [abs(a - b) for a, b in zip(flows, published)]
print(f"{len(xs)} stations | width {sum(widths):.3f} ft | area {sum(areas):.3f} ft2")
print(f"observations {sum(flows):.6f} cfs | printed instrument total 59.7613 cfs")
print(f"largest absolute station difference {max(delta):.6f} cfs at St {delta.index(max(delta))}")
assert len(xs) == len(published) == 30
assert abs(sum(areas) - 51.550) < 1e-10 and max(delta) < 0.0005
assert abs(sum(flows) - 59.7613) < 0.001
