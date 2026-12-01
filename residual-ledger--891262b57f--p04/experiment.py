"""A paired, budgeted comparison of one-shot CG residual replacement."""
import argparse
import csv
import gzip
import io
import json
import math
import os
from pathlib import Path
import platform
import tempfile
from time import perf_counter

import numpy as np
import scipy
from scipy import sparse

ARMS = {"plain32": (np.float32, None), "early10": (np.float32, 10),
        "late1": (np.float32, 1), "plain64": (np.float64, None)}
TRACE_FIELDS = ("grid", "spread", "seed", "arm", "products", "event", "recursive_rel", "true_rel")


def build_system(grid, spread, seed):
    """The exact integer/dyadic system represented by CSR and a separate stencil."""
    if not (2 <= grid <= 128 and 0 <= spread <= 10 and 0 <= seed < 2**32):
        raise ValueError("grid must be 2..128, spread 0..10, seed 0..2^32-1")
    ds, bs = np.random.SeedSequence([grid, spread, seed]).spawn(2)
    k = np.random.default_rng(ds).integers(-spread, spread + 1, size=(grid, grid))
    d = np.exp2(k.astype(np.float64))
    b = 2.0 * np.random.default_rng(bs).integers(2, size=grid * grid) - 1.0
    nodes = np.arange(grid * grid).reshape(grid, grid)
    edge_a = np.r_[nodes[:, :-1].ravel(), nodes[:-1].ravel()]
    edge_b = np.r_[nodes[:, 1:].ravel(), nodes[1:].ravel()]
    row = np.r_[nodes.ravel(), edge_a, edge_b]
    col = np.r_[nodes.ravel(), edge_b, edge_a]
    values = np.r_[np.full(grid * grid, 4.0), -np.ones(2 * len(edge_a))]
    matrix = sparse.csr_matrix((values * d.flat[row] * d.flat[col], (row, col)),
                               shape=(grid * grid, grid * grid))
    return d, b, matrix


def stencil_product(d, x):
    """Independent mathematical evaluator, using the four neighbor slices."""
    u = d * np.asarray(x, dtype=np.float64).reshape(d.shape)
    v = 4 * u
    v[1:] -= u[:-1]
    v[:-1] -= u[1:]
    v[:, 1:] -= u[:, :-1]
    v[:, :-1] -= u[:, 1:]
    return (d * v).ravel()


def solve(matrix, d, b64, arm, tol, cap, observe=None):
    if arm not in ARMS or not (0 < tol < 1) or cap < 1:
        raise ValueError("invalid arm, tolerance, or budget")
    dtype, multiplier = ARMS[arm]
    work_matrix = matrix.astype(dtype, copy=False)
    b = b64.astype(dtype, copy=False)
    norm_b = np.linalg.norm(b)
    norm_b64 = np.linalg.norm(b64)
    x = np.zeros_like(b)
    r, p = b.copy(), b.copy()
    rho = np.dot(r, r)
    rec = 0.0 if norm_b == 0 else 1.0
    steps = refreshes = 0
    trigger = None
    observer_seconds = 0.0
    start = perf_counter()

    def record(event):
        nonlocal observer_seconds
        if observe is not None:
            before = perf_counter()
            true = float(np.linalg.norm(b64 - stencil_product(d, x)) / (norm_b64 or 1.0))
            observe(steps + refreshes, event, rec, true)
            observer_seconds += perf_counter() - before

    record("start")
    stop = "zero_rhs" if norm_b == 0 else "budget"
    while norm_b != 0 and steps + refreshes < cap:
        ap = work_matrix @ p
        steps += 1
        pap = np.dot(p, ap)
        if pap <= 0 or not np.isfinite(pap) or not np.isfinite(rho):
            stop = "breakdown"
            record(stop)
            break
        alpha = rho / pap
        x += alpha * p
        r -= alpha * ap
        rho_next = np.dot(r, r)
        rec = float(np.sqrt(rho_next) / norm_b)
        record("cg")
        if not math.isfinite(rec):
            stop = "breakdown"
            break
        if multiplier is not None and refreshes == 0 and rec <= multiplier * tol:
            trigger = steps
            if steps == cap:
                stop = "budget_before_refresh"
                break
            r = (b64 - matrix @ x.astype(np.float64)).astype(dtype)
            refreshes += 1
            rho = np.dot(r, r)
            rec = float(np.sqrt(rho) / norm_b)
            p = r.copy()
            record("refresh")
        else:
            p *= rho_next / rho
            p += r
            rho = rho_next
        if rec <= tol:
            stop = "recursive_target"
            break
    score_start = perf_counter()
    elapsed = score_start - start
    true = float(np.linalg.norm(b64 - stencil_product(d, x)) / (norm_b64 or 1.0))
    final_score_seconds = perf_counter() - score_start
    result = dict(steps=steps, refreshes=refreshes, trigger=trigger, products=steps + refreshes,
                  stop=stop, recursive_rel=rec, true_rel=true, success=int(true <= tol),
                  false_success=int(stop == "recursive_target" and true > tol),
                  solver_seconds=elapsed - observer_seconds, observed_wall_seconds=elapsed,
                  diagnostic_seconds=observer_seconds, final_score_seconds=final_score_seconds)
    return x, result


