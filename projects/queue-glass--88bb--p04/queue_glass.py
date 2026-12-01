"""Single-server, nonpreemptive scheduling with reproducible finite traces."""
import argparse
import csv
import heapq
import json
import math
import statistics
import tempfile
from pathlib import Path
from random import Random
from typing import NamedTuple


class Job(NamedTuple):
    id: str
    arrival: float
    size: float
    estimate: float


class Event(NamedTuple):
    job: Job
    start: float
    finish: float


POLICIES = ("fcfs", "oracle", "predicted")
CONDITIONS = {"single_60": (0.6, 1), "single_90": (0.9, 1), "batch5_90": (0.9, 5)}
SIGNALS = (-1, -0.5, -0.25, 0, 0.25, 0.5, 1)
LONG_SIZE = math.exp(statistics.NormalDist().inv_cdf(0.9) - 0.5)
WAIT_LIMIT = 10
MEASURES = ("mean_flow", "p95_flow", "max_slowdown", "long_wait_share")


def schedule(jobs, policy):
    """Drain all jobs. At each completion admit all simultaneous arrivals."""
    if policy not in POLICIES:
        raise ValueError(f"unknown policy: {policy}")
    ordered = sorted(jobs, key=lambda j: (j.arrival, j.id))
    if not ordered or len({j.id for j in ordered}) != len(ordered):
        raise ValueError("a trace needs at least one job and unique IDs")
    for job in ordered:
        if (not job.id.strip() or not all(math.isfinite(x) for x in job[1:])
                or job.arrival < 0 or job.size <= 0 or job.estimate <= 0):
            raise ValueError(f"invalid job: {job!r}")
    clock, cursor, ready, events = 0.0, 0, [], []
    while ready or cursor < len(ordered):
        if not ready:
            clock = max(clock, ordered[cursor].arrival)
        while cursor < len(ordered) and ordered[cursor].arrival <= clock:
            job = ordered[cursor]
            priority = (job.arrival if policy == "fcfs" else
                        job.size if policy == "oracle" else job.estimate)
            heapq.heappush(ready, (priority, job.arrival, job.id, job))
            cursor += 1
        job = heapq.heappop(ready)[-1]
        finish = clock + job.size
        if not math.isfinite(finish) or finish <= clock:
            raise ValueError("trace exceeds finite time precision; rescale the time unit")
        events.append(Event(job, clock, finish))
        clock = finish
    return events


def metrics(events):
    flows = sorted(e.finish - e.job.arrival for e in events)
    long_jobs = [e for e in events if e.job.size >= LONG_SIZE]
    delayed = sum(e.start - e.job.arrival >= WAIT_LIMIT for e in long_jobs)
    return {
        "mean_flow": statistics.mean(flows),
        "p95_flow": flows[math.ceil(0.95 * len(events)) - 1],
        "max_slowdown": max((e.finish - e.job.arrival) / e.job.size for e in events),
        "long_wait_share": delayed / len(long_jobs) if long_jobs else None,
        "long_delayed": delayed,
        "long_count": len(long_jobs),
    }


def workload(seed, condition, signal, n=400):
    if condition not in CONDITIONS or n < 1 or abs(signal) > 1 or not math.isfinite(signal):
        raise ValueError("invalid condition, signal, or job count")
    rho, batch_size = CONDITIONS[condition]
    sizes, noise, arrivals = (Random(3 * seed + k) for k in range(3))
    t = 0.0
    jobs = []
    for i in range(n):
        if i and i % batch_size == 0:
            t += arrivals.expovariate(rho / batch_size)
        x, e = sizes.gauss(0, 1), noise.gauss(0, 1)
        log_est = signal * x + math.sqrt(1 - signal**2) * e
        jobs.append(Job(f"j{i:06d}", t, math.exp(x - 0.5), math.exp(log_est - 0.5)))
    return jobs


def read_trace(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(Job._fields):
            raise ValueError("expected CSV header id,arrival,size,estimate")
        jobs = []
        for row in reader:
            try:
                if None in row or any(v is None for v in row.values()):
                    raise ValueError("wrong number of fields")
                jobs.append(Job(row["id"], *(float(row[field]) for field in Job._fields[1:])))
            except (TypeError, ValueError) as exc:
                raise ValueError(f"invalid job on CSV line {reader.line_num}: {exc}") from exc
    return jobs


def write_rows(path, rows):
    # Writing to a separate inode also keeps the previous output intact on failure.
    stream = tempfile.NamedTemporaryFile(mode="w", dir=path.parent, prefix=".queue-glass-",
                                         encoding="utf-8", newline="", delete=False)
    staged = Path(stream.name)
    try:
        with stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


def trace_entries(events, policy):
    for order, event in enumerate(events, 1):
        yield {"policy": policy, "dispatch": order, **event.job._asdict(),
               "start": event.start, "finish": event.finish,
               "flow": event.finish - event.job.arrival,
               "slowdown": (event.finish - event.job.arrival) / event.job.size}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="command")
    replay = sub.add_parser("replay", help="compare policies on a CSV of jobs")
    replay.add_argument("trace", type=Path)
    replay.add_argument("--events", type=Path, help="write every dispatch as CSV")
    sample = sub.add_parser("sample", help="export a simulation input as CSV")
    sample.add_argument("output", type=Path)
    sample.add_argument("--seed", type=int, default=0)
    sample.add_argument("--condition", choices=CONDITIONS, default="single_90")
    sample.add_argument("--signal", type=float, default=0.5)
    sample.add_argument("--jobs", type=int, default=400)
    args = parser.parse_args()
    try:
        if args.command == "sample":
            jobs = workload(args.seed, args.condition, args.signal, args.jobs)
            write_rows(args.output, [job._asdict() for job in jobs])
        else:
            jobs = read_trace(args.trace)
            runs = {p: schedule(jobs, p) for p in POLICIES}
            if args.events:
                if args.events.exists() and args.events.samefile(args.trace):
                    raise ValueError("input and event output must use distinct paths")
                write_rows(args.events, [r for p, es in runs.items() for r in trace_entries(es, p)])
            print(json.dumps({p: metrics(es) for p, es in runs.items()}, indent=2, allow_nan=False))
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"queue-glass: {exc}\n")


if __name__ == "__main__":
    main()
