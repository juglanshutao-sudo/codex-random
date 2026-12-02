"""A finite FCFS queue and the input streams of one experiment."""
from dataclasses import dataclass
import heapq
import math
import numpy as np


def natural(value, name, minimum=1):
    if type(value) is not int or not minimum <= value < 2**32:
        raise ValueError(f"{name} must be an integer in [{minimum}, 2^32)")
    return value


@dataclass(frozen=True)
class Condition:
    name: str
    id: int
    customers: int
    servers_a: int
    servers_b: int
    rate: float
    service: str

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.isascii() or not self.name.replace("-", "").isalnum():
            raise ValueError("condition names require ASCII letters/digits and optional hyphens")
        natural(self.id, "condition id", 0)
        for key in ("customers", "servers_a", "servers_b"):
            natural(getattr(self, key), key)
        if type(self.rate) not in (int, float) or not math.isfinite(self.rate) or self.rate <= 0:
            raise ValueError("rate must be a finite positive number")
        if self.service not in ("exponential", "lognormal"):
            raise ValueError("service must be exponential or lognormal")


def generator(seed, *key):
    sequence = np.random.SeedSequence(seed, spawn_key=key)
    return np.random.Generator(np.random.PCG64(sequence))


def workload(case, seed, replication, arm):
    key = (1, case.id, replication, arm)
    gap_rng = generator(seed, *key, 0)
    work_rng = generator(seed, *key, 1)
    arrivals = np.zeros(case.customers)
    arrivals[1:] = np.cumsum(gap_rng.exponential(1 / case.rate, case.customers - 1))
    if not np.isfinite(arrivals).all():
        raise ValueError("arrival times exceed the numeric range")
    if case.service == "exponential":
        service = work_rng.exponential(1, case.customers)
    else:
        service = work_rng.lognormal(-0.5, 1, case.customers)
    return arrivals, service


def waits(arrivals, work, servers):
    """Ordered customers, earliest free identical server, instantaneous handoff."""
    available = [0.0] * min(servers, len(arrivals))
    delays = []
    for arrival, demand in zip(arrivals, work, strict=True):
        start = max(arrival, available[0])
        heapq.heapreplace(available, start + demand)
        delays.append(start - arrival)
    return delays


def mean_wait(inputs, servers):
    return math.fsum(waits(*inputs, servers)) / len(inputs[0])


def replicate(case, seed, index):
    common = workload(case, seed, index, 0)
    independent_a = workload(case, seed, index, 1)
    independent_b = workload(case, seed, index, 2)
    return (mean_wait(common, case.servers_a), mean_wait(common, case.servers_b),
            mean_wait(independent_a, case.servers_a), mean_wait(independent_b, case.servers_b))
