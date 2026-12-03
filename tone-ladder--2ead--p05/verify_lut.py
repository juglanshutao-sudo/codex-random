#!/usr/bin/env python3
"""Independently replay an exported curve and plate intervals by a forward segment search."""
import argparse
import csv
import math
from pathlib import Path
import sys


def read(path, keys):
    with path.open(encoding="utf-8", newline="") as f:
        return [tuple(float(row[k]) for k in keys) for row in csv.DictReader(f, strict=True)]


def check(path):
    knots = read(path/"curve.csv", ["plate_pct","fit_pct"])
    lut = read(path/"lut.csv", ["nominal_pct","target_pct","plate_pct","plate_low_pct","plate_high_pct","predicted_pct"])
    if not all(math.isfinite(v) for row in knots+lut for v in row):
        raise ValueError("nonfinite value in exported CSV")
    if len(knots)<3 or knots[0]!=(0,0) or knots[-1]!=(100,100):
        raise ValueError("curve lacks anchored endpoints/interior")
    if any(a>=c or b>d for (a,b),(c,d) in zip(knots,knots[1:])):
        raise ValueError("invalid curve order")
    if len(lut)<3 or lut[0][:2]!=(0,0) or lut[-1][:2]!=(100,100):
        raise ValueError("LUT lacks anchored endpoints/interior")
    if any(a[0]>=b[0] or a[1]>b[1] or a[2]>b[2] for a,b in zip(lut,lut[1:])):
        raise ValueError("invalid LUT order")
    worst = 0
    for nominal, goal, plate, low, high, predicted in lut:
        if not 0<=low<=plate<=high<=100:
            raise ValueError(f"{nominal:g}% invalid input interval")
        for q in (low,plate,high):
            for (u,a),(v,b) in zip(knots,knots[1:]):
                if u<=q<=v:
                    fraction = (q-u)/(v-u)
                    out = a*(1-fraction)+b*fraction
                    break
            worst = max(worst,abs(out-goal))
            if q == plate:
                worst = max(worst, abs(out-predicted))
        # Every plateau knot at the target must be inside the reported interval.
        if any(abs(y-goal)<1e-9 and (x<low-1e-8 or x>high+1e-8) for x,y in knots):
            raise ValueError(f"{nominal:g}% incomplete plateau interval")
    if worst > 1.1e-8:
        raise ValueError(f"forward residual {worst:g} pp")
    print(f"{len(lut)} exported nodes checked | max forward residual {worst:.3g} pp")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle",type=Path)
    try:
        check(p.parse_args().bundle)
    except (ValueError, OSError, KeyError, csv.Error) as e:
        sys.exit(f"verification failed: {e}")
