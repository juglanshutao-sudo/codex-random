"""Benchmark in-memory solving and checking separately. Each run imports a single frozen tree."""
import argparse
import contextlib
import hashlib
import io
import json
from itertools import combinations
from pathlib import Path
import statistics
import sys
from time import perf_counter


def make_graph(n, family):
    names = [f"点 {i}" for i in range(n)]
    if family == "clique":
        pairs = combinations(range(n), 2)
    elif family == "path":
        pairs = ((i, i+1) for i in range(n-1))
    else:
        rim = n - 1
        pairs = [(i, (i+1) % rim) for i in range(rim)] + [(i, rim) for i in range(rim)]
    adj = {v: set() for v in names}
    for a, b in pairs:
        adj[names[a]].add(names[b])
        adj[names[b]].add(names[a])
    return adj


def measure(f):
    times = []
    for _ in range(3):
        started = perf_counter()
        f()
        times.append(perf_counter()-started)
    return statistics.median(times) * 1000


def output_size(f, *args):
    target = io.StringIO()
    with contextlib.redirect_stdout(target):
        f(*args)
    return len(target.getvalue().encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="directory containing atlas.py and verify.py")
    args = parser.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    import atlas
    import verify
    print("Python", sys.version.split()[0], "median of 3 runs, ms; excludes parsing and file IO")
    print("family n edges solve_ms verify_ms explain_bytes summary_bytes certificate_sha256")
    for family in ("clique", "path", "wheel"):
        for n in (128,256,512):
            adj = make_graph(n, family)
            traces = []
            cert = atlas.solve(adj, traces)
            assert cert['chordal'] == (family != "wheel")
            solve_ms = measure(lambda: atlas.solve(adj))
            verify_ms = measure(lambda: verify.verify(adj, cert))
            size = output_size(atlas.describe, adj, cert, traces)
            summary = output_size(atlas.summarize, adj, cert, traces) if hasattr(atlas, "summarize") else "-"
            digest = hashlib.sha256(json.dumps(cert, sort_keys=True).encode()).hexdigest()
            print(f"{family} {n} {sum(map(len,adj.values()))//2} {solve_ms:.3f} {verify_ms:.3f} {size} {summary} {digest}")


if __name__ == "__main__":
    main()
