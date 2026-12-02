"""Finite-budget hard-core point processes on a unit, periodic square."""
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from math import cos, floor, sin, sqrt, tau
from random import Random


def accepts(a, b, radius):
    dx = abs(a[0] - b[0])
    dy = abs(a[1] - b[1])
    return min(dx, 1 - dx)**2 + min(dy, 1 - dy)**2 >= radius**2


@dataclass
class Trace:
    points: list
    accepted_at: list
    attempts: int = 1

    def at(self, cost):
        if not 1 <= cost <= self.attempts:
            raise ValueError("cost must lie inside the recorded trace")
        return self.points[:bisect_right(self.accepted_at, cost)]


def sample(method, seed, radius, budget, k):
    """Return point coordinates and their cumulative proposal costs."""
    if not 0 < radius <= 0.25 or budget < 1 or k < 1:
        raise ValueError("require 0 < radius <= 0.25, budget >= 1 and k >= 1")
    if method not in ("global", "bridson"):
        raise ValueError("method must be global or bridson")
    rng = Random(seed)
    side = floor(1 / radius)  # Each cell is at least one spacing wide.
    buckets = defaultdict(list)

    def cell(p):
        return floor(p[0] * side), floor(p[1] * side)

    first = (rng.random(), rng.random())
    trace = Trace([first], [1])
    buckets[cell(first)].append(first)

    def propose(p):
        trace.attempts += 1
        i, j = cell(p)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                near = buckets.get(((i + di) % side, (j + dj) % side), ())
                if any(not accepts(p, q, radius) for q in near):
                    return False
        buckets[i, j].append(p)
        trace.points.append(p)
        trace.accepted_at.append(trace.attempts)
        return True

    if method == "global":
        while trace.attempts < budget:
            propose((rng.random(), rng.random()))
        return trace

    active = [first]
    while active and trace.attempts < budget:
        index = rng.randrange(len(active))
        x, y = active[index]
        for _ in range(min(k, budget - trace.attempts)):
            angle = tau * rng.random()
            length = radius * sqrt(1 + 3 * rng.random())
            p = ((x + length * cos(angle)) % 1, (y + length * sin(angle)) % 1)
            if propose(p):
                active.append(p)
                break
        else:
            active[index] = active[-1]
            active.pop()
    return trace


if __name__ == "__main__":
    print("method,seed,attempted,count")
    for method in ("bridson", "global"):
        run = sample(method, 4100, 0.075, 128, 16)
        print(f"{method},4100,{run.attempts},{len(run.points)}")
