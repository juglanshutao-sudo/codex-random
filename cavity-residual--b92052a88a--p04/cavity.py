"""Steady closed diffuse exchange; budgets count evaluated F @ J products."""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import tempfile
from pathlib import Path

import numpy as np

from certificate import Certificate, rational


def validated(data):
    if not isinstance(data, dict):
        raise ValueError("case must be a JSON object")
    arrays = []
    for key in ("F", "rho", "emission"):
        raw = np.asarray(data.get(key))
        if raw.dtype.kind not in "iuf":
            raise ValueError(f"{key} must contain real numbers")
        arr = np.asarray(raw, dtype=float)
        if not np.isfinite(arr).all():
            raise ValueError(f"{key} must contain finite numbers")
        arrays.append(arr)
    F, rho, emission = arrays
    if F.ndim != 2 or not 1 <= len(F) <= 256 or F.shape[1] != len(F):
        raise ValueError("F must be a square matrix with 1 to 256 patches")
    if rho.shape != (len(F),) or emission.shape != rho.shape:
        raise ValueError("rho and emission must have one value per patch")
    if (F < 0).any() or (rho < 0).any() or (rho >= 1).any() or (emission < 0).any():
        raise ValueError("require F, emission ≥ 0 and 0 ≤ rho < 1")
    if not np.allclose(F.sum(axis=1), 1, rtol=0, atol=1e-12):
        raise ValueError("F rows must sum to one for a closed cavity")
    areas = np.asarray(data.get("areas", np.ones(len(F))))
    if areas.shape != rho.shape or areas.dtype.kind not in "iuf":
        raise ValueError("areas must contain one positive real number per patch")
    areas = areas.astype(float)
    if not np.isfinite(areas).all() or (areas <= 0).any():
        raise ValueError("each patch area must be positive and finite")
    # Compare local exchanged powers so small surfaces retain a meaningful test.
    exchange = areas[:, None] * F
    if not np.allclose(exchange, exchange.T, rtol=1e-12, atol=0):
        raise ValueError("reciprocity requires areas[i]*F[i,j] = areas[j]*F[j,i]")
    return F, rho, emission, areas



