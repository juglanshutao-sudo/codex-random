"""Exact synthesis of ideal external compound trains from finite stock."""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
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


def exact_number(value, label, allow_zero=False):
    if type(value) not in (int, str) or not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]+)?|[0-9]+/[1-9][0-9]*)", str(value)):
        raise InputError(f"{label} must be an unsigned integer or a quoted decimal or fraction")
    ratio = Fraction(value)
    if ratio == 0 and not allow_zero:
        raise InputError(f"{label} must be positive")
    return ratio


def specification(job):
    allowed = {"name", "stock", "target", "min_stages", "max_stages", "direction", "tolerance"}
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
    ratio = exact_number(job.get("target"), "target")
    tolerance = exact_number(job["tolerance"], "tolerance", allow_zero=True) if "tolerance" in job else None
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
    return name, counts, ratio, low, high, direction, tolerance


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


def allocation_counts(quantities, maximum, tick):
    """Coefficient of x^s y^s in Π Σ_{i+j<=q} x^i y^j for each s."""
    counts = {(0, 0): 1}
    for quantity in quantities:
        updated = defaultdict(int)
        for (drivers, driven), ways in counts.items():
            for add_a in range(min(quantity, maximum - drivers) + 1):
                for add_b in range(min(quantity - add_a, maximum - driven) + 1):
                    tick()
                    updated[drivers + add_a, driven + add_b] += ways
        counts = updated
    return {s: counts.get((s, s), 0) for s in range(1, maximum + 1)}


def stage_optimum(teeth, quantities, target, size, tick, keep, allocations):
    # One list serves both sides of the mesh. Each product bucket is in
    # lexicographic wheel order, preserving deterministic tie representatives.
    positions = {t: i for i, t in enumerate(teeth)}
    catalog = []
    by_product = defaultdict(list)
    for wheels, product in selections(teeth, quantities, size, tick):
        usage = [(positions[t], q) for t, q in Counter(wheels).items()]
        entry = (wheels, usage)
        catalog.append((product, entry))
        by_product[product].append(entry)
    products = sorted(by_product)
    best = None
    ties = {}
    for driver_product, (drivers, driver_usage) in catalog:
        for i, used in driver_usage:
            quantities[i] -= used
        # With a fixed denominator, error grows monotonically on either
        # side of target * driver_product. Integer ceil keeps bisect exact.
        ideal = target.numerator * driver_product
        split = bisect_left(products, (ideal + target.denominator - 1) // target.denominator)
        for indices in (range(split, len(products)), range(split - 1, -1, -1)):
            for index in indices:
                tick()
                driven_product = products[index]
                error_num = abs(driven_product * target.denominator - ideal)
                compare = -1 if best is None else error_num * best.denominator - ideal * best.numerator
                if compare > 0:
                    break
                for driven, driven_usage in by_product[driven_product]:
                    tick()
                    if any(quantities[i] < used for i, used in driven_usage):
                        continue
                    if compare < 0:
                        best = Fraction(error_num, ideal)
                        ties = {}
                        compare = 0
                    ratio = Fraction(driven_product, driver_product)
                    group = ties.setdefault(ratio, {"count": 0, "examples": []})
                    group["count"] += 1
                    if len(group["examples"]) < keep:
                        group["examples"].append(witness(drivers, driven, ratio))
        for i, used in driver_usage:
            quantities[i] += used
    return {"stages": size, "direction": "opposite" if size % 2 else "same",
            "allocations": allocations, "relative_error": str(best),
            "best_ratios": {str(r): ties[r]["count"] for r in sorted(ties)},
            "witnesses": [w for r in sorted(ties) for w in ties[r]["examples"]]}


def solve(job, *, keep=2, budget=2_000_000):
    """Return per-depth optima and the nondominated error/stage frontier."""
    name, counts, target, low, high, direction, tolerance = specification(job)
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
    eligible = [s for s in range(low, min(high, sum(quantities) // 2) + 1)
                if direction == "either" or direction == ("opposite" if s % 2 else "same")]
    counts_by_stage = allocation_counts(quantities, max(eligible), tick) if eligible else {}
    for size in eligible:
        row = stage_optimum(teeth, quantities, target, size, tick, keep, counts_by_stage[size])
        row["pareto"] = not frontier or Fraction(row["relative_error"]) < Fraction(frontier[-1]["relative_error"])
        by_stage.append(row)
        if row["pareto"]:
            frontier.append(row)
    report = {"schema": "ratio-foundry/1", "name": name, "stock": {str(t): counts[t] for t in teeth},
            "target": str(target), "min_stages": low, "max_stages": high, "direction": direction,
            "status": "exact" if frontier and frontier[-1]["relative_error"] == "0" else
                      "nearest" if frontier else "infeasible",
            "visits": nodes, "witness_limit_per_ratio": keep, "by_stage": by_stage, "frontier": frontier}
    if tolerance is not None:
        report["tolerance"] = str(tolerance)
        report["first_acceptable_stages"] = next(
            (r["stages"] for r in frontier if Fraction(r["relative_error"]) <= tolerance), None)
    return report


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
    if "tolerance" in report:
        fields += ["tolerance", "first_acceptable_stages", "within_tolerance"]
    writer = csv.DictWriter(stream, fields, lineterminator="\n")
    writer.writeheader()
    info = {k: report[k] for k in ("name", "target", "status")}
    if "tolerance" in report:
        info.update(tolerance=report["tolerance"], first_acceptable_stages=report["first_acceptable_stages"])
    if not report["by_stage"]:
        writer.writerow(info)
    for row in report["by_stage"]:
        detail = {k: row[k] for k in ("stages", "direction", "pareto", "relative_error")}
        if "tolerance" in report:
            detail["within_tolerance"] = Fraction(row["relative_error"]) <= Fraction(report["tolerance"])
        for w in row["witnesses"]:
            writer.writerow({**info, **detail, **w, "matching_allocations": row["best_ratios"][w["reduction"]],
                             "pairs": json.dumps(w["pairs"]), "used": json.dumps(w["used"])})


def write_report(report, stream):
    print(f"{report['name']}  |  {report['status']}\n"
          f"Target |input speed/output speed| = {report['target']} ; direction = {report['direction']}\n"
          f"Stock (teeth x copies): " + ", ".join(f"{t}x{q}" for t, q in report["stock"].items()), file=stream)
    if "tolerance" in report:
        first = report["first_acceptable_stages"]
        choice = f"first met at {first} stage(s)" if first is not None else "no eligible train meets it"
        print(f"Relative error limit {report['tolerance']}: {choice}.", file=stream)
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
