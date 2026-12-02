"""Queue Orbit: finite single-server scheduling experiments, Python standard library."""
import argparse
import csv
import hashlib
import json
import math
import random
import statistics as st
import tempfile
from collections import deque
from dataclasses import dataclass
from pathlib import Path

POLICIES = ("fifo", "strict", "aging")
ENVS = ("light", "burst")
CLASSES = ("H", "L")
ROOT = 20261201
AGE = 12.0


@dataclass(frozen=True)
class Job:
    id: int
    arrival: float
    cls: str
    service: float


@dataclass(frozen=True)
class Served:
    job: Job
    start: float

    @property
    def wait(self):
        return self.start - self.job.arrival


def draw_trace(root, env, replicate):
    if env not in ENVS:
        raise ValueError("unknown traffic profile")
    seeds, arrivals = {}, []
    for cls in CLASSES:
        material = f"orbit-v1/{root}/{env}/{replicate}/{cls}".encode("ascii")
        seeds[cls] = int.from_bytes(hashlib.sha256(material).digest()[:8], "big")
        rng = random.Random(seeds[cls])
        segments = [(0, 300, .18)] if cls == "L" else [(0, 300, .40)]
        if cls == "H" and env == "burst":
            segments = [(0, 40, .30), (40, 180, 1.25), (180, 300, .30)]
        for begin, end, rate in segments:
            t = begin + rng.expovariate(rate)
            while t < end:
                arrivals.append((t, cls))
                t += rng.expovariate(rate)
    jobs = [Job(i, t, cls, 1.0) for i, (t, cls) in enumerate(sorted(arrivals))]
    return jobs, seeds


def starvation_trace():
    return [Job(0, 0, "H", 1), Job(1, .25, "L", 1)] + [
        Job(i+2, i+.5, "H", 1) for i in range(64)]


def run(jobs, policy, age=AGE):
    if policy not in POLICIES or not math.isfinite(age) or age < 0:
        raise ValueError("invalid policy or aging threshold")
    if len({j.id for j in jobs}) != len(jobs):
        raise ValueError("job IDs must be unique")
    for j in jobs:
        if (j.cls not in CLASSES or not math.isfinite(j.arrival) or j.arrival < 0
                or not math.isfinite(j.service) or j.service <= 0):
            raise ValueError(f"invalid class, arrival or service on job {j.id}")
    order = sorted(jobs, key=lambda j: (j.arrival, j.id))
    pending = {"H": deque(), "L": deque()}
    high, low = pending["H"], pending["L"]
    idx, now, served = 0, 0.0, []
    while idx < len(order) or high or low:
        if not high and not low:
            now = max(now, order[idx].arrival)
        while idx < len(order) and order[idx].arrival <= now:
            pending[order[idx].cls].append(order[idx])
            idx += 1
        # An older low job always matures before a younger low job.
        if not high:
            queue = low
        elif not low:
            queue = high
        elif policy == "fifo" or (policy == "aging" and now-low[0].arrival >= age):
            first_high = (high[0].arrival, high[0].id)
            first_low = (low[0].arrival, low[0].id)
            queue = low if first_low < first_high else high
        else:
            queue = high
        job = queue.popleft()
        served.append(Served(job, now))
        after = now + job.service
        if not math.isfinite(after) or after <= now:
            raise ValueError(f"service completion outside representable time on job {job.id}")
        now = after
    return served


def metrics(waits):
    if not waits:
        return dict(count=0, mean=None, median=None, p95=None, maximum=None,
                    long_count=0, long_fraction=None)
    sorted_waits = sorted(waits)
    long_count = sum(w >= 40 for w in waits)
    return dict(count=len(waits), mean=st.fmean(waits), median=st.median(waits),
                p95=sorted_waits[math.ceil(.95*len(waits))-1], maximum=sorted_waits[-1],
                long_count=long_count, long_fraction=long_count/len(waits))


