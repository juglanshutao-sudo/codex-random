"""Run from a fresh copy of the project. Uses the recorded census and the public CLI."""
import csv
import gzip
import json
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from itertools import permutations
from math import factorial
from pathlib import Path


def counts_for_order(n):
    cells = n * n
    counts = [0] * (1 << cells)
    for perm in permutations(range(n)):
        counts[sum(1 << (r * n + c) for r, c in enumerate(perm))] = 1
    # Subset zeta transform over allowed masks. Each mask accumulates
    # every full permutation whose occupied squares lie inside it.
    for i in range(cells):
        bit = 1 << i
        for offset in range(0, len(counts), bit * 2):
            for lower in range(offset, offset + bit):
                counts[lower + bit] += counts[lower]
    return counts


counts = {n: counts_for_order(n) for n in range(1, 5)}
hist = Counter()
seen = set()
group_results = defaultdict(set)
with gzip.open("evidence/boards.csv.gz", "rt") as f:
    for row in csv.DictReader(f):
        n, m, holes, stored = map(int, row.values())
        assert (n, m) not in seen
        seen.add((n, m))
        expected = counts[n][((1 << (n * n)) - 1) ^ m]
        assert expected == stored and holes == m.bit_count()
        hist[n, holes, expected] += 1
        rd = tuple(sum((m >> (r*n+c)) & 1 for c in range(n)) for r in range(n))
        cd = tuple(sum((m >> (r*n+c)) & 1 for r in range(n)) for c in range(n))
        group_results[n, holes, rd, cd].add(expected)
assert len(seen) == sum(map(len, counts.values()))
first = min((key[:2] for key, values in group_results.items() if len(values) > 1))
assert first == (3, 4)
h = [hist[4, 8, i] for i in range(5)]
assert h == [4860, 4464, 3240, 288, 18]
print("independent subset zeta transform matches all", len(seen), "boards")
print("first labelled margin difference:", first, "n=4, 8 forbidden histogram:", h)

# No completely blocked row or column, but three employees share only two jobs.
hall = ["..###"] * 3 + ["##..."] * 2
# Two forbidden positions on a board at the published upper size bound.
large = ["#" + "." * 17, ".#" + "." * 16] + ["." * 18] * 16
with tempfile.TemporaryDirectory() as td:
    for rows, expected in [(hall, 0), (large, factorial(18)-2*factorial(17)+factorial(16))]:
        path = Path(td, "edge.board")
        path.write_text("\n".join(rows) + "\n")
        out = subprocess.check_output([sys.executable, "rook.py", str(path), "--json"])
        value, = json.loads(out)
        assert value["legal"] == value["allowed_dp"] == expected
        print("CLI edge", len(rows), "rows, legal:", expected)
