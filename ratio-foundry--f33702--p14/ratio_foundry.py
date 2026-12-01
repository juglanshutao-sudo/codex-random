"""Exact synthesis of ideal external compound trains from finite stock."""
import argparse
from collections import Counter
import csv
from fractions import Fraction
import json
from pathlib import Path
import re
import sys


class InputError(ValueError):
    """A job cannot be interpreted within the documented input grammar."""


class SearchLimit(ValueError):
    """A work budget expired. No complete result exists for this run."""


def natural(value, label):
    if type(value) is not int or value < 1:
        raise InputError(f"{label} must be a positive JSON integer")
    return value


def specification(job):
    allowed = {"name", "stock", "target", "min_stages", "max_stages", "direction"}
    if not isinstance(job, dict):
        raise InputError("job must be a JSON object")
    extra = set(job) - allowed
    if extra:
        raise InputError(f"unknown job fields: {sorted(extra)}")
    stock = job.get("stock")
    if not isinstance(stock, dict) or not stock:
        raise InputError("stock must map tooth counts to quantities")
    counts = {}
    for key, value in stock.items():
        if not isinstance(key, str) or not re.fullmatch(r"[1-9][0-9]*", key):
            raise InputError("stock keys must be canonical positive tooth counts")
        counts[int(key)] = natural(value, f"quantity for {key}")
    target = job.get("target")
    if type(target) not in (int, str) or not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]+)?|[0-9]+/[1-9][0-9]*)", str(target)):
        raise InputError("target must be a positive integer or a quoted decimal or fraction")
    ratio = Fraction(target)
    if ratio <= 0:
        raise InputError("target must be positive")
    low = natural(job.get("min_stages", 1), "min_stages")
    high = natural(job.get("max_stages", 3), "max_stages")
    if not low <= high <= 8:
        raise InputError("require 1 <= min_stages <= max_stages <= 8")
    direction = job.get("direction", "either")
    if direction not in ("either", "same", "opposite"):
        raise InputError("direction must be either, same or opposite")
    name = job.get("name", "Untitled stock")
    if not isinstance(name, str) or not name.strip():
        raise InputError("name must be nonempty text")
    return name, counts, ratio, low, high, direction


def selections(teeth, quantities, size, tick, start=0, prefix=(), product=1):
    """Yield sorted selections while their physical copies are held from stock."""
    tick()
    if not size:
        yield prefix, product
        return
    for i in range(start, len(teeth)):
        if quantities[i]:
            quantities[i] -= 1
            yield from selections(teeth, quantities, size - 1, tick, i,
                                  prefix + (teeth[i],), product * teeth[i])
            quantities[i] += 1


def witness(drivers, driven, ratio):
    pairs = [[a, b] for a, b in zip(drivers, driven)]
    used = Counter(drivers + driven)
    sign = (-1) ** len(pairs)
    return {"pairs": pairs, "used": {str(t): used[t] for t in sorted(used)},
            "reduction": str(ratio), "signed_output_per_input": str(sign / ratio)}


def stage_optimum(teeth, quantities, target, size, tick, keep):
    visited = 0
    best = None
    ties = {}
    for drivers, driver_product in selections(teeth, quantities, size, tick):
        for driven, driven_product in selections(teeth, quantities, size, tick):
            visited += 1
            # Compare absolute relative errors by integer cross multiplication.
            error_num = abs(driven_product * target.denominator - driver_product * target.numerator)
            error_den = driver_product * target.numerator
            compare = -1 if best is None else error_num * best.denominator - error_den * best.numerator
            if compare > 0:
                continue
            if compare < 0:
                best = Fraction(error_num, error_den)
                ties = {}
            ratio = Fraction(driven_product, driver_product)
            entry = ties.setdefault(ratio, {"count": 0, "examples": []})
            entry["count"] += 1
            if len(entry["examples"]) < keep:
                entry["examples"].append(witness(drivers, driven, ratio))
    return {"stages": size, "direction": "opposite" if size % 2 else "same",
            "allocations": visited, "relative_error": str(best),
            "best_ratios": {str(r): ties[r]["count"] for r in sorted(ties)},
            "witnesses": [w for r in sorted(ties) for w in ties[r]["examples"]]}


