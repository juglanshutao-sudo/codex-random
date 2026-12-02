"""Replay Queue Orbit on a held-out workload and aging-threshold grid."""
import argparse
from collections import defaultdict
from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path
import random
from statistics import median
import tempfile

from orbit import ENVS, Job, digest, draw_trace, job_rows, metrics, nonnegative_int, run, write_csv


ROOTS = (20261202, 20261203)
AGES = (0, 6, 12, 48, 150)
MODELS = ("unit", "mixed")
REPS = 32


def service_trace(jobs, model, root, env, rep):
    if model == "unit":
        return list(jobs)
    if model != "mixed":
        raise ValueError("unknown service model")
    payload = f"orbit-service/v1/{root}/{env}/{rep}".encode("ascii")
    rng = random.Random(int.from_bytes(hashlib.sha256(payload).digest()[:8], "big"))
    sizes = [.25, 1.75] * (len(jobs)//2) + [1.] * (len(jobs)%2)
    rng.shuffle(sizes)
    return [replace(job, service=size) for job, size in zip(jobs, sizes)]


def dispatch_stats(served):
    row = {"total_wait": math.fsum(s.wait for s in served)}
    for cls in ("H", "L"):
        stats = metrics([s.wait for s in served if s.job.cls == cls])
        row.update({f"{key}_{cls}": stats[key] for key in ("count", "p95", "long_fraction")})
    return row


def witness_rows():
    rows = []
    for label, low, high in (("short-low", .25, 10.), ("short-high", 10., .25)):
        jobs = [Job(0, 0., "H", 1.), Job(1, .1, "L", low), Job(2, .2, "H", high)]
        for policy in ("fifo", "strict", "aging"):
            for s in run(jobs, policy, 12):
                rows.append(dict(scenario=label, policy=policy, **vars(s.job),
                                 start=s.start, wait=s.wait))
    return rows


def summarize(groups):
    results = []
    for (env, model, age), measurements in groups.items():
        # Every trace must contain both classes to enter these paired P95 summaries.
        observed = [r for r in measurements if None not in r[:2]]
        differences = [r[2] for r in measurements]
        results.append(dict(env=env, model=model, age=age, traces=len(measurements),
                            observed_pairs=len(observed), missing_pairs=len(measurements)-len(observed),
                            low_gain_median=median(r[0] for r in observed) if observed else None,
                            high_cost_median=median(r[1] for r in observed) if observed else None,
                            total_delta_min=min(differences), total_delta_median=median(differences),
                            total_delta_max=max(differences)))
    return results


def sweep(out):
    groups = defaultdict(list)
    rows = []
    for root in ROOTS:
        for env in ENVS:
            for rep in range(REPS):
                arrivals, _ = draw_trace(root, env, rep)
                for model in MODELS:
                    jobs = service_trace(arrivals, model, root, env, rep)
                    common = dict(root=root, env=env, replicate=rep, model=model,
                                  sha256=digest(jobs), workload=math.fsum(j.service for j in jobs))
                    strict = dispatch_stats(run(jobs, "strict"))
                    fifo = run(jobs, "fifo")
                    rows += [dict(**common, policy="strict", age=None, **strict),
                             dict(**common, policy="fifo", age=None, **dispatch_stats(fifo))]
                    for age in AGES:
                        schedule = run(jobs, "aging", age)
                        if age == 0 and schedule != fifo:
                            raise ValueError("age zero deviated from FIFO")
                        aging = dispatch_stats(schedule)
                        rows.append(dict(**common, policy="aging", age=age, **aging))
                        l_gain = h_cost = None
                        if aging["count_L"] and aging["count_H"]:
                            l_gain = strict["p95_L"] - aging["p95_L"]
                            h_cost = aging["p95_H"] - strict["p95_H"]
                        groups[env, model, age].append((l_gain, h_cost,
                              aging["total_wait"] - strict["total_wait"]))
    summary = summarize(groups)
    witnesses = witness_rows()
    for filename, data in (("raw.csv", rows), ("summary.csv", summary), ("witness.csv", witnesses)):
        write_csv(out/filename, data, list(data[0]))
    return dict(arrival_traces=len(ROOTS)*len(ENVS)*REPS, dispatch_schedules=len(rows),
                exploratory=True, roots=list(ROOTS), reps=REPS, ages=list(AGES),
                service_models=list(MODELS), missing_pairs=sum(row["missing_pairs"] for row in summary))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    experiment = sub.add_parser("sweep", help="regenerate the fixed exploratory experiment")
    trace = sub.add_parser("trace", help="export one input trace for orbit.py replay")
    trace.add_argument("--seed", type=int, default=ROOTS[0])
    trace.add_argument("--profile", choices=ENVS, default="burst")
    trace.add_argument("--rep", type=nonnegative_int, default=0)
    trace.add_argument("--model", choices=MODELS, default="mixed")
    for p in (experiment, trace):
        p.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    try:
        if args.out.exists():
            raise ValueError("output directory already exists; choose a new path")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
            out = Path(tmp) / "result"
            out.mkdir()
            if args.command == "trace":
                arrivals, _ = draw_trace(args.seed, args.profile, args.rep)
                jobs = service_trace(arrivals, args.model, args.seed, args.profile, args.rep)
                write_csv(out/"arrivals.csv", job_rows(jobs), ["id", "arrival", "cls", "service"])
                result = {"jobs": len(jobs), "sha256": digest(jobs)}
            else:
                result = sweep(out)
            (out/"report.json").write_text(json.dumps(result, indent=2)+"\n")
            out.rename(args.out)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError) as e:
        parser.exit(2, f"sensitivity: {e}\n")


if __name__ == "__main__":
    main()
