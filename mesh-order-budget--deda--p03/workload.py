"""Compare fixed-input SpMV and an output-fed SpMV chain in paired blocks."""
import argparse
import csv
import json
import math
import platform
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from mesh import METHODS, graph, np, ordering, permute, scipy, sparse


def multiply(matrix, initial, steps, workload):
    if workload == "chain":
        state = initial
        for _ in range(steps):
            state = matrix @ state
        return state
    for _ in range(steps):
        state = matrix @ initial
    return state


def save_csv(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def compare(side, steps, rounds, seed, out):
    rng = np.random.default_rng(seed)
    a = graph((side, side))
    a = permute(a, rng.permutation(a.shape[0]))
    b = (sparse.diags(1 + np.diff(a.indptr), dtype=np.float64) - a).tocsr()
    b.sort_indices()
    x = rng.standard_normal(a.shape[0])
    ref = {"fixed": b @ x, "chain": multiply(b, x, steps, "chain")}
    assert not np.array_equal(ref["fixed"], ref["chain"])
    inputs, setup = {}, {}
    for method in rng.permutation(METHODS):
        t = perf_counter_ns()
        p = ordering(a, method)
        if method == "input":
            matrix, vector, cost = b, x, 0
        else:
            matrix, vector = permute(b, p), x[p]
            cost = perf_counter_ns() - t
        inputs[method] = matrix, vector, p
        setup[method] = cost

    pairs = [(mode, m) for mode in ref for m in METHODS]
    times = {k: [] for k in pairs}
    raw = []
    for block in range(rounds):
        for pos, idx in enumerate(rng.permutation(len(pairs))):
            mode, method = pairs[idx]
            matrix, vector, p = inputs[method]
            matrix @ vector
            t = perf_counter_ns()
            result = multiply(matrix, vector, steps, mode)
            elapsed = perf_counter_ns() - t
            target = ref[mode][p]
            relative_error = np.max(np.abs(result - target)) / np.max(np.abs(target))
            if not relative_error < 1e-11:
                raise ArithmeticError(f"{mode} {method} relative error {relative_error}")
            raw.append(dict(block=block, position=pos, workload=mode, method=method, steps=steps,
                            elapsed_ns=elapsed, relative_max_error=relative_error))
            times[mode, method].append(elapsed / steps)
    summary = []
    for mode, method in pairs:
        saves = np.subtract(times[mode, "input"], times[mode, method])
        summary.append(dict(workload=mode, method=method, setup_ns=setup[method],
                            median_call_ns=median(times[mode, method]), paired_saving_ns=median(saves),
                            positive_blocks=int((saves > 0).sum()),
                            break_even_calls=math.ceil(setup[method] / median(saves))
                            if (saves > 0).all() else ""))
    out.mkdir(parents=True)
    save_csv(out / "blocks.csv", raw)
    save_csv(out / "summary.csv", summary)
    meta = dict(side=side, steps=steps, rounds=rounds, seed=seed, numpy=np.__version__,
                scipy=scipy.__version__, python=platform.python_version(), machine=platform.machine(),
                nnz=b.nnz, fixed_max_abs=float(np.max(np.abs(ref["fixed"]))),
                chain_max_abs=float(np.max(np.abs(ref["chain"]))), thread_limit=1)
    (out / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
    print((out / "summary.csv").read_text(), end="")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--side", type=int, default=512)
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--rounds", type=int, default=7)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if not (2 <= args.side <= 1000 and 2 <= args.steps <= 16 and args.rounds >= 3 and args.seed >= 0):
        ap.error("use side 2..1000, steps 2..16, at least 3 rounds and a nonnegative seed")
    if args.out.exists():
        ap.error("choose a fresh output directory")
    compare(**vars(args))
