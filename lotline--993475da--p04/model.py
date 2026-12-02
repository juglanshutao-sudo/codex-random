"""Arrival-ordered simulation for identical unit-speed checkouts. Time in minutes."""
import csv
import math
import random
from collections import deque
from typing import NamedTuple

LAWS = ("constant", "exponential", "mixed")
POLICIES = ("pool", "shortest")


class Basket(NamedTuple):
    arrival: float
    work: float
    tie: float


class Visit(NamedTuple):
    server: int
    start: float
    finish: float


def workload(seed, replication, servers, load, law, count):
    """Three independent variate streams, indexed by replication and shared by policy."""
    if servers < 1 or not (0 < load < 1) or law not in LAWS or count < 1:
        raise ValueError("expected positive server/count, supported law and load between 0 and 1")
    rg = [random.Random(f"lotline/{seed}/{replication}/{key}") for key in ("arrival", "work", "tie")]
    arrivals, work, ties = rg
    clock = 0.
    result = []
    for _ in range(count):
        clock += -math.log1p(-arrivals.random()) / (servers * load)
        u = work.random()
        if law == "mixed":
            duration = 0.5 if u < 0.9 else 5.5
        elif law == "exponential":
            duration = -math.log1p(-u)
            # random() can return exactly zero. Resample that boundary atom.
            while duration == 0:
                duration = -math.log1p(-work.random())
        else:
            duration = 1.
        result.append(Basket(clock, duration, ties.random()))
    return result


def read_baskets(path):
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != ["arrival", "work", "tie"]:
            raise ValueError("expected CSV header arrival,work,tie")
        for n, row in enumerate(reader, 2):
            try:
                if None in row:
                    raise ValueError
                basket = Basket(*(float(row[key]) for key in reader.fieldnames))
                if not all(map(math.isfinite, basket)) or basket.work <= 0 or not 0 <= basket.tie < 1:
                    raise ValueError
                if basket.arrival < (rows[-1].arrival if rows else 0):
                    raise ValueError
            except (TypeError, ValueError) as error:
                raise ValueError(f"row {n}: require ordered nonnegative arrival, positive work and 0 <= tie < 1") from error
            rows.append(basket)
    if not rows:
        raise ValueError("input has no customers")
    return rows


def choose(scores, tie):
    best = min(scores)
    aligned = [i for i, score in enumerate(scores) if score == best]
    return aligned[int(tie * len(aligned))]


def simulate(baskets, servers, policy):
    if servers < 1 or policy not in POLICIES:
        raise ValueError("invalid server count or routing policy")
    last_finish = [0.] * servers
    queues = [deque() for _ in last_finish]
    result = []
    for arrival, work, tie in baskets:
        if policy == "pool":
            # Assign the next FCFS arrival its earliest possible start. Several
            # already-idle servers are interchangeable and share the same score.
            scores = [max(arrival, end) for end in last_finish]
        else:
            for line in queues:
                while line and line[0] <= arrival:
                    line.popleft()
            scores = [len(line) for line in queues]
        k = choose(scores, tie)
        start = max(arrival, last_finish[k])
        finish = start + work
        if not math.isfinite(finish) or finish <= start:
            raise ValueError("time range exceeds usable floating-point resolution")
        last_finish[k] = finish
        if policy == "shortest":
            queues[k].append(finish)
        result.append(Visit(k, start, finish))
    return result


def waits(baskets, visits):
    return [v.start - b.arrival for b, v in zip(baskets, visits, strict=True)]


def quantile(values, p=0.95):
    return sorted(values)[math.ceil(p * len(values)) - 1]


def erlang_wait(servers, load):
    """Stationary mean waiting time, exponential work of mean 1."""
    offered = servers * load
    term = 1.
    prefix = 1.
    for n in range(1, servers):
        term *= offered / n
        prefix += term
    tail = term * offered / servers / (1 - load)
    return (tail / (prefix + tail)) / (servers * (1 - load))
