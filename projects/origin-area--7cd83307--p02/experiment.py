"""Paired synthetic survey and compact summaries."""
import csv
from collections import defaultdict
from fractions import Fraction as Q
from pathlib import Path
import random

from area import METHODS, inspect_ring

FAMILIES = ("rectangle", "notch", "sliver")
EXPONENTS = (12, 24, 28, 32, 36, 40, 44, 48, 52, 56)


def specimen(family, seed):
    """Independent dimensions within a family, held fixed across offsets and methods."""
    rng = random.Random(seed)
    w = Q(rng.randint(501, 1401), 100)
    h = Q(rng.randint(201, 801), 100)
    x0, y0 = Q(rng.randrange(100), 100), Q(rng.randrange(100), 100)
    if family == "rectangle":
        ring = [(0, 0), (w, 0), (w, h), (0, h)]
    elif family == "notch":
        cut, ledge = w * Q(3, 5), h * Q(2, 5)
        ring = [(0, 0), (w, 0), (w, ledge), (cut, ledge), (cut, h), (0, h)]
    elif family == "sliver":
        # Almost collinear parallelogram. Horizontal and vertical extents are comparable.
        span, height = w * 1024, h / 10000
        ring = [(0, 0), (span, span), (span, span + height), (0, height)]
    else:
        raise ValueError(f"unknown family {family}")
    return [(x0+x, y0+y) for x,y in ring]


def write_csv(path, records):
    records = iter(records)
    first = next(records)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(first), lineterminator="\n")
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(records)


def survey(seeds, exponents):
    for family in FAMILIES:
        for seed in seeds:
            polygon = specimen(family, seed)
            for winding in ("ccw", "cw"):
                ring = polygon if winding == "ccw" else polygon[:1] + polygon[:0:-1]
                for exponent in (None, *exponents):
                    offset = 0 if exponent is None else 2 ** exponent
                    case = dict(family=family, seed=seed, winding=winding, offset=offset)
                    shifted = [(x+offset, y+offset) for x,y in ring]
                    for measure in inspect_ring(shifted):
                        yield {**case, **measure}


def run_survey(out, seeds, exponents):
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    rows = list(survey(seeds, exponents))
    write_csv(out / "raw.csv", rows)
    groups = defaultdict(list)
    for row in rows:
        groups[row["family"], row["offset"], row["method"]].append(row)
    summary = []
    for (family, offset, method), cases in groups.items():
        totals = {key:sum(r[key] for r in cases) for key in ("input_fail","arithmetic_fail","total_fail")}
        summary.append(dict(family=family, offset=offset, method=method, cases=len(cases),
                            sign_errors=sum(1-r["sign_match"] for r in cases), **totals))
    write_csv(out / "by_offset.csv", summary)
    frontiers = []
    for family in FAMILIES:
        for method in METHODS:
            cells = sorted((r for r in summary if r["family"] == family and r["method"] == method),
                           key=lambda r:r["offset"])
            for key in ("input_fail","arithmetic_fail","total_fail"):
                crossed = [r["offset"] for r in cells if 2*r[key] >= r["cases"]]
                frontiers.append(dict(family=family,method=method,metric=key,
                                      first_sample=crossed[0] if crossed else None,
                                      all_crossing_samples=" ".join(map(str,crossed))))
    write_csv(out / "frontiers.csv", frontiers)
    comparisons = []
    for hypothesis, offsets, baseline, treatment, metric in (
        ("H1", {2**p for p in (28,32,36,40)}, "raw", "translated", "arithmetic_fail"),
        ("H2", {2**52,2**56}, "translated", "local_input", "total_fail"),
    ):
        base = [r for r in rows if r["method"] == baseline and r["offset"] in offsets]
        test = [r for r in rows if r["method"] == treatment and r["offset"] in offsets]
        b = sum(r[metric] for r in base)
        t = sum(r[metric] for r in test)
        full_grid = {r["offset"] for r in base} == offsets
        verdict = ("supported" if b and 2*t<=b else "falsified") if full_grid else "incomplete grid"
        comparisons.append(dict(hypothesis=hypothesis,pairs=len(base),metric=metric,
                                baseline=baseline,baseline_failures=b,treatment=treatment,
                                treatment_failures=t,verdict=verdict))
    write_csv(out / "comparisons.csv", comparisons)
    return len(rows), comparisons