def direct_control():
    d, b, matrix = build_system(5, 2, 31)
    dense = matrix.toarray()
    eigs = np.linalg.eigvalsh(dense)
    reference = np.linalg.solve(dense, b)
    x, result = solve(matrix, d, b, "plain64", 1e-11, 500)
    return dict(symmetry_error=float(np.max(abs(dense - dense.T))),
                lambda_min=float(eigs[0]), lambda_max=float(eigs[-1]),
                condition_2=float(eigs[-1] / eigs[0]),
                direct_rel=float(np.linalg.norm(stencil_product(d, reference) - b) / np.linalg.norm(b)),
                relative_solution_error=float(np.linalg.norm(x - reference) / np.linalg.norm(reference)),
                true_rel=result["true_rel"])


def paired_analysis(rows, boot_count, bootstrap_seed=81723):
    strata = sorted({(r["grid"], r["spread"]) for r in rows})
    rng = np.random.default_rng(bootstrap_seed)
    sampled_means = np.zeros(boot_count)
    stratum_effects, breakdown = [], []
    for grid, spread in strata:
        subset = [r for r in rows if r["grid"] == grid and r["spread"] == spread]
        paired = {}
        for row in subset:
            paired.setdefault(row["seed"], {})[row["arm"]] = row
        diff = np.array([p["early10"]["success"] - p["late1"]["success"] for p in paired.values()])
        stratum_effects.append(float(diff.mean()))
        for start in range(0, boot_count, 128):
            count = min(128, boot_count - start)
            indices = rng.integers(0, len(diff), size=(count, len(diff)))
            sampled_means[start:start + count] += diff[indices].mean(axis=1) / len(strata)
        for arm in ARMS:
            cases = [p[arm] for p in paired.values()]
            breakdown.append(dict(grid=grid, spread=spread, arm=arm, n=len(cases),
                                  successes=sum(r["success"] for r in cases),
                                  false_successes=sum(r["false_success"] for r in cases),
                                  refreshes=sum(r["refreshes"] for r in cases),
                                  capped=sum(r["stop"].startswith("budget") for r in cases),
                                  breakdowns=sum(r["stop"] == "breakdown" for r in cases),
                                  median_products=float(np.median([r["products"] for r in cases])),
                                  median_true_rel=float(np.median([r["true_rel"] for r in cases]))))
    low, high = np.quantile(sampled_means * 100, [.025, .975])
    return dict(effect_pp=100 * float(np.mean(stratum_effects)), ci95_pp=[float(low), float(high)],
                verdict="refuted" if high < 5 else ("supported" if low > 5 else "inconclusive"),
                bootstrap_draws=boot_count, bootstrap_seed=bootstrap_seed, strata=breakdown)


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def run(args, destination, apply_primary_rule=True):
    rows = []
    started = perf_counter()
    with (destination / "traces.csv.gz").open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as traces:
                writer = csv.writer(traces)
                writer.writerow(TRACE_FIELDS)
                for grid in args.grids:
                    for spread in args.spreads:
                        for seed in range(args.seed_start, args.seed_start + args.seeds):
                            d, b, matrix = build_system(grid, spread, seed)
                            for arm in ARMS:
                                def log(product, event, recursive, true):
                                    writer.writerow((grid, spread, seed, arm, product, event,
                                                     f"{recursive:.9g}", f"{true:.9g}"))
                                trace_this = args.trace == "all" or seed == args.seed_start
                                _, out = solve(matrix, d, b, arm, args.tol, args.cap,
                                               observe=log if trace_this else None)
                                rows.append(dict(grid=grid, spread=spread, seed=seed, arm=arm, **out))
    write_csv(destination / "runs.csv", rows)
    report = paired_analysis(rows, args.bootstrap)
    if not apply_primary_rule:
        report["verdict"] = "exploratory_budget"
    write_csv(destination / "strata.csv", report.pop("strata"))
    elapsed = perf_counter() - started
    report.update(direct_control=direct_control(), configuration=dict(
        grids=args.grids, spreads=args.spreads, seeds_per_stratum=args.seeds, budget=args.cap,
        tolerance=args.tol, seed_start=args.seed_start,
        trace_seeds=(list(range(args.seed_start, args.seed_start + args.seeds))
                     if args.trace == "all" else [args.seed_start]), seed_generator="SeedSequence([grid,spread,seed]).spawn(2); PCG64"),
        measured_wall_seconds=elapsed, environment=dict(python=platform.python_version(),
        numpy=np.__version__, scipy=scipy.__version__, platform=platform.platform(),
        OPENBLAS_NUM_THREADS=os.environ.get("OPENBLAS_NUM_THREADS")))
    (destination / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k:report[k] for k in ("effect_pp", "ci95_pp", "verdict", "measured_wall_seconds")}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="destination must be new")
    parser.add_argument("--grids", nargs="+", type=int, default=[16, 32])
    parser.add_argument("--spreads", nargs="+", type=int, default=[0, 1, 2, 3])
    parser.add_argument("--seeds", type=int, default=32, help="number of consecutive seeds")
    parser.add_argument("--seed-start", type=int, default=0, help="first seed (included)")
    parser.add_argument("--trace", choices=("first","all"), default="first",
                        help="record every step for the first seed per stratum or for all seeds")
    parser.add_argument("--tol", type=float, default=1e-5)
    parser.add_argument("--cap", type=int, default=500)
    parser.add_argument("--bootstrap", type=int, default=10000)
    args = parser.parse_args()
    if (not (1 <= args.seeds <= 10000 and 1 <= args.bootstrap <= 100000) or
        not (0 <= args.seed_start and args.seed_start + args.seeds <= 2**32) or
        not (0 < args.tol < 1 and 1 <= args.cap <= 100000) or
        any(n < 2 or n > 128 for n in args.grids) or any(s < 0 or s > 10 for s in args.spreads) or
        len(set(args.grids)) != len(args.grids) or len(set(args.spreads)) != len(args.spreads)):
        parser.error("out-of-range or duplicate parameters; see README")
    dest = args.out.resolve()
    if dest.exists():
        parser.error(f"destination exists: {dest}")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(prefix=".residual-", dir=dest.parent) as temp:
        stage = Path(temp) / "data"
        stage.mkdir()
        run(args, stage)
        # An intervening completed run has a nonempty directory and cannot be replaced.
        if dest.exists():
            parser.error(f"destination appeared during run: {dest}")
        stage.rename(dest)


if __name__ == "__main__":
    main()
