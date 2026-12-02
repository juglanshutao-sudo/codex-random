"""Reproduce all preregistered tests and write exact raw data."""
import argparse
import csv
import itertools
import json
from fractions import Fraction as Q
from pathlib import Path
from random import Random

from ledger import audit, integral, operator, transfer, variance, widths

METHODS = ("overlap", "centers")


def partition(n, distortion=0, seed=0):
    rng = Random(seed)
    interior = [Q(100 * j + rng.randint(-distortion, distortion), 100 * n) for j in range(1, n)]
    return (Q(0), *interior, Q(1))


def cell_means(edges, field):
    def primitive(x):
        if field == "quadratic":
            return x ** 3 / 3
        return min(max(x - Q(1, 4), 0), Q(1, 2))
    return tuple((primitive(b) - primitive(a)) / (b - a) for a, b in zip(edges, edges[1:]))


def cumulative(source, values, x):
    """Oracle: evaluate total piecewise-constant mass to the left of x."""
    return sum(q * min(max(x - a, 0), b - a) for a, b, q in zip(source, source[1:], values))


def store_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def sweep(failures):
    records = []
    for n in (4, 8, 16, 32):
        source = partition(n)
        for m, distortion in itertools.product((n-1, n, n+1), (0, 20, 45)):
            for seed in ((7, 29, 101) if distortion else (7,)):
                target = partition(m, distortion, seed)
                hs, ht = widths(source), widths(target)
                for field in ("quadratic", "box"):
                    u, truth = cell_means(source, field), cell_means(target, field)
                    prefix = [cumulative(source, u, x) for x in target]
                    oracle = tuple((b-a)/h for a, b, h in zip(prefix, prefix[1:], ht))
                    for method in METHODS:
                        result = audit(source, target, u, method)
                        y = result["target_averages"]
                        case = dict(n=n, m=m, distortion_percent=distortion, seed=seed, field=field, method=method)
                        local_ok = all(
                            min(u[i] for i, w in row) <= v <= max(u[i] for i, w in row)
                            for row, v in zip(result["weights"], y)
                        )
                        if not local_ok or any(sum(w for i, w in row) != 1 for row in result["weights"]):
                            failures.append(dict(case, issue="local_bounds_or_row_balance"))
                        if result["unit_box_max_abs_error"] != result["witness_signed_mass_error"]:
                            failures.append(dict(case, issue="witness"))
                        if method == "overlap" and (y != oracle or any(result["defect"])):
                            failures.append(dict(case, issue="overlap_oracle_or_column_balance"))
                        records.append(dict(case, source_mass=integral(hs,u), target_mass=result["target_mass"],
                                            mass_error=result["signed_mass_error"],
                                            weighted_l1=integral(ht, (abs(a-b) for a,b in zip(y,truth))),
                                            minimum=min(y), maximum=max(y),
                                            max_unit_box_error=result["unit_box_max_abs_error"]))
    return records


def exhaustive(failures):
    records = []
    for n in range(2, 8):
        source = partition(n)
        for m in (n-1, n, n+1):
            target = partition(m, 45, 19)
            for method in METHODS:
                rows = operator(source, target, method)
                hs, ht = widths(source), widths(target)
                errors = (abs(integral(ht, transfer(rows, v)) - integral(hs, v))
                          for v in itertools.product((0, 1), repeat=n))
                maximum = max(errors)
                r = audit(source, target, (0,)*n, method)
                record = dict(n=n, m=m, method=method, tested_fields=2**n, enumerated=maximum,
                              certificate=r["unit_box_max_abs_error"], witness_error=r["witness_signed_mass_error"])
                if maximum != record["certificate"] or maximum != record["witness_error"]:
                    failures.append(dict(record, issue="cube_enumeration"))
                records.append(record)
    return records


def round_trips(failures):
    a, b = partition(8), partition(9, 45, 29)
    records = []
    for method in METHODS:
        u = cell_means(a, "box")
        initial_mass = integral(widths(a), u)
        last_var = variance(widths(a), u)
        for half_step in range(25):
            grid = b if half_step % 2 else a
            h = widths(grid)
            mass, var = integral(h,u), variance(h,u)
            if method == "overlap" and (mass != initial_mass or var > last_var):
                failures.append(dict(method=method, half_step=half_step, issue="repeated_projection"))
            last_var = var
            records.append(dict(method=method, half_step=half_step, cells=len(h), mass=mass,
                                variance=var, peak=max(u), minimum=min(u)))
            if half_step < 24:
                u = transfer(operator(grid, a if half_step % 2 else b, method), u)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="output directory")
    dest = parser.parse_args().out
    dest.mkdir(parents=True, exist_ok=True)
    failures = []
    trials = sweep(failures)
    cube = exhaustive(failures)
    cycles = round_trips(failures)
    for name, records in (("trials",trials), ("cube",cube), ("cycles",cycles)):
        store_csv(dest / f"{name}.csv", records)
    report = {
        "protocol": "PROTOCOL.md", "trial_rows": len(trials), "cube_rows": len(cube),
        "enumerated_fields_with_method": sum(r["tested_fields"] for r in cube),
        "cycle_rows": len(cycles),
        "center_nonzero_mass_error_rows": sum(r["method"]=="centers" and r["mass_error"]!=0 for r in trials),
        "center_total_rows": sum(r["method"]=="centers" for r in trials),
        "overlap_end_variance": str(next(r["variance"] for r in cycles if r["half_step"]==24 and r["method"]=="overlap")),
        "failures": failures,
    }
    (dest / "summary.json").write_text(json.dumps(report, indent=2, default=str)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k != "overlap_end_variance"}, ensure_ascii=False))
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
