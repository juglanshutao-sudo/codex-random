"""Reproduce the pre-registered sweep and the ULP-scale sensitivity experiment."""
import argparse
import csv
from fractions import Fraction as F
import json
import math
from pathlib import Path
import statistics
import sys

import mpmath as mp

from lens import METHODS, area, mp_exact, reference

RATIOS = (F(1, 64), F(1, 2), F(1))
SCALES = (-200, 0, 200)
POWERS = range(2, 57, 2)


def fmt(x):
    return mp.nstr(x, 32)


def measure(R, r, gap):
    """Compare to both original and represented geometries using exact input ratios."""
    ideal_d = R + r - gap
    Rf, rf, df = map(float, (R, r, ideal_d))
    actual = tuple(map(F, (Rf, rf, df)))
    actual_gap = actual[0] + actual[1] - actual[2]
    with mp.workdps(100):
        expected = reference(*actual)
        ideal = reference(R, r, ideal_d)
        scale = mp_exact(R)**2
        record = {
            "requested_gap_over_R": fmt(mp_exact(gap/R)),
            "actual_gap_over_R": fmt(mp_exact(actual_gap/R)),
            "distance_hex": df.hex(),
            "actual_area_over_R2": fmt(expected/scale),
            "ideal_area_over_R2": fmt(ideal/scale),
            "input_rel_signed": fmt((expected-ideal)/ideal) if ideal else "",
        }
        for name in METHODS:
            estimate = area(Rf, rf, df, name)
            signed = (mp.mpf(estimate) - expected)/scale
            record[name+"_area_over_R2"] = fmt(mp.mpf(estimate)/scale)
            record[name+"_signed_over_R2"] = fmt(signed)
            record[name+"_abs_over_R2"] = fmt(abs(signed))
            record[name+"_rel"] = fmt(abs(signed)*scale/expected) if expected else ""
        return record


def preset(ratio, k, s):
    R = F(2)**s
    return {"scale": s, "ratio": str(ratio), "k": k,
            **measure(R, R*ratio, R*ratio/F(2)**k)}


def write_rows(path, rows):
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = [preset(r, k, s) for s in SCALES for r in RATIOS for k in POWERS]
    write_rows(out / "sweep.csv", rows)
    scaled = [r for r in rows if r["scale"] == 0]
    primary = [r for r in scaled if r["k"] >= 24 and r["series_rel"]]
    medians = {m: statistics.median(float(r[m+"_rel"]) for r in primary) for m in METHODS}
    nonpositive = {m: sum(float(r[m+"_area_over_R2"]) <= 0 for r in primary) for m in METHODS}
    worst = max(float(r["series_rel"]) for r in primary)
    oracle_gap = []
    # All distinct normalized geometries, including the ideal input at collapsed gaps.
    with mp.workdps(140):
        for r in scaled:
            ratio, k = F(r["ratio"]), r["k"]
            ideal_d = 1+ratio-ratio/F(2)**k
            for d in {ideal_d, F(float(ideal_d))}:
                a = reference(1, ratio, d, 100)
                b = reference(1, ratio, d, 140)
                oracle_gap.append(float(abs(a/b-1)) if b else 0.)
    scale_discrepancies = 0
    for base in scaled:
        for other in rows:
            if (other["k"], other["ratio"]) == (base["k"], base["ratio"]):
                scale_discrepancies += any(other[m+"_area_over_R2"] != base[m+"_area_over_R2"]
                                          for m in METHODS)
    summary = {
        "python": sys.version.split()[0], "mpmath": mp.__version__,
        "sweep_rows": len(rows), "distinct_shapes": len(scaled),
        "primary_positive": len(primary),
        "collapsed_shapes": sum(not r["series_rel"] for r in scaled),
        "first_collapsed_k": {str(r): min(x["k"] for x in scaled
                                           if x["ratio"] == str(r) and not x["series_rel"])
                              for r in RATIOS},
        "primary_median_relative": medians, "primary_nonpositive": nonpositive,
        "primary_worst_series_relative": worst,
        "primary_median_improvement": medians["acos"]/medians["series"],
        "hypothesis_met": worst < 1e-10 and medians["acos"] >= 1000*medians["series"],
        "max_oracle_relative_change_100_to_140_digits": max(oracle_gap),
        "normalized_area_scale_mismatches": scale_discrepancies,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    return summary


def sensitivity(out):
    """Secondary sweep in units of the spacing immediately below external contact."""
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for r in RATIOS:
        tangent = 1+r
        ulp = tangent - F(math.nextafter(float(tangent), 0))
        for n in (-4, 0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 16, 32):
            g = ulp * F(n, 4)
            rows.append({"ratio": str(r), "requested_gap_lower_ulps": str(F(n, 4)),
                         **measure(F(1), r, g)})
    write_rows(out / "sensitivity.csv", rows)
    return {"rows": len(rows), "positive_ideal_collapsed":
            sum(float(r["requested_gap_over_R"]) > 0 and not r["series_rel"] for r in rows)}


def main():
    parser = argparse.ArgumentParser(description="双圆盘外切误差实验")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd in ("run", "sensitivity"):
        sub.add_parser(cmd).add_argument("--out", type=Path, default=Path("results"))
    sample = sub.add_parser("case")
    sample.add_argument("--ratio", choices=tuple(map(str, RATIOS)), default="1/2")
    sample.add_argument("--k", type=int, choices=range(2, 57), default=44)
    sample.add_argument("--scale", type=int, choices=SCALES, default=0)
    args = parser.parse_args()
    if args.cmd == "case":
        data = preset(F(args.ratio), args.k, args.scale)
    elif args.cmd == "sensitivity":
        data = sensitivity(args.out)
    else:
        data = run(args.out)
    print(json.dumps(data, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
