"""Independent Catalan enumeration and geometric chord-label oracle. No random trials."""
import argparse
import csv
import math
import sys
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from frieze import Invalid, solve, verify


@cache
def triangulations(a, b):
    if b-a <= 1:
        return ((),)
    return tuple(((a, s, b),) + left + right
                 for s in range(a+1, b)
                 for left in triangulations(a, s) for right in triangulations(s, b))


def geometric_rows(n, faces):
    """From a root, mark it 0, its neighbours 1; cross each triangle by addition."""
    rows = [[None]*n for _ in range(n+1)]
    for root in range(n):
        values = {root: 0}
        for face in faces:
            if root in face:
                values.update({v: 1 for v in face if v != root})
        while len(values) < n:
            before = len(values)
            for face in faces:
                unknown = set(face)-values.keys()
                if len(unknown) == 1:
                    tip, = unknown
                    values[tip] = sum(values[v] for v in face if v != tip)
            assert len(values) > before
        for d in range(n+1):
            rows[d][(root+1) % n] = values[(root+d) % n]
    return rows


def compositions(total, n):
    if n == 1:
        yield (total,)
        return
    for first in range(1, total-n+2):
        for rest in compositions(total-first, n-1):
            yield (first,) + rest


def census(maximum, trial_path):
    with trial_path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["vertices","within_n","quiddity","largest_entry","diamonds","outcome"])
        for n in range(3, maximum+1):
            labels = [f"v{i}" for i in range(n)]
            seen = set()
            for number, faces in enumerate(triangulations(0, n-1), 1):
                pairs = {tuple(sorted((a,b))) for face in faces
                         for a,b in zip(face, face[1:]+face[:1]) if abs(a-b) not in (1,n-1)}
                diags = [[labels[a],labels[b]] for a,b in sorted(pairs)]
                doc = solve(dict(vertices=labels, diagonals=diags))
                oracle = geometric_rows(n, faces)
                q = tuple(doc["quiddity"])
                assert q not in seen
                seen.add(q)
                expected = [sum(i in face for face in faces) for i in range(n)]
                assert expected == list(q)
                assert doc["rows"] == oracle and doc["diagonals"] == diags
                assert solve(dict(vertices=labels, rows=oracle)) == doc
                assert solve(dict(vertices=labels, quiddity=list(q))) == doc
                verify(doc)
                writer.writerow([n,number," ".join(map(str,q)),max(map(max,oracle)),n*(n-1),"pass"])
            catalan = math.comb(2*(n-2), n-2)//(n-1)
            assert len(seen) == catalan
            print(f"n={n}  triangulations={catalan}  distinct_quiddities={len(seen)}", end="")
            if n <= 8:
                total = 0
                for seq in compositions(3*(n-2), n):
                    total += 1
                    try:
                        solve(dict(vertices=labels, quiddity=list(seq)))
                    except Invalid:
                        assert seq not in seen
                    else:
                        assert seq in seen
                print(f"  incidence_sum_candidates={total}  rejected={total-catalan}", end="")
            print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-n", type=int, choices=range(3,12), default=10)
    parser.add_argument("--trials", type=Path, required=True)
    args = parser.parse_args()
    census(args.max_n, args.trials)
