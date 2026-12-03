"""Time the entire solver, including trace records and final stability check."""
import json
from statistics import median
from time import perf_counter
import random
import sys

from irving import solve


def profile_at(n):
    rng = random.Random(713)
    names = [f"人{i:04d}" for i in range(n)]
    return {p: rng.sample([q for q in names if q != p], n-1) for p in names}


if __name__ == "__main__":
    print("Python", sys.version.split()[0], "seed 713, three runs per profile, seconds")
    for n in (64, 128, 256, 512):
        profile = profile_at(n)
        times = []
        for _ in range(3):
            start = perf_counter()
            report = solve(profile)
            times.append(round(perf_counter() - start, 6))
        print(json.dumps({"n": n, "result": report["result"]["status"],
                          "rotations": sum(e["kind"] == "rotation" for e in report["events"]),
                          "deleted_edges": sum(len(e.get("deleted", [])) for e in report["events"]),
                          "seconds": times, "median": median(times)}))
