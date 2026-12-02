"""Frozen experiment, physical validation, and deterministic evidence exports."""
import csv
import json
from itertools import product
from math import exp, log, log2, sqrt
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from model import components, response


def write_csv(path, rows):
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def traces(model, label):
    return [
        dict(case=label, t_over_elmore=i / 32, time_ns=model.elmore_ns * i / 32,
             output_V=model.volts(i / 32))
        for i in range(129)
    ]


def analytic_checks():
    solo = response([1000], [1])
    single_error = abs(solo.crossing_ns(0.5) / log(2) - 1)
    pair = response([1000, 1000], [1, 1])
    slow, fast = (3-sqrt(5))/2, (3+sqrt(5))/2

    def exact(t):
        return 1 - (fast*exp(-slow*t) - slow*exp(-fast*t)) / (fast-slow)

    rows = []
    for t in (0.3, 1, 3, 7):
        expected = exact(t)
        actual = pair.volts(t / pair.elmore_ns)
        rows.append(dict(time_ns=t, expected_V=expected, actual_V=actual, abs_error_V=abs(actual-expected)))
    actual50 = pair.crossing_ns(0.5)
    expected50 = brentq(lambda t: exact(t) - 0.5, 0, 10)
    return rows, dict(single_rel_error=single_error, pair_expected_ns=expected50,
                      pair_actual_ns=actual50, pair_rel_error=abs(actual50/expected50-1))


def implicit_crossing(r_ohm, c_pf, dt):
    # A second assembly advances actual node voltages. Source flux enters node 1.
    # Rows carry conductance in mS, voltage in V, and time in ns.
    n = len(r_ohm)
    storage = c_pf / dt
    system = np.diag(storage)
    source = np.zeros(n)
    for node, resistance in enumerate(r_ohm):
        conductance = 1000 / resistance
        system[node, node] += conductance
        if node == 0:
            source[0] = conductance
        else:
            system[node-1, node-1] += conductance
            system[node, node-1] -= conductance
            system[node-1, node] -= conductance
    v = np.zeros(n)
    for step in range(1, 100000):
        previous = v[-1]
        v = np.linalg.solve(system, storage*v + source)
        if v[-1] >= 0.5:
            return dt * (step-1 + (0.5-previous)/(v[-1]-previous))
    raise ArithmeticError("time-domain check failed to reach half amplitude")


def refinement():
    r, c = components(8, 4, 0)
    model = response(r, c)
    target = model.crossing_ns(0.5)
    rows = []
    for steps in (40, 80, 160, 320):
        dt = model.elmore_ns / steps
        value = implicit_crossing(r, c, dt)
        error = abs(value/target - 1)
        order = log2(rows[-1]["rel_error"]/error) if rows else ""
        rows.append(dict(steps_per_elmore=steps, dt_ns=dt, modal_t50_ns=target, implicit_t50_ns=value,
                         rel_error=error, observed_order=order))
    return rows


def group_summary(rows):
    # Single-node geometries with the same load represent the same circuit.
    unique = {(r["stages"], r["taper"] if r["stages"] > 1 else 1, r["load_pf"]) for r in rows}
    errors = [abs(r["ln2_elmore_rel_error"]) for r in rows]
    return dict(rows=len(rows), unique_circuits=len(unique), minimum_abs_rel_error=min(errors, default=None),
                maximum_abs_rel_error=max(errors, default=None))


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    cases, all_traces, parts, poles = [], [], [], []
    for n, taper, load in product((1, 2, 4, 8), (0.25, 1, 4), (0, 1, 5)):
        label = f"n{n}-g{taper}-l{load}"
        r, c = components(n, taper, load)
        model = response(r, c)
        cases.append(dict(case=label, stages=n, taper=taper, load_pf=load, **model.measures()))
        all_traces.extend(traces(model, label))
        for i in range(n):
            parts.append(dict(case=label, stage=i+1, resistance_ohm=r[i], capacitance_pf=c[i]))
            poles.append(dict(case=label, slow_to_fast=i+1, time_constant_ns=model.elmore_ns/model.rates[i],
                              deficit_weight=model.weights[i]))
    analytic, benchmark = analytic_checks()
    convergence = refinement()
    slow = group_summary([r for r in cases if r["slowest_pole_share"] >= 0.98])
    mixed = group_summary([r for r in cases if r["slowest_pole_share"] <= 0.75])
    maximum_residual = max(r["pole_sum_rel_residual"] for r in cases)
    checks = {
        "known_elmore_bound": min(r["elmore_rel_error"] for r in cases) >= -1e-8,
        "ordered_crossings": all(0 < r["t10_ns"] < r["t50_ns"] < r["t90_ns"] for r in cases),
        "moment_identity": maximum_residual < 1e-8,
        "single_pole": benchmark["single_rel_error"] < 1e-9,
        "two_pole": max(max(r["abs_error_V"] for r in analytic), benchmark["pair_rel_error"]) < 1e-9,
        "time_refinement": all(b["rel_error"] < a["rel_error"] for a,b in zip(convergence, convergence[1:]))
                           and convergence[-1]["rel_error"] < 0.01 and convergence[-1]["observed_order"] > 0.8,
    }
    if not all(checks.values()) or not slow["rows"] or not mixed["rows"]:
        conclusion = "insufficient evidence"
    elif slow["maximum_abs_rel_error"] <= 0.02 and mixed["minimum_abs_rel_error"] > 0.05:
        conclusion = "supported within declared sweep"
    else:
        conclusion = "refuted on declared sweep"
    report = dict(cases=len(cases), slowest_share_at_least_98_percent=slow,
                  slowest_share_at_most_75_percent=mixed, unclassified_rows=len(cases)-slow["rows"]-mixed["rows"],
                  maximum_moment_rel_residual=maximum_residual, benchmarks=benchmark, checks=checks, conclusion=conclusion)
    for name, data in (("cases", cases), ("components", parts), ("poles", poles), ("traces", all_traces),
                       ("analytic", analytic), ("refinement", convergence)):
        write_csv(out / (name + ".csv"), data)
    write_json(out / "summary.json", report)
    return report
