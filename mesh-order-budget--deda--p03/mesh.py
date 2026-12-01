"""Structural and amortization measurements for symmetric CSR mesh operators."""
import argparse
import csv
import json
import math
import os
import platform
import sys
from pathlib import Path
from time import perf_counter_ns

# Set before importing numpy/scipy so the benchmark is reproducible.
for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np
import scipy
from scipy import sparse
from scipy.sparse.csgraph import reverse_cuthill_mckee

METHODS = ("input", "degree", "rcm")
CELLS = ((32, 32), (96, 96), (8, 128), (16, 576), (10, 10, 10), (21, 21, 21))
SEEDS = (11, 23, 37, 53, 71)


def graph(shape, star=False):
    nodes = np.arange(math.prod(shape), dtype=np.int32).reshape(shape)
    if star:
        leaves = nodes[nodes != nodes.size // 2]
        start, end = np.full_like(leaves, nodes.size // 2), leaves
    else:
        pairs = [np.moveaxis(nodes, axis, 0) for axis in range(nodes.ndim)]
        start = np.concatenate([v[:-1].ravel() for v in pairs])
        end = np.concatenate([v[1:].ravel() for v in pairs])
    i, j = np.r_[start, end], np.r_[end, start]
    return sparse.csr_matrix((np.ones(i.size), (i, j)), shape=(nodes.size,) * 2)


def permute(a, p):
    b = a[p][:, p]
    b.sort_indices()
    return b


def ordering(a, method):
    if method == "input":
        return np.arange(a.shape[0])
    if method == "degree":
        return np.argsort(np.diff(a.indptr), kind="stable")
    return reverse_cuthill_mckee(a, symmetric_mode=True)


def metrics(a):
    row, col = a.nonzero()
    left = np.arange(a.shape[0])
    np.minimum.at(left, row, col)
    return int(np.max(np.abs(row - col), initial=0)), int((np.arange(left.size) - left).sum())


def measure(shape, star, label, seed, rounds, order_dir):
    rng = np.random.default_rng(seed)
    a = graph(shape, star)
    if label == "shuffled":
        a = permute(a, rng.permutation(a.shape[0]))
    operator = (sparse.diags(1 + np.diff(a.indptr), dtype=np.float64) - a).tocsr()
    operator.sort_indices()
    x = rng.standard_normal(a.shape[0])
    expected = operator @ x
    case = dict(shape="x".join(map(str, shape)), graph="star" if star else "grid",
                label=label, seed=seed)
    setups, matrices, orders, records = {}, {}, {}, []
    for method in rng.permutation(METHODS):
        before = perf_counter_ns()
        p = ordering(a, method)
        if method == "input":
            b, xp, cost = operator, x, 0
        else:
            b, xp = permute(operator, p), x[p]
            cost = perf_counter_ns() - before
        setups[method] = cost
        np.testing.assert_array_equal(np.sort(p), np.arange(p.size))
        np.testing.assert_allclose(b @ xp, expected[p], rtol=1e-11, atol=1e-11)
        matrices[method] = (b, xp)
        orders[method] = p
        bandwidth, profile = metrics(b)
        records.append(dict(**case, method=method, n=p.size, nnz=b.nnz,
                            bandwidth=bandwidth, profile=profile, setup_ns=cost))
    if order_dir:
        np.savez_compressed(order_dir / ("-".join(map(str, case.values())) + ".npz"), **orders)
    raw, times = [], {m: [] for m in METHODS}
    repeats = max(3, min(200, 2000000 // operator.nnz))
    for block in range(rounds):
        for position, method in enumerate(rng.permutation(METHODS)):
            b, xp = matrices[method]
            b @ xp
            before = perf_counter_ns()
            for _ in range(repeats):
                b @ xp
            duration = perf_counter_ns() - before
            times[method].append(duration / repeats)
            raw.append(dict(**case, block=block, position=position, method=method,
                            repeats=repeats, elapsed_ns=duration))
    for row in records:
        m = row["method"]
        delta = np.subtract(times["input"], times[m])
        row["median_spmv_ns"] = round(float(np.median(times[m])), 2)
        row["paired_saving_ns"] = round(float(np.median(delta)), 2)
        row["positive_blocks"] = int((delta > 0).sum())
        row["break_even_calls"] = (math.ceil(setups[m] / np.median(delta))
                                   if (delta > 0).all() else "")
    return records, raw


def validate():
    for n in (1, 2, 17, 257):
        assert metrics(graph((n,))) == (int(n > 1), n - 1)
    a = sparse.block_diag((graph((17,)), graph((9,), True), graph((1,))), format="csr")
    for m in METHODS:
        p = ordering(a, m)
        assert sorted(p) == list(range(a.shape[0]))
        assert metrics(permute(a, p))[0] == metrics(permute(a, p[::-1]))[0]
    star = graph((17,), True)
    pair = metrics(star), metrics(permute(star, ordering(star, "rcm")))
    assert pair == ((8, 44), (15, 16))
    print("PASS path, isolate, disconnected graph, permutations, reversal, centered star", pair)


def cases(mode, shape, star, label, seed):
    if mode == "case":
        yield shape, star, label, seed
        return
    if mode == "demo":
        yield (32, 32), False, "shuffled", 11
        yield (17,), True, "natural", 11
        return
    for dims in CELLS:
        for numbering in ("natural", "shuffled"):
            for s in SEEDS:
                yield dims, False, numbering, s
    for size in (17, 257):
        for is_star in (False, True):
            yield (size,), is_star, "natural", 11
    yield (512, 512), False, "shuffled", 11


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("check", "demo", "full", "case"))
    ap.add_argument("--out", type=Path, default=Path("results"))
    ap.add_argument("--shape", default="32x32", help="case dimensions, e.g. 10x10x10")
    ap.add_argument("--star", action="store_true", help="case: a centered star of size n")
    ap.add_argument("--label", choices=("natural", "shuffled"), default="shuffled")
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--rounds", type=int, default=7)
    ap.add_argument("--save-orders", action="store_true", help="export new-to-input index vectors")
    opts = ap.parse_args()
    if opts.mode == "check":
        validate()
        return
    try:
        shape = tuple(map(int, opts.shape.split("x")))
    except ValueError:
        ap.error("dimensions must be integers separated by x")
    if min(shape) < 1 or math.prod(shape) > 1000000 or len(shape) > 3:
        ap.error("use 1–3 positive dimensions totaling at most 1,000,000 vertices")
    if opts.star and len(shape) != 1:
        ap.error("a star takes a single dimension")
    if opts.rounds < 3 or opts.seed < 0:
        ap.error("use at least 3 rounds and a nonnegative seed")
    if opts.out.exists():
        ap.error("output exists; choose a fresh directory")
    opts.out.mkdir(parents=True)
    order_dir = opts.out / "orders" if opts.save_orders else None
    if order_dir:
        order_dir.mkdir()
    records, raw = [], []
    for args in cases(opts.mode, shape, opts.star, opts.label, opts.seed):
        r, t = measure(*args, opts.rounds, order_dir)
        records.extend(r)
        raw.extend(t)
    for name, rows in (("metrics", records), ("timings", raw)):
        with (opts.out / (name + ".csv")).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    meta = dict(mode=opts.mode, rounds=opts.rounds, python=platform.python_version(),
                numpy=np.__version__, scipy=scipy.__version__, machine=platform.machine(),
                platform=platform.system(), thread_limit=1, timer="perf_counter_ns",
                cases=len(records) // len(METHODS), argv=sys.argv[1:])
    (opts.out / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"{meta['cases']} cases -> {opts.out}")


if __name__ == "__main__":
    main()
