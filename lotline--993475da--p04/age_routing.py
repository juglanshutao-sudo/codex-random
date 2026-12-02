"""Exploratory routing sensitivity using only the headcount and elapsed service."""
from collections import deque
import json
import math
from statistics import fmean

from model import LAWS, Visit, choose, quantile, simulate, waits, workload
from study import BOOT, DEFAULT_SEED, LOADS, MEASURED, REPS, SERVERS, WARM, interval, table


def estimated_wait(law, service_start, arrival, count):
    """Minutes of outstanding work predicted from information visible now."""
    if count == 0:
        return 0.
    elapsed = arrival - service_start
    if law == "exponential":
        remaining = 1.
    elif law == "constant":
        remaining = max(0., 1. - elapsed)
    else:
        # Anyone still in service at age .5 must be a long basket.
        # Compare event times in the same arithmetic as service completions.
        # Subtracting 0.08 from 0.58 would round just below the age boundary.
        mean_work = 1. if arrival < service_start + .5 else 5.5
        remaining = max(0., mean_work - elapsed)
    return remaining + (count - 1)


def simulate_elapsed(baskets, servers, law):
    if servers < 1 or law not in LAWS:
        raise ValueError("invalid server count or basket law")
    lines = [deque() for _ in range(servers)]
    visits = []
    for arrival, work, tie in baskets:
        scores = []
        for line in lines:
            while line and line[0].finish <= arrival:
                line.popleft()
            service_start = line[0].start if line else arrival
            scores.append(estimated_wait(law, service_start, arrival, len(line)))
        k = choose(scores, tie)
        line = lines[k]
        start = max(arrival, line[-1].finish) if line else arrival
        end = start + work
        if not math.isfinite(end) or end <= start:
            raise ValueError("time range exceeds usable floating-point resolution")
        visit = Visit(k, start, end)
        line.append(visit)
        visits.append(visit)
    return visits


def run_age(out, seed=DEFAULT_SEED, reps=REPS, warm=WARM, measured=MEASURED):
    if reps < 2 or measured < 1 or warm < 0:
        raise ValueError("require at least 2 replications, positive measured and warmup >= 0")
    rep_rows, summary = [], []
    for law in LAWS:
        for load in LOADS:
            cell = []
            for rep in range(reps):
                jobs = workload(seed, rep, SERVERS, load, law, warm + measured)
                assignments = {
                    "pool": simulate(jobs, SERVERS, "pool"),
                    "shortest": simulate(jobs, SERVERS, "shortest"),
                    "elapsed": simulate_elapsed(jobs, SERVERS, law),
                }
                tails = {key: quantile(waits(jobs[warm:], visits[warm:])) for key, visits in assignments.items()}
                row = dict(law=law, load=load, rep=rep, measured=measured, **tails,
                           shortest_minus_elapsed=tails["shortest"] - tails["elapsed"],
                           elapsed_minus_pool=tails["elapsed"] - tails["pool"],
                           control=None, compared_starts=0, max_start_error=None)
                if law in ("constant", "exponential"):
                    control = "pool" if law == "constant" else "shortest"
                    errors = (abs(a.start - b.start) for a, b in zip(assignments["elapsed"], assignments[control], strict=True))
                    row.update(control=control, compared_starts=len(jobs), max_start_error=max(errors))
                cell.append(row)
            item = dict(law=law, load=load, reps=reps)
            for p in ("pool", "shortest", "elapsed"):
                item[p] = fmean(r[p] for r in cell)
            for contrast in ("shortest_minus_elapsed", "elapsed_minus_pool"):
                estimates = [r[contrast] for r in cell]
                lo, hi = interval(estimates, f"{seed}/{law}/{load}/age/{contrast}")
                item.update({contrast: fmean(estimates), contrast + "_low": lo, contrast + "_high": hi})
            item["compared_starts"] = sum(r["compared_starts"] for r in cell)
            errors = [r["max_start_error"] for r in cell if r["max_start_error"] is not None]
            item["max_start_error"] = max(errors, default=None)
            rep_rows.extend(cell)
            summary.append(item)
    table(out / "replications.csv", rep_rows)
    table(out / "summary.csv", summary)
    control_error = max(r["max_start_error"] for r in summary if r["max_start_error"] is not None)
    report = dict(seed=seed, replications=reps, warmup=warm, measured=measured, servers=SERVERS,
                  bootstrap_draws=BOOT, compared_starts=sum(r["compared_starts"] for r in summary),
                  max_start_error=control_error, control_tolerance=1e-9,
                  controls_pass=(control_error <= 1e-9))
    (out / "study.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return report