def solve(job, *, keep=2, budget=2_000_000):
    """Return per-depth optima and the nondominated error/stage frontier."""
    name, counts, target, low, high, direction = specification(job)
    natural(keep, "witness limit")
    natural(budget, "work budget")
    nodes = 0

    def tick():
        nonlocal nodes
        nodes += 1
        if nodes > budget:
            raise SearchLimit(f"search exceeds {budget} visits; increase --budget or reduce stages/stock")

    teeth = sorted(counts)
    quantities = [counts[t] for t in teeth]
    by_stage, frontier = [], []
    for size in range(low, min(high, sum(quantities) // 2) + 1):
        if direction != "either" and direction != ("opposite" if size % 2 else "same"):
            continue
        row = stage_optimum(teeth, quantities, target, size, tick, keep)
        row["pareto"] = not frontier or Fraction(row["relative_error"]) < Fraction(frontier[-1]["relative_error"])
        by_stage.append(row)
        if row["pareto"]:
            frontier.append(row)
    return {"schema": "ratio-foundry/1", "name": name, "stock": {str(t): counts[t] for t in teeth},
            "target": str(target), "min_stages": low, "max_stages": high, "direction": direction,
            "status": "exact" if frontier and frontier[-1]["relative_error"] == "0" else
                      "nearest" if frontier else "infeasible",
            "visits": nodes, "witness_limit_per_ratio": keep, "by_stage": by_stage, "frontier": frontier}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def write_csv(report, stream):
    fields = ["name", "target", "status", "stages", "direction", "pareto", "relative_error",
              "reduction", "signed_output_per_input", "matching_allocations", "pairs", "used"]
    writer = csv.DictWriter(stream, fields, lineterminator="\n")
    writer.writeheader()
    info = {k: report[k] for k in ("name", "target", "status")}
    if not report["by_stage"]:
        writer.writerow(info)
    for row in report["by_stage"]:
        detail = {k: row[k] for k in ("stages", "direction", "pareto", "relative_error")}
        for w in row["witnesses"]:
            writer.writerow({**info, **detail, **w, "matching_allocations": row["best_ratios"][w["reduction"]],
                             "pairs": json.dumps(w["pairs"]), "used": json.dumps(w["used"])})


def write_report(report, stream):
    print(f"{report['name']}  |  {report['status']}\n"
          f"Target |input speed/output speed| = {report['target']} ; direction = {report['direction']}\n"
          f"Stock (teeth x copies): " + ", ".join(f"{t}x{q}" for t, q in report["stock"].items()), file=stream)
    if not report["by_stage"]:
        print("No allowed stage count meets both the physical stock and output direction.", file=stream)
        return
    print("\nPareto choices (fewer external meshes, lower relative error)", file=stream)
    for row in report["frontier"]:
        print(f"{row['stages']} stage(s)  |  {row['direction']} output  |  relative error {row['relative_error']}",
              file=stream)
        for ratio, count in row["best_ratios"].items():
            print(f"  reduction {ratio}  ({count} optimal allocation(s))", file=stream)
            for w in row["witnesses"]:
                if w["reduction"] == ratio:
                    path = " / ".join(f"{a}->{b}" for a, b in w["pairs"])
                    print(f"    driver->driven: {path}   signed output/input = {w['signed_output_per_input']}",
                          file=stream)
    allocations = sum(row["allocations"] for row in report["by_stage"])
    print(f"\n{allocations} feasible allocations across {len(report['by_stage'])} eligible stage count(s).",
          file=stream)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", help="JSON job file, or - for stdin")
    parser.add_argument("--format", choices=["report", "json", "csv"], default="report")
    parser.add_argument("--keep", type=int, default=2, help="show up to N allocations per tied best ratio")
    parser.add_argument("--budget", type=int, default=2_000_000, help="maximum search visits")
    args = parser.parse_args(argv)
    try:
        raw = sys.stdin.read() if args.job == "-" else Path(args.job).read_text(encoding="utf-8")
        result = solve(json.loads(raw, object_pairs_hook=unique_keys), keep=args.keep, budget=args.budget)
        if args.format == "json":
            print(json.dumps(result, indent=2, ensure_ascii=False))
        elif args.format == "csv":
            write_csv(result, sys.stdout)
        else:
            write_report(result, sys.stdout)
    except SearchLimit as err:
        print(f"search interrupted: {err}", file=sys.stderr)
        return 3
    except (ValueError, OSError) as err:
        print(f"input error: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
