"""Bounded falsification experiment for finite strong-until verdicts and locations."""
import itertools
import json


from logic import until_columns


def main():
    results = {"traces": 0, "positions": 0, "mismatches": 0, "mutant_mismatches": 0}
    for size in range(1, 5):
        for trace in itertools.product(range(4), repeat=size):
            results["traces"] += 1
            guard = [bool(event & 1) for event in trace]
            goal = [bool(event & 2) for event in trace]
            truth, focus = until_columns(guard, goal)
            mutant, _ = until_columns(guard, [*goal[:-1], False])
            for start in range(size):
                candidates = [j for j in range(start, size)
                              if goal[j] and all(guard[start:j])]
                target = candidates[0] if candidates else next(
                    (j for j in range(start, size) if not guard[j]), size - 1)
                results["positions"] += 1
                results["mismatches"] += (bool(truth[start]), focus[start]) != (bool(candidates), target)
                results["mutant_mismatches"] += mutant[start] != bool(candidates)
    print(json.dumps(results, indent=2))
    return int(results["mismatches"] != 0 or results["mutant_mismatches"] == 0)


if __name__ == "__main__":
    raise SystemExit(main())
