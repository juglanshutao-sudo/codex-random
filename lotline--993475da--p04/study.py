"""Fixed design, replication-level statistics and finite-window diagnostics."""
import csv
import json
import random
from pathlib import Path
from statistics import fmean

from model import LAWS, POLICIES, erlang_wait, quantile, simulate, waits, workload

LOADS = (0.55, 0.80, 0.92)
DEFAULT_SEED = 20261201
REPS, WARM, MEASURED, SERVERS = 48, 1500, 3000, 3
BOOT = 1999
MARGIN = 0.25


def table(path, rows):
    with Path(path).open("w", encoding="utf-8", newline="") as dest:
        writer = csv.DictWriter(dest, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def interval(values, seed):
    rng = random.Random(seed)
    draws = [fmean(rng.choices(values, k=len(values))) for _ in range(BOOT)]
    return quantile(draws, .025), quantile(draws, .975)


def finite_window(baskets, visits, warm, policy):
    # A short observation starts mid-stream. Replay exactly these arrivals from
    # empty for a matched comparison. Also record what a start-only log can see.
    window = baskets[warm:warm + 60]
    hot = visits[warm:warm + 60]
    cold = simulate(window, SERVERS, policy)
    full = waits(window, hot)
    cutoff = window[-1].arrival
    seen = [w for w, v in zip(full, hot) if v.start <= cutoff]
    return dict(policy=policy, customers=len(window), starts_seen=len(seen),
                warm_p95=quantile(full), cold_p95=quantile(waits(window, cold)),
                seen_p95=quantile(seen) if seen else None)


def run(out, seed=DEFAULT_SEED, reps=REPS, warm=WARM, measured=MEASURED):
    if reps < 2 or measured < 60 or warm < 0:
        raise ValueError("require at least 2 replications, 60 measured arrivals, and warmup >= 0")
    rep_rows, summary, diagnostics, calibration = [], [], [], []
    for law in LAWS:
        for load in LOADS:
            cell = []
            for rep in range(reps):
                jobs = workload(seed, rep, SERVERS, load, law, warm + measured)
                paired = {}
                row = dict(law=law, load=load, rep=rep, n=measured)
                for policy in POLICIES:
                    visits = simulate(jobs, SERVERS, policy)
                    w = waits(jobs[warm:], visits[warm:])
                    paired[policy] = w
                    row[f"{policy}_p95"] = quantile(w)
                    row[f"{policy}_mean"] = fmean(w)
                    if law == "mixed" and load == .92:
                        diag = finite_window(jobs, visits, warm, policy)
                        diagnostics.append(dict(rep=rep, **diag))
                row["delta"] = row["shortest_p95"] - row["pool_p95"]
                row["pool_slower_count"] = sum(a > b + 1e-10 for a, b in zip(paired["pool"], paired["shortest"]))
                cell.append(row)
            lo, hi = interval([r["delta"] for r in cell], f"{seed}/{law}/{load}/paired")
            summary.append(dict(law=law, load=load, reps=reps, pooled=fmean(r["pool_p95"] for r in cell),
                                shortest=fmean(r["shortest_p95"] for r in cell), delta=fmean(r["delta"] for r in cell),
                                ci_low=lo, ci_high=hi, pool_slower_fraction=sum(r["pool_slower_count"] for r in cell)/(reps*measured)))
            if law == "exponential":
                means = [r["pool_mean"] for r in cell]
                exact = erlang_wait(SERVERS, load)
                lo, hi = interval(means, f"{seed}/{load}/mean")
                calibration.append(dict(load=load, analytical=exact, empirical=fmean(means), ci_low=lo, ci_high=hi,
                                        relative_error=(fmean(means) - exact) / exact))
            rep_rows.extend(cell)
    table(out / "replications.csv", rep_rows)
    table(out / "summary.csv", summary)
    table(out / "finite_window.csv", diagnostics)
    table(out / "calibration.csv", calibration)
    primary = next(s for s in summary if s["law"] == "mixed" and s["load"] == .80)
    decision = "supported" if primary["ci_low"] > MARGIN else "refuted" if primary["ci_high"] <= MARGIN else "inconclusive"
    manifest = dict(seed=seed, replications=reps, warmup=warm, measured=measured, servers=SERVERS,
                    bootstrap_draws=BOOT, primary_margin=MARGIN, primary_decision=decision, primary=primary)
    (out / "study.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return manifest
