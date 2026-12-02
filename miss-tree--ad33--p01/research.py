"""Replicate exhaustive correctness checks and paired timings into a new directory."""
import argparse
import csv
import itertools
import json
import platform
import statistics
import sys
import time
from pathlib import Path

from obst import fill, reconstruct
from v0 import path, shapes


def check_paths(tree, n, p, q):
    nodes = {node["id"]: node for node in tree["nodes"]}
    order = []

    def inorder(node_id):
        node = nodes[node_id]
        if "key" in node:
            inorder(node["left"])
            order.append(node["key"])
            inorder(node["right"])

    inorder(tree["root"])
    assert order == list(range(n))
    total = 0
    for pos in range(2 * n + 1):
        node = nodes[tree["root"]]
        count = 0
        while "key" in node:
            count += 1
            key_pos = 2 * node["key"] + 1
            if pos == key_pos:
                break
            node = nodes[node["left" if pos < key_pos else "right"]]
        target_id = f"key:{pos // 2}" if pos % 2 else f"gap:{pos // 2}"
        assert node["id"] == target_id and node["comparisons"] == count
        total += count * (p if pos % 2 else q)[pos // 2]
    return total


def exhaustive(writer):
    counts = []
    for n in range(5):
        profiles = []
        for tree in shapes(0, n):
            profiles.append((tuple(path(tree, t) for t in range(2 * n + 1)), tree[0] if tree else -1))
        count = 0
        for bits in itertools.product(range(2), repeat=2 * n + 1):
            p, q = bits[1::2], bits[::2]
            full, fast = (fill(p, q, name) for name in ("full", "knuth"))
            scaled = fill([7 * w for w in p], [7 * w for w in q], "knuth")
            assert full.root == fast.root == scaled.root and full.cost == fast.cost
            best, root = min((sum(a * b for a, b in zip(bits, costs)), k) for costs, k in profiles)
            tree = reconstruct(fast.root, list(range(n)), p, q)
            replay = check_paths(tree, n, p, q)
            assert best == full.cost[0][n] == replay and scaled.cost[0][n] == 7 * best
            assert full.root[0][n] == (root if n else None)
            for i in range(n):
                for j in range(i + 2, n + 1):
                    assert full.root[i][j - 1] <= full.root[i][j] <= full.root[i + 1][j]
            assert full.candidates == n * (n + 1) * (n + 2) // 6
            writer.writerow((n, "".join(map(str, bits)), len(profiles), root, best, replay,
                             full.candidates, fast.candidates))
            count += 1
        counts.append(count)
    return counts


def families(n):
    yield "uniform", [1] * n, [1] * (n + 1)
    hits = [1] * n
    hits[n // 2] = 10 * n
    yield "hot_hit", hits, [1] * (n + 1)
    yield "zero", [0] * n, [0] * (n + 1)
    yield "left_gap", [1] * n, [10 * n] + [0] * n


def benchmark(writer):
    summary = []
    for n in (1, 2, 4, 8, 16, 32, 64, 128):
        for family, p, q in families(n):
            ref, opt = (fill(p, q, name) for name in ("full", "knuth"))
            assert ref.cost == opt.cost and ref.root == opt.root
            timings = {"full": [], "knuth": []}
            # Perform multiple fills per timing on small inputs to resolve microseconds.
            loops = max(1, 128 // n)
            for repetition in range(7):
                order = ("full", "knuth") if repetition % 2 == 0 else ("knuth", "full")
                for method in order:
                    start = time.perf_counter_ns()
                    for _ in range(loops):
                        fill(p, q, method)
                    elapsed = time.perf_counter_ns() - start
                    timings[method].append(elapsed / loops)
                    writer.writerow([n, family, repetition, method, loops, elapsed,
                                     ref.candidates if method == "full" else opt.candidates])
            summary.append(dict(n=n, family=family, cost=ref.cost[0][n],
                                full_candidates=ref.candidates, knuth_candidates=opt.candidates,
                                median_ns={m: statistics.median(v) for m, v in timings.items()}))
    return summary


def experiment(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "exhaustive.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(("n", "q0_p0_q1_etc", "tree_shapes", "root_index", "oracle_cost",
                    "path_cost", "full_candidates", "knuth_candidates"))
        counts = exhaustive(w)
    with (directory / "timings.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(("n", "family", "repeat", "method", "fills", "elapsed_ns", "candidates_per_fill"))
        summary = benchmark(w)
    uni = {r["n"]: r for r in summary if r["family"] == "uniform"}
    ratios = {m: uni[64][m] / uni[32][m] for m in ("full_candidates", "knuth_candidates")}
    assert ratios["full_candidates"] > 7 and ratios["knuth_candidates"] < 5
    sweep = []
    for misses in range(11):
        p, q = [1, 1, 1], [misses, 0, 0, 0]
        opt = fill(p, q, "knuth")
        ignored = fill(p, [0] * 4, "knuth")
        avoided_cost = check_paths(reconstruct(ignored.root, [0, 1, 2], p, q), 3, p, q)
        sweep.append(dict(misses=misses, root=opt.root[0][3], cost=opt.cost[0][3],
                          total_weight=misses + 3, hit_only_tree_cost=avoided_cost))
    report = dict(python=sys.version, platform=platform.platform(), counts_by_n=counts,
                  total_cases=sum(counts), uniform_growth_32_to_64=ratios,
                  root_switch_sweep=sweep, bench=summary)
    (directory / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"{sum(counts)} exhaustive instances; {len(summary)} family/size pairs")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_directory", type=Path)
    experiment(parser.parse_args().output_directory)
