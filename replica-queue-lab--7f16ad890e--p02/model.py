"""Two-server FCFS experiment. All times use mean single-copy service units."""

from bisect import bisect_right
from dataclasses import dataclass
from math import ceil, isfinite
from random import Random
from statistics import fmean


@dataclass(frozen=True)
class Job:
    arrival: float
    primary: float
    secondary: float


def jobs(rho, corr, count, seed):
    if not (isfinite(rho) and rho > 0 and 0 <= corr <= 1 and count > 0):
        raise ValueError("rho must be positive and finite, corr in [0,1], count positive")
    rng = Random(seed)
    arrival = 0.0
    for _ in range(count):
        arrival += rng.expovariate(2 * rho)
        primary = rng.expovariate(1)
        other = rng.expovariate(1)
        yield Job(arrival, primary, primary if rng.random() < corr else other)


def replay(stream):
    """Each job carries its primary demand regardless of the idle server chosen."""
    free = [0.0, 0.0]
    pair_free = 0.0
    for job in stream:
        server = 0 if free[0] <= free[1] else 1
        base_start = max(job.arrival, free[server])
        free[server] = base_start + job.primary
        race_start = max(job.arrival, pair_free)
        duration = min(job.primary, job.secondary)
        pair_free = race_start + duration
        yield dict(arrival=job.arrival, primary=job.primary, secondary=job.secondary,
                   base_start=base_start, base_end=free[server], race_start=race_start,
                   race_end=pair_free, base_work=job.primary, race_work=2 * duration,
                   unused_replica_work=duration)


def theory(rho, corr):
    offered = rho * (1 + corr)
    service = (1 + corr) / 2
    second_moment = (1 + 3 * corr) / 2
    return dict(
        base_load=rho, race_load=offered,
        base_mean_theory=1 / (1 - rho ** 2) if rho < 1 else None,
        race_mean_theory=service + rho * second_moment / (1 - offered)
        if offered < 1 else None,
        race_work_theory=1 + corr,
    )


def percentile95(values):
    return sorted(values)[ceil(0.95 * len(values)) - 1]


def estimate(trace, warmup, rho, corr):
    cohort = trace[warmup:]
    if warmup < 0 or not cohort:
        raise ValueError("at least one measured job is required")
    result = theory(rho, corr)
    count = len(cohort)
    for policy in ("base", "race"):
        response = [row[policy + "_end"] - row["arrival"] for row in cohort]
        stable = result[policy + "_load"] < 1
        result[policy + "_mean"] = fmean(response) if stable else None
        result[policy + "_p95"] = percentile95(response) if stable else None
        result[policy + "_work"] = fmean(row[policy + "_work"] for row in cohort)
        # Departures in the two-server baseline can occur out of arrival order.
        departures = sorted(row[policy + "_end"] for row in trace)
        for label, seen in (("mid", warmup + (count + 1) // 2), ("end", len(trace))):
            time = trace[seen - 1]["arrival"]
            result[f"{policy}_outstanding_{label}"] = seen - bisect_right(departures, time)
    result["unused_replica_work"] = fmean(row["unused_replica_work"] for row in cohort)
    for metric in ("mean", "p95", "work"):
        base, race = result["base_" + metric], result["race_" + metric]
        result["delta_" + metric] = race - base if None not in (base, race) else None
    return result
