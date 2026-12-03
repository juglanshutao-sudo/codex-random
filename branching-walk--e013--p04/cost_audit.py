"""Independent reconstruction of actual queries, allocation and efficiency from raw trials."""
import argparse
from collections import defaultdict
import csv
from fractions import Fraction
import gzip
from itertools import groupby
import json
import math
from pathlib import Path
import statistics


def require(condition, description):
    if not condition:
        raise ValueError(description)


def queries(method, steps, outcome):
    rounds = steps + (outcome != "success")
    if method == "blind":
        return rounds
    if method == "growth":
        return 4*rounds
    return 3*rounds + (rounds > 0)


def sample_variance(count, weights, squares):
    return Fraction(count*squares-weights*weights, count*(count-1))


def cost_audit(folder):
    report = json.loads((folder/"cost-results.json").read_text())
    require((report["seed"], report["pilot"], report["query_target"], report["confirmation_blocks"]) ==
            (64012026, 4096, 40000, 24), "protocol parameters")
    with (folder/"cost-blocks.csv").open() as f:
        blocks = list(csv.DictReader(f))
    with (Path(__file__).parent/"data/square.csv").open() as f:
        counts = {int(r["n"]): int(r["count"]) for r in csv.DictReader(f)}
    expected = [(stage, n, m, i) for n in (3, 14, 24) for m in ("blind", "growth", "skip_back")
                for stage in ("pilot", "confirm") for i in range(1 if stage == "pilot" else 24)]
    group_key = lambda r: (r["stage"], int(r["n"]), r["method"], int(r["block"]))
    pilots, allocations, confirm = {}, {}, defaultdict(list)
    total_attempts = total_queries = 0
    with gzip.open(folder/"cost-attempts.csv.gz", "rt") as f:
        for (key, group), block, target in zip(groupby(csv.DictReader(f), group_key), blocks, expected, strict=True):
            require(key == target == group_key(block), f"unexpected block {key}")
            stage, n, method, i = key
            count = weight_sum = square_sum = checks = 0
            for r in group:
                step, outcome, weight = int(r["accepted_steps"]), r["outcome"], int(r["weight"])
                require(int(r["trial"]) == count, f"missing trial {key}")
                expected_queries = queries(method, step, outcome)
                require(int(r["queries"]) == expected_queries, f"queries mismatch {key}, trial {count}")
                if outcome == "success":
                    require(step == n and 0 < weight <= 4*3**(n-1), f"bad success {key}")
                else:
                    require(0 <= step < n and weight == 0 and
                            outcome == ("collision" if method == "blind" else "trap"), f"bad failure {key}")
                count += 1
                weight_sum += weight
                square_sum += weight**2
                checks += expected_queries
            moments = (count, weight_sum, square_sum, checks)
            require(tuple(int(block[k]) for k in ("attempts", "total", "squares", "queries")) == moments,
                    f"block moments {key}")
            total_attempts += count
            total_queries += checks
            if stage == "pilot":
                require(count == 4096, f"pilot count {key}")
                pilots[n, method] = Fraction(checks, count)
                allocations[n, method] = 40000*count//checks
            else:
                require(count == allocations[n, method], f"fixed allocation {key}")
                confirm[n, method].append(moments)
    require(len(report["results"]) == len(confirm), "summary length")
    blind_coeff = {}
    for row, ((n, method), groups) in zip(report["results"], confirm.items(), strict=True):
        require((row["n"], row["method"]) == (n, method), "summary index")
        count, total, squares, checks = map(sum, zip(*groups))
        truth = counts[n]
        relvar = sample_variance(count, total, squares)/truth**2
        cost = Fraction(checks, count)
        k = relvar*cost
        if method == "blind":
            blind_coeff[n] = k
        block_cost = Fraction(checks, 24)
        budget_error = block_cost/40000-1
        derived = dict(pilot_mean=pilots[n, method], fixed_attempts=allocations[n, method],
                       mean_queries=cost, mean_block_cost=block_cost, budget_error=budget_error,
                       signed_error=Fraction(total, count*truth)-1, relative_variance=relvar,
                       coefficient=k, budget_matches=abs(budget_error) <= Fraction(5, 100),
                       cost_change=k/blind_coeff[n]-1 if blind_coeff[n] else None,
                       block_relative_variance=statistics.variance(Fraction(b[1], b[0]*truth) for b in groups))
        for field, value in derived.items():
            observed = row[field]
            ok = observed is None if value is None else math.isclose(observed, float(value),
                                                                     rel_tol=1e-11, abs_tol=1e-12)
            require(ok, f"{field} n={n} {method}: stored={observed} calculated={value}")
    print(f"{total_attempts:,} attempts; {total_queries:,} instrumented queries reconstructed exactly; "
          f"{len(blocks)} pilot/confirmation blocks, allocations and all summary fields OK")


def legacy(path):
    accumulated = defaultdict(lambda: [0, 0, 0, 0])
    with gzip.open(path, "rt") as f:
        for row in csv.DictReader(f):
            n, m, w = int(row["n"]), row["method"], int(row["weight"])
            acc = accumulated[n, m]
            acc[0] += 1
            acc[1] += w
            acc[2] += w*w
            acc[3] += queries(m, int(row["accepted_steps"]), row["outcome"])
    print("n  mean blind / growth queries  growth K vs blind")
    for n in (3, 4, 8, 14, 24):
        a, b = (accumulated[n, m] for m in ("blind", "growth"))
        ca, cb = a[3]/a[0], b[3]/b[0]
        va, vb = float(sample_variance(*a[:3])), float(sample_variance(*b[:3]))
        delta = format(vb*cb/(va*ca)-1, "+.3%") if va else "undefined"
        print(f"{n:2} {ca:10.4f} / {cb:8.4f} {delta}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--legacy", action="store_true", help="reconstruct V1 work units")
    args = parser.parse_args()
    if args.legacy:
        legacy(args.folder/"attempts.csv.gz")
    else:
        cost_audit(args.folder)
