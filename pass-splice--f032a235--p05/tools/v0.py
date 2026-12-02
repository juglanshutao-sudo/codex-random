"""Independent spike: raw same-depth candidates from two fixed public excerpts."""
from pathlib import Path
from fractions import Fraction

root = Path(__file__).resolve().parents[1] / "examples/forge"
runs = []
for name in ["main", "repeat"]:
    lines = (root / (name + ".las")).read_text().split("~ASCII\n")[1].splitlines()
    runs.append({Fraction(line.split()[0]): line.split()[1] for line in lines})
overlap = sorted(runs[0].keys() & runs[1].keys())
depth = overlap[0]
assert (depth, runs[0][depth], runs[1][depth]) == (Fraction("3200.5"), "222.7998", "228.3822")
print(f"distinct observed depths = {len(runs[0].keys() | runs[1].keys())}")
print(f"shared depths = {len(overlap)}")
print(f"first overlap = {float(depth)} ft; GR_STGC = {runs[0][depth]} main, {runs[1][depth]} repeat GAPI")
print(f"exact depth in m = {depth * Fraction('0.3048')} (rational)")
