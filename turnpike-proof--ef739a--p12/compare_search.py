"""Count DFS states with and without merging mirrored partial rulers. Write JSONL."""
from itertools import combinations
import json
from pathlib import Path
from random import Random
from statistics import median

from turnpike import SearchWork, independent_solutions, reconstruct


def bag(points):
    return sorted(b-a for a,b in combinations(sorted(points), 2))


def cases():
    yield "bloom", 0, [*range(1,14),16,17]
    for size in range(3, 19):
        yield "consecutive", size, bag(range(size))
    for seed in range(40):
        rng = Random(seed)
        n = 7 + seed % 4
        sparse = sorted(rng.sample(range(401), n))
        yield "dispersed", seed, bag(sparse)
        clustered = sorted(rng.sample(range(2*n+1), n))
        yield "clustered", seed, bag(clustered)
        altered = bag(sparse)
        altered[0] += 1
        yield "altered", seed, sorted(altered)


def run():
    for family, seed, values in cases():
        measurements, result = {}, None
        for label, mirror in (("separate", False), ("merged", True)):
            work = SearchWork()
            result = reconstruct(values, work=work, merge_reflections=mirror)
            if label == "separate":
                reference = result
            elif result != reference:
                raise ValueError("reflection merging changed the solution set")
            measurements[label] = work.details()
        work = SearchWork()
        if set(result) != independent_solutions(values, work=work):
            raise ValueError("independent certificate search disagreed")
        yield {"family": family, "case": seed, "distances": values, "solutions": result,
               **measurements, "independent": work.details()}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    rows = list(run())
    args.out.write_text("".join(json.dumps(r, separators=(",",":"))+"\n" for r in rows))
    print("family       cases  feasible  original  merged  independent  median-merged")
    for family in sorted({r["family"] for r in rows}):
        group = [r for r in rows if r["family"] == family]
        counts = [sum(r[k]["states"] for r in group) for k in ("separate","merged","independent")]
        print(f"{family:12} {len(group):5} {sum(bool(r['solutions']) for r in group):9}",
              *[f"{c:8}" for c in counts], f"{median(r['merged']['states'] for r in group):9g}")
