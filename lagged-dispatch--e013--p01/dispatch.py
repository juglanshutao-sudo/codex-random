"""Paired finite-horizon FIFO dispatch simulator. Times are mean service times."""
from collections import deque
from dataclasses import dataclass
from math import ceil, floor, fsum, isfinite
from random import Random

POLICIES = ("global", "two", "random")


@dataclass(frozen=True)
class Job:
    at: float
    service: float
    order: tuple


def workload(seed, servers, load, count):
    """Independent deterministic streams for arrivals, services and preferences."""
    arrivals = Random(f"{seed}/arrivals")
    services = Random(f"{seed}/service")
    ties = Random(f"{seed}/order")
    clock = 0.0
    jobs = []
    for _ in range(count):
        clock += arrivals.expovariate(servers * load)
        jobs.append(Job(clock, services.expovariate(1.0),
                        tuple(ties.sample(range(servers), servers))))
    return jobs


def last_tick(now, period):
    tick = floor(now / period)
    if tick * period > now:
        tick -= 1
    elif (tick + 1) * period <= now:
        tick += 1
    return tick


def simulate(jobs, servers, period, policy, warmup=0, trace=None):
    if policy not in POLICIES or servers < 1 or period < 0 or not isfinite(period):
        raise ValueError("invalid strategy, server count or period")
    if not 0 <= warmup < len(jobs):
        raise ValueError("the measured window must contain jobs")

    # Departures remain in chronological order on each FIFO server. Keeping ends
    # until the next broadcast preserves completions between broadcast and arrival.
    ends = [deque() for _ in range(servers)]
    waits = []
    previous_tick = None
    previous_time = 0.0
    for i, job in enumerate(jobs):
        if job.at < previous_time or not isfinite(job.at) or not (0 < job.service < float("inf")):
            raise ValueError("arrival times must be finite and ordered; service must be positive")
        previous_time = job.at
        tick = last_tick(job.at, period) if period else None
        if period == 0 or tick != previous_tick:
            observed_at = tick * period if period else job.at
            for queue in ends:
                while queue and queue[0] <= observed_at:
                    queue.popleft()
            visible = tuple(map(len, ends))
            previous_tick = tick

        if policy == "random":
            server = job.order[0]
        else:
            candidates = job.order if policy == "global" else job.order[:2]
            server = min(candidates, key=visible.__getitem__)
        queue = ends[server]
        start = max(job.at, queue[-1]) if queue else job.at
        finish = start + job.service
        wait = start - job.at
        if trace is not None:
            live = [sum(end > job.at for end in line) for line in ends]
            trace.writerow((i, policy, job.at, job.service, " ".join(map(str, job.order)),
                            observed_at, " ".join(map(str, visible)), " ".join(map(str, live)),
                            server, start, finish, wait))
        queue.append(finish)
        if i >= warmup:
            waits.append(wait)
    waits.sort()
    return {
        "n": len(waits),
        "mean_wait": fsum(waits) / len(waits),
        "p95_wait": waits[ceil(0.95 * len(waits)) - 1],
    }
