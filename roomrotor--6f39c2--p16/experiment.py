"""Compare the solver to every perfect matching for each selected profile."""
from collections import Counter
import json

from oracle import all_four, random_profile, stable_matchings
from solver import solve


def compare(profiles):
    counts = Counter()
    for prefs in profiles:
        cert = solve(prefs)
        solutions = list(stable_matchings(prefs))
        counts["profiles"] += 1
        counts[cert["status"]] += 1
        counts["with_rotation"] += any(e["kind"] == "rotation" for e in cert["steps"])
        counts["multiple_solutions"] += len(solutions) > 1
        found = tuple(tuple(pair) for pair in cert.get("pairs", []))
        if (bool(solutions) != (cert["status"] == "stable")) or (solutions and found not in solutions):
            raise AssertionError((prefs, cert, solutions))
    return dict(counts, mismatches=0)


if __name__ == "__main__":
    print(json.dumps({
        "all_four": compare(all_four()),
        "six_seeds_0_to_199": compare(random_profile(6, seed) for seed in range(200)),
        "eight_seeds_0_to_79": compare(random_profile(8, seed) for seed in range(80))
    }, indent=2))
