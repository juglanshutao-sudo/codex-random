"""Risk probe: preserving workload identity and matching an exact finite queue."""
import heapq
import json
import math
import statistics
import numpy as np


def schedule(arrivals, work, servers):
    available = [0.0] * servers
    starts = []
    for arrival, demand in zip(arrivals, work, strict=True):
        start = max(arrival, available[0])
        heapq.heapreplace(available, start + demand)
        starts.append(start)
    return starts


def run():
    hand = {str(c): schedule([0, 0, 1, 2], [4, 2, 2, 1], c) for c in (1, 2)}
    assert hand == {"1": [0, 4, 6, 8], "2": [0, 0, 2, 4]}
    runs = 32_768
    seed = 170
    rate = 1.7
    random = np.random.Generator(np.random.PCG64(seed))
    gaps = random.exponential(1 / rate, runs)
    services = random.exponential(1, (runs, 2))
    savings = []
    for gap, work in zip(gaps, services, strict=True):
        arrivals = [0.0, gap]
        one = schedule(arrivals, work, 1)
        two = schedule(arrivals, work, 2)
        savings.append((one[1] - two[1]) / 2)
    mean = statistics.mean(savings)
    se = statistics.stdev(savings) / math.sqrt(runs)
    truth = rate / (2 * (rate + 1))
    return {"jobs": 2, "replications": runs, "rate": rate, "seed": seed,
            "trace_starts": hand, "exact_mean": truth, "observed_mean": mean,
            "monte_carlo_se": se, "error_in_se": (mean - truth) / se}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
