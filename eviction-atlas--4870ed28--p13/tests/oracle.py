"""Exhaustive assignment oracle for ordered, unit-capacity two-choice inputs."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check import verify
from place import place


def compare(slots, pairs, counts):
    rows = [{"id": str(i), "at": list(pair)} for i, pair in enumerate(pairs)]
    obj = {"slots": slots, "keys": rows}
    report = place(obj)
    verify(obj, report)
    before = []
    for i in range(len(pairs)):
        # Minimum Hamming distance over all injective endpoint assignments.
        candidates = [p for p in product(*[set(pair) for pair in pairs[:i+1]])
                      if len(set(p)) == i+1]
        if not candidates:
            assert len(report["steps"]) == i and report["failure"]["key"] == str(i)
            counts["blocked cases"] += 1
            break
        best = min(sum(s != t for s, t in zip(before, p)) for p in candidates)
        step = report["steps"][i]
        assert len(step["moves"]) == best
        for move in step["moves"]:
            before[int(move["key"])] = move["to"]
        before.append(step["to"])
        assert tuple(before) in candidates
        counts["feasible prefixes"] += 1
    else:
        assert report["failure"] is None
        counts["fully placed cases"] += 1
    counts["cases"] += 1


def main():
    counts = Counter()
    for slots in range(4):
        choices = list(product(range(slots), repeat=2))
        for size in range(slots + 2):
            for pairs in product(choices, repeat=size):
                compare(slots, pairs, counts)
    compare(8, [(0, 1), (1, 2), (2, 3), (0, 0), (5, 5), (0, 1), (6, 7)], counts)
    print("All comparisons passed.")
    for label, count in sorted(counts.items()):
        print(f"{label}: {count}")


if __name__ == "__main__":
    main()
