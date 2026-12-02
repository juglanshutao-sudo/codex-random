"""Generate the prespecified study, including raw observations and witnesses."""
import argparse
import csv
import itertools
import json
import math
import statistics
from pathlib import Path

from curve_budget import METHODS, Series


BUDGETS = (5, 8, 16, 33, 65)
FACTORS = {"pulse": (1, 2, 4, 8), "sine": (2, 8, 16, 32)}
EPS = 1e-12


def cases():
    for family, factors in FACTORS.items():
        for factor, phase, budget in itertools.product(factors, range(8), BUDGETS):
            yield family, factor, phase, budget


def trace(family, factor, phase):
    x = list(range(257))
    if family == "pulse":
        peaks = [i + phase for i in (31,86,141,196)]
        y = [sum((-1)**j * max(0, 1-abs(i-center)/factor)
                 for j, center in enumerate(peaks)) for i in x]
        return Series(x, y), peaks
    if family != "sine":
        raise ValueError("unknown trace family")
    # Evaluate a single period modulo one turn. Snap analytic zeros so
    # floating-point remnants of sin(pi) cannot masquerade as signal.
    def sine(i):
        turn = (i*factor*8 + phase*256) % 2048
        if turn in (0, 1024):
            return 0.0
        return math.sin(2*math.pi * turn/2048)
    return Series(x, [sine(i) for i in x]), []


def evaluate(family, factor, phase, budget):
    series, peaks = trace(family, factor, phase)
    rows, selections = [], {}
    for method in METHODS:
        idx = series.select(method, budget)
        selections[method] = idx
        hits = len(set(idx) & set(peaks)) if peaks else None
        rows.append(dict(family=family, factor=factor, phase=phase, budget=budget,
                         method=method, events=len(peaks), retained=hits,
                         **series.scores(idx)))
    return rows, selections


def write_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_witness(out, name, rows, selections):
    first = rows[0]
    family, factor, phase = (first[key] for key in ("family","factor","phase"))
    series, peaks = trace(family, factor, phase)
    write_table(out / (name + ".csv"), [dict(x=x, y=y) for x, y in zip(series.x, series.y)])
    document = {"budget": first["budget"], "family": family, "factor": factor, "phase": phase,
                "peaks": peaks, "camera": [96,40], "indices": selections, "scores": rows}
    (out / (name + ".json")).write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    examples = out / "examples"
    examples.mkdir(exist_ok=True)
    raw, examples_found = [], {}
    h2, h3 = 0, 0
    for case in cases():
        rows, selections = evaluate(*case)
        raw.extend(rows)
        by_method = {r["method"]: r for r in rows}
        uniform, extrema, lttb = (by_method[m] for m in METHODS)
        name = None
        if case[0] == "pulse":
            if extrema["retained"] > uniform["retained"] and extrema["rmse"] > uniform["rmse"] + EPS:
                h2 += 1
                name = "pulse-reversal"
        else:
            dr = lttb["rmse"] - extrema["rmse"]
            dp = lttb["pixel_loss"] - extrema["pixel_loss"]
            if abs(dr) > EPS and abs(dp) > EPS and dr*dp < 0:
                h3 += 1
                name = "sine-reversal"
        if name and name not in examples_found:
            write_witness(examples, name, rows, selections)
            examples_found[name] = list(case)
    write_table(out / "raw.csv", raw)
    aggregates = []
    for family, budget, method in itertools.product(FACTORS, BUDGETS, METHODS):
        group = [r for r in raw if (r["family"], r["budget"], r["method"]) == (family,budget,method)]
        aggregates.append(dict(family=family,budget=budget,method=method,cases=len(group),
                               mean_rmse=statistics.mean(r["rmse"] for r in group),
                               mean_pixel_loss=statistics.mean(r["pixel_loss"] for r in group),
                               apex_recall=statistics.mean(r["retained"]/r["events"] for r in group)
                               if family == "pulse" else None))
    write_table(out / "by-budget.csv", aggregates)
    recalls = {m: statistics.mean(r["retained"]/r["events"] for r in raw
                                   if r["family"] == "pulse" and r["method"] == m) for m in METHODS}
    # Comparisons count method ties explicitly and use the same number of cases per budget.
    counts = {}
    for family, metric in itertools.product(FACTORS, ("rmse", "pixel_loss")):
        deltas = []
        for i in range(0, len(raw), len(METHODS)):
            group = {r["method"]: r for r in raw[i:i + len(METHODS)]}
            if group["lttb"]["family"] == family:
                deltas.append(group["lttb"][metric] - group["extrema"][metric])
        counts[family + "_" + metric] = dict(lttb_lower=sum(v < -EPS for v in deltas),
                                              extrema_lower=sum(v > EPS for v in deltas),
                                              ties=sum(abs(v) <= EPS for v in deltas))
    summary = dict(cases=len(raw)//len(METHODS), evaluations=len(raw), comparison_tolerance=EPS,
                   average_apex_recall=recalls, paired_counts=counts,
                   H1=recalls["extrema"] > recalls["uniform"] + EPS,
                   H2_pulse_reversals=h2, H3_sine_reversals=h3,
                   cases_per_family=len(raw)//(2*len(METHODS)), witnesses=examples_found)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results"))
    print(json.dumps(run(parser.parse_args().out), indent=2))
