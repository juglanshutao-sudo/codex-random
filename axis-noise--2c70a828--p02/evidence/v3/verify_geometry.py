"""Recompute the two tail observations from decimal CSV values at 70 digits."""
import csv
from decimal import Decimal, localcontext
from pathlib import Path

BASE = Path(__file__).resolve().parent
D = Decimal


def reference_beta(path):
    with path.open() as stream:
        points = [(D(r["x"]),D(r["y"])) for r in csv.DictReader(stream)]
    count = D(len(points))
    mx, my = (sum(col)/count for col in zip(*points))
    xx = sum((x-mx)**2 for x,y in points)/count
    xy = sum((x-mx)*(y-my) for x,y in points)/count
    yy = sum((y-my)**2 for x,y in points)/count
    ratio = (D("0.65")/D("1.15"))**2
    diff = yy-ratio*xx
    slope = (diff+(diff**2+4*ratio*xy**2).sqrt())/(2*xy)
    return xy,slope


with localcontext() as context:
    context.prec=70
    with (BASE/"seed8-risk.csv").open() as stream:
        risks = list(csv.DictReader(stream))
    for trial in (82,207):
        row = next(r for r in risks if r["n"]=="24" and r["sx"]=="1.15" and r["worst_trial"]==str(trial))
        xy, slope = reference_beta(BASE/f"trial-{trial}.csv")
        diff = abs(slope-D(row["worst_deming_slope"]))
        assert diff < D("1e-8")
        print(f"trial={trial} covariance={xy:.12g} slope={slope:.15g} abs_diff_csv={diff:.6g}")
