"""Feasibility probe, independent of the experiment counting implementation."""
import json
import math
import random


def adjacent_gap_counts(rate, duration, seed):
    # The most recent point before time zero has backward age Exp(rate).
    rng = random.Random(seed)
    previous = -rng.expovariate(rate)
    now = rng.expovariate(rate)
    hits = arrivals = 0
    while now < duration:
        arrivals += 1
        hits += now - previous >= 1
        previous = now
        now += rng.expovariate(rate)
    return {"arrivals": arrivals, "hits": hits, "rate": hits / duration}


def probe():
    target = .5 * math.exp(-.5)
    lo, hi = 1, 5
    for _ in range(60):
        mid = (lo + hi) / 2
        if mid * math.exp(-mid) > target:
            lo = mid
        else:
            hi = mid
    rows = []
    for index, rate in enumerate((.5, hi)):
        open_run = adjacent_gap_counts(rate, 50000, 710 + index)
        filter_run = adjacent_gap_counts(.35 * rate, 50000, 730 + index)
        estimate = math.log(filter_run["rate"] / (.35 * open_run["rate"])) / .65
        rows.append(dict(rate=rate, open=open_run, filtered=filter_run, estimate=estimate))
    return dict(duration_per_arm=50000, tau=1, rows=rows)


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
