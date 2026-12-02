"""Reproduce the registered finite population; optional lossless per-case CSV."""
import argparse
from collections import Counter
import csv
from itertools import product
import json
from pathlib import Path

from freight import bounded_rows, northwest, plans, price, rectangles


BASE = tuple(tuple((i - j)**2 for j in range(3)) for i in range(3))


def matrix(cell, fee):
    return tuple(tuple(x + fee * (3*i+j == cell) for j, x in enumerate(row))
                 for i, row in enumerate(BASE))


def strata(mass):
    margins = list(bounded_rows(mass, (mass,) * 3))
    results = []
    for a, b in product(margins, repeat=2):
        nw = northwest(a, b)
        candidates = [(price(BASE, x), sum(x, ())) for x in plans(a, b)]
        results.append((a, b, all(a) and all(b), sum(nw, ()), price(BASE, nw), candidates))
    return results


FIELDS = ["mass", "row", "col", "fee", "stratum", "cases", "loss_cases",
          "loss_no_swap", "loss_above_one_swap", "gap_sum", "max_gap", "max_one_swap"]


def run(rows, cases=None):
    rows.writerow(FIELDS)
    if cases is not None:
        cases.writerow(["mass", "row", "col", "fee", "supply", "demand",
                        "feasible_tables", "nw_cost", "opt_cost", "gap", "best_one_swap"])
    totals, losses, all_gaps = Counter(), Counter(), Counter()
    mixed, violation_mats, unseen_monge_loss = set(), set(), 0
    sparse_checks = 0
    for mass in range(2, 9):
        data = strata(mass)
        for cell, fee in product(range(9), range(7)):
            costs = matrix(cell, fee)
            rect = list(rectangles(costs))
            positive = [(i*3+j, k*3+l, d) for i, k, j, l, d in rect if d > 0]
            if mass == 2:
                for i, k, j, l, delta in rect:
                    if k-i == l-j == 1 and delta > 0:
                        a = tuple(int(x in (i, k)) for x in range(3))
                        b = tuple(int(x in (j, l)) for x in range(3))
                        best = min(price(costs, t) for t in plans(a, b))
                        if price(costs, northwest(a, b)) - best != delta:
                            raise AssertionError("两单位见证失败")
                        sparse_checks += 1
            if positive:
                violation_mats.add((cell, fee))
            summary = {kind: Counter() for kind in ("all", "positive")}
            for a, b, strict, nw, nw_base, candidates in data:
                greedy = nw_base + fee * nw[cell]
                best = min(base + fee * t[cell] for base, t in candidates)
                gap = greedy - best
                one = max((min(nw[p], nw[q]) * d for p, q, d in positive), default=0)
                if not 0 <= one <= gap:
                    raise AssertionError("可行交换的节约超出最优差")
                if not positive and gap:
                    unseen_monge_loss += 1
                if cases is not None:
                    cases.writerow([mass, cell//3, cell%3, fee, '/'.join(map(str, a)),
                                    '/'.join(map(str, b)), len(candidates), greedy, best, gap, one])
                for kind in (("all", "positive") if strict else ("all",)):
                    stats = summary[kind]
                    stats["cases"] += 1
                    stats["loss_cases"] += gap > 0
                    stats["loss_no_swap"] += gap > 0 and one == 0
                    stats["loss_above_one_swap"] += gap > one
                    stats["gap_sum"] += gap
                    stats["max_gap"] = max(stats["max_gap"], gap)
                    stats["max_one_swap"] = max(stats["max_one_swap"], one)
                    totals[kind] += 1
                    losses[kind] += gap > 0
                all_gaps[gap] += 1
            for kind, stats in summary.items():
                rows.writerow([mass, cell//3, cell%3, fee, kind] + [stats[key] for key in FIELDS[5:]])
            s = summary["positive"]
            if 0 < s["loss_cases"] < s["cases"]:
                mixed.add((cell, fee))
    return {"family_settings": 63, "non_monge_settings": len(violation_mats),
            "settings_with_mixed_strict_outcomes_within_a_mass": len(mixed),
            "integer_masses": [2, 8], "cases": totals, "loss_cases": losses,
            "overall_gap_histogram": dict(sorted(all_gaps.items())),
            "monge_counterexamples": unseen_monge_loss, "sparse_witness_checks": sparse_checks}


def main():
    parser = argparse.ArgumentParser(description="枚举预登记情景，输出 CSV 和 JSON")
    parser.add_argument("out", type=Path, help="汇总输出目录")
    parser.add_argument("--cases", action="store_true", help="另写每个情景的原始结果 cases.csv")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = (args.out / "cases.csv").open("w", newline="") if args.cases else None
    try:
        with (args.out / "sweep.csv").open("w", newline="") as out:
            result = run(csv.writer(out), csv.writer(raw) if raw else None)
    finally:
        if raw:
            raw.close()
    (args.out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