def make_case(coupling=0.1, reflectance=0.995, contrast=0.02, uniform=False):
    """Two four-patch regions; each patch sees two neighbors and one bridge."""
    if not 0 <= coupling <= 1 or not 0 <= contrast <= reflectance < 1:
        raise ValueError("require 0 ≤ coupling ≤ 1, 0 ≤ contrast ≤ reflectance < 1")
    F = np.zeros((8, 8))
    for i in range(8):
        ring = 4 * (i // 4)
        F[i, ring + (i + 1) % 4] = (1-coupling) * 0.5
        F[i, ring + (i - 1) % 4] = (1-coupling) * 0.5
        F[i, (i + 4) % 8] = coupling
    rho = [reflectance - contrast * scale for scale in (0, .2, .4, .7, .25, .5, 1, .8)]
    emission = [1.] * 8 if uniform else [1., 0., 0., 0., 0., 0., 0., 0.]
    return dict(F=F.tolist(), rho=rho, emission=emission)


def sphere_case(ratio, inner_reflectance, outer_reflectance):
    """Two concentric gray spheres. ratio = A_inner/A_outer = (r/R)^2."""
    if not 0 < ratio < 1 or not 0 <= inner_reflectance < 1 or not 0 <= outer_reflectance < 1:
        raise ValueError("require 0 < area ratio < 1 and 0 ≤ reflectances < 1")
    return dict(F=[[0., 1.], [ratio, 1-ratio]], areas=[ratio, 1.],
                rho=[inner_reflectance, outer_reflectance], emission=[1., 0.])


def mixed_step(history, image, residual, memory):
    history.append((image, residual))
    del history[:max(0, len(history)-memory-1)]
    cols = len(history) - 1
    if cols == 0:
        return image, "ordinary_start", 0, 0, 1., float(image.min())
    differences = np.column_stack([r-residual for _, r in history[:-1]])
    coeff, _, rank, _ = np.linalg.lstsq(differences, -residual, rcond=1e-12)
    weights = np.append(coeff, 1 - coeff.sum())
    weight_norm = float(abs(weights).sum())
    proposed = np.column_stack([g for g, _ in history]) @ weights
    minimum = float(proposed.min())
    if rank < cols:
        reason = "restart_rank"
    elif weight_norm > 1e5:
        reason = "restart_weights"
    elif not np.isfinite(proposed).all() or minimum < 0:
        reason = "restart_physical"
    else:
        return proposed, "mixed", cols, int(rank), weight_norm, minimum
    history.clear()
    return image, reason, cols, int(rank), weight_norm, minimum


class Transfer:
    def __init__(self, F):
        self.F = F
        self.products = 0

    def apply(self, state):
        self.products += 1
        return self.F @ state


def iterate(F, rho, emission, areas, proof, method, budget, memory, target):
    x = np.zeros(len(F))
    history = []
    exchange = Transfer(F)
    target_exact = rational(target)
    records = []
    while exchange.products < budget:
        irradiation = exchange.apply(x)
        image = emission + rho * irradiation
        residual = image - x
        norm = float(np.max(abs(residual)))
        row = dict(method=method, products=exchange.products,
                   float_residual_inf=norm, **proof.assess(x, target_exact),
                   energy_defect=float(areas @ (emission - (1-rho)*irradiation)),
                   minimum_J=float(x.min()), J=json.dumps(x.tolist(), separators=(",", ":")))
        if exchange.products == budget:
            step = (x, "budget_end", 0, 0, 0., float(x.min()))
        elif method == "plain" or norm == 0:
            step = (image, "ordinary" if norm else "fixed_float", 0, 0, 1., float(image.min()))
        else:
            step = mixed_step(history, image, residual, memory)
        x, row["next_step"], row["history_columns"], row["rank"], row["weight_l1"], row["candidate_min"] = step
        records.append(row)
    return records


def run(data, budget, memory, target):
    if not 1 <= budget <= 10000 or not 1 <= memory <= 32:
        raise ValueError("budget must be in 1..10000 and memory in 1..32")
    if not math.isfinite(target) or target <= 0:
        raise ValueError("target must be positive and finite")
    F, rho, emission, areas = validated(data)
    proof = Certificate(F, rho, emission)
    traces = []
    methods = {}
    for method in ("plain", "anderson"):
        rows = iterate(F, rho, emission, areas, proof, method, budget, memory, target)
        determinate = next((r for r in rows if r["true_decision"] != "miss"), None)
        first_true = determinate["products"] if determinate and determinate["true_decision"] == "hit" else None
        status = determinate["true_decision"] if determinate else "budget_exhausted"
        methods[method] = dict(first_true=first_true, first_true_status=status,
                               first_certified_hit=next((r["products"] for r in rows if r["true_decision"] == "hit"), None),
                               first_bound=next((r["products"] for r in rows if r["bound_hit"]), None),
                               first_residual=next((r["products"] for r in rows if r["residual_hit"]), None),
                               first_float_residual=next((r["products"] for r in rows if r["float_residual_inf"] <= target), None),
                               final_error=rows[-1]["error_inf"], final_error_interval=[rows[-1]["error_lower"],rows[-1]["error_upper"]],
                               final_residual=rows[-1]["residual_inf"],
                               restarts=sum(r["next_step"].startswith("restart") for r in rows),
                               negative_candidates=sum(r["candidate_min"] < 0 for r in rows))
        traces.extend(rows)
    summary = dict(budget=budget, target=target, memory=memory, patches=len(F),
                   areas=areas.tolist(), diagnostic_rows=len(traces),
                   **proof.metadata(), methods=methods)
    return summary, traces


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def write_run(data, budget, memory, target, out):
    if out.exists():
        raise ValueError(f"output already exists: {out}; select a new run directory")
    summary, rows = run(data, budget, memory, target)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".cavity-", dir=out.parent) as staging:
        folder = Path(staging)/"run"
        folder.mkdir()
        dump(folder/"case.json", data)
        dump(folder/"summary.json", summary)
        with (folder/"trace.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        os.rename(folder, out)
    return summary


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    create = sub.add_parser("make", help="print an eight-patch JSON case to stdout")
    create.add_argument("--coupling", type=float, default=.1)
    create.add_argument("--reflectance", type=float, default=.995)
    create.add_argument("--contrast", type=float, default=.02, help="absolute reflectance range")
    create.add_argument("--uniform-source", action="store_true")
    sphere = sub.add_parser("spheres", help="print a two-sphere analytical view-factor case")
    sphere.add_argument("--area-ratio", type=float, default=.5, help="inner area / outer area")
    sphere.add_argument("--inner-reflectance", type=float, default=.5)
    sphere.add_argument("--outer-reflectance", type=float, default=.75)
    compare = sub.add_parser("run", help="compare both methods from zero")
    compare.add_argument("case", type=Path)
    compare.add_argument("--budget", type=int, default=80)
    compare.add_argument("--memory", type=int, default=4)
    compare.add_argument("--target", type=float, default=1e-5)
    compare.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            if args.command == "make":
                case = make_case(args.coupling, args.reflectance, args.contrast, args.uniform_source)
                print(json.dumps(case, indent=2))
            elif args.command == "spheres":
                print(json.dumps(sphere_case(args.area_ratio, args.inner_reflectance, args.outer_reflectance), indent=2))
            else:
                case = json.loads(args.case.read_text(encoding="utf-8"))
                summary = write_run(case, args.budget, args.memory, args.target, args.out)
                print(json.dumps(summary["methods"], indent=2))
    except (OSError, ValueError, TypeError, OverflowError, FloatingPointError, np.linalg.LinAlgError) as exc:
        cli.exit(2, f"cavity: {exc}\n")


if __name__ == "__main__":
    main()