def median_interval(values):
    """Two-sided distribution-free interval for a population median, equal-tail ≥95%."""
    values = sorted(values)
    n = len(values)
    x = 0
    tail = 0
    for i in range(n//2):
        tail += math.comb(n, i)
        if 40*tail > 2**n:
            break
        x = i+1
    if not x:
        return None
    return [values[x-1], values[n-x]]


def write_csv(path, rows, fields):
    with path.open("w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def job_rows(jobs):
    return [vars(j) for j in jobs]


def digest(jobs):
    # CSV has no separate integer and floating-point time types. Match parsed values.
    rows = [dict(id=j.id, arrival=float(j.arrival) if j.arrival else 0.0,
                 cls=j.cls, service=float(j.service))
            for j in sorted(jobs, key=lambda item: (item.arrival, item.id))]
    payload = json.dumps(rows, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def timeline(served, policy):
    return [dict(**vars(s.job), policy=policy, start=s.start, finish=s.start+s.job.service,
                 wait=s.wait) for s in served]


def area_error(served):
    # Integrate the number waiting from arrival (+1) and service start (-1) events.
    events = sorted([(s.job.arrival, 1) for s in served] + [(s.start, -1) for s in served])
    last, count, areas = 0.0, 0, []
    for t, delta in events:
        areas.append((t-last)*count)
        count += delta
        last = t
    return abs(math.fsum(areas)-math.fsum(s.wait for s in served))


def study(out, root, reps, age):
    summaries, traces, pairs = [], [], []
    for env in ENVS:
        for rep in range(reps):
            jobs, seeds = draw_trace(root, env, rep)
            trace_id = digest(jobs)
            traces.append(dict(env=env, replicate=rep, seed_H=seeds["H"], seed_L=seeds["L"],
                               arrivals=len(jobs), sha256=trace_id))
            totals, within, errors = [], {}, []
            for policy in POLICIES:
                served = run(jobs, policy, age)
                totals.append(math.fsum(s.wait for s in served))
                errors.append(area_error(served))
                for cls in CLASSES:
                    stats = metrics([s.wait for s in served if s.job.cls == cls])
                    within[policy, cls] = stats["p95"]
                    summaries.append(dict(env=env, replicate=rep, policy=policy, cls=cls, **stats))
            def delta(cls, left, right):
                a, b = within[left, cls], within[right, cls]
                return None if a is None or b is None else a-b
            pairs.append(dict(env=env, replicate=rep,
                              low_gain=delta("L", "strict", "aging"),
                              high_cost=delta("H", "aging", "strict"),
                              total_wait_spread=max(totals)-min(totals),
                              area_check_error=max(errors)))
    for filename, rows in (("metrics.csv", summaries), ("traces.csv", traces),
                           ("paired.csv", pairs)):
        write_csv(out / filename, rows, list(rows[0]))
    differences = {}
    for key in ("low_gain", "high_cost"):
        vals = [p[key] for p in pairs if p["env"] == "burst" and p[key] is not None]
        differences[key] = dict(observed=len(vals), missing=reps-len(vals),
                                positive=sum(x > 0 for x in vals),
                                median=st.median(vals) if vals else None,
                                median_interval95=median_interval(vals))
    spread = max(p["total_wait_spread"] for p in pairs)
    registered = (root, reps, age) == (ROOT, 96, AGE)
    hypotheses = None
    if registered:
        def decision(key, threshold):
            d = differences[key]
            if d["missing"]:
                return "insufficient"
            return "supported" if d["positive"] >= 77 and d["median"] >= threshold else "refuted"
        hypotheses = dict(H1=decision("low_gain", 15), H2=decision("high_cost", 3),
                          H3="supported" if spread <= 1e-7 else "refuted")
    report = dict(schema=1, seed=root, replicates_per_profile=reps, age=age,
                  registered_run=registered, hypotheses=hypotheses, burst_differences=differences,
                  max_total_wait_spread=spread, max_area_error=max(p["area_check_error"] for p in pairs),
                  trace_count=len(traces), simulated_dispatches=sum(r["count"] for r in summaries))
    (out/"report.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    return report


def nonnegative_int(s):
    n = int(s)
    if n < 0:
        raise argparse.ArgumentTypeError("requires a nonnegative integer")
    return n


def age_value(s):
    x = float(s)
    if not math.isfinite(x) or x < 0:
        raise argparse.ArgumentTypeError("requires a finite nonnegative age")
    return x


def read_jobs(path):
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["id", "arrival", "cls", "service"]:
            raise ValueError("CSV header must be id,arrival,cls,service")
        jobs = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"CSV field count mismatch at line {reader.line_num}")
            jobs.append(Job(int(row["id"]), float(row["arrival"]), row["cls"], float(row["service"])))
        return jobs


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    trial = commands.add_parser("study", help="run paired policy comparison")
    trial.add_argument("--reps", type=nonnegative_int, default=96)
    replay = commands.add_parser("replay", help="export exact arrivals and job-level dispatches")
    source = replay.add_mutually_exclusive_group()
    source.add_argument("--input", type=Path, help="custom CSV with id,arrival,cls,service")
    source.add_argument("--witness", action="store_true", help="hand-computable starvation witness")
    replay.add_argument("--profile", choices=ENVS, default="burst")
    replay.add_argument("--rep", type=nonnegative_int, default=0)
    for p in (trial, replay):
        p.add_argument("--seed", type=int, default=ROOT)
        p.add_argument("--age", type=age_value, default=AGE)
        p.add_argument("--out", required=True, type=Path, help="new output directory")
    args = cli.parse_args()
    if args.command == "study" and args.reps < 1:
        cli.error("study requires at least one replicate")
    try:
        if args.out.exists():
            raise ValueError("output directory already exists; choose a new path")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
            out = Path(tmp) / "result"
            out.mkdir()
            if args.command == "study":
                info = study(out, args.seed, args.reps, args.age)
            else:
                if args.input:
                    jobs = read_jobs(args.input)
                elif args.witness:
                    jobs = starvation_trace()
                else:
                    jobs, _ = draw_trace(args.seed, args.profile, args.rep)
                rows = []
                for policy in POLICIES:
                    rows.extend(timeline(run(jobs, policy, args.age), policy))
                write_csv(out/"arrivals.csv", job_rows(jobs), ["id","arrival","cls","service"])
                write_csv(out/"dispatch.csv", rows, ["id","arrival","cls","service","policy",
                                                      "start","finish","wait"])
                info = dict(jobs=len(jobs), trace_sha256=digest(jobs), dispatches=len(rows))
            out.rename(args.out)
        print(json.dumps(info, indent=2))
    except (ValueError, OSError, csv.Error) as e:
        cli.exit(2, f"orbit: {e}\n")


if __name__ == "__main__":
    main()
