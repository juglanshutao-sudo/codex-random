"""复跑实验组并写出完全由明示参数生成的原始表。"""
import argparse
import csv
import json
from collections import Counter
from itertools import product
from pathlib import Path

from ledger import CASES, Pool, dispatch, lattice, run


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, default=str, indent=2) + "\n", encoding="utf-8")


def grid():
    rows, stats = [], Counter()
    for ax, ay, bx, by in product(range(1, 9), repeat=4):
        pool = Pool((8, 8), (ax, ay), (bx, by))
        ref = lattice(pool)
        ab, _ = dispatch(pool)
        ba, _ = dispatch(pool, tie="BA")
        best = pool.describe(ref["fair"][0])
        observed = pool.describe(ab)
        sorted_gap = [x - y for x, y in zip(best["sorted"], observed["sorted"])]
        stats["cases"] += 1
        stats["min_below_optimum"] += sorted_gap[0] > 0
        stats["second_below_at_equal_min"] += sorted_gap[0] == 0 and sorted_gap[1] > 0
        stats["tie_changes_allocation"] += ab != ba
        stats["tie_changes_score"] += observed["sorted"] != pool.describe(ba)["sorted"]
        stats["integer_can_admit_both"] += best["sorted"][0] > 0
        stats["greedy_below_max_jobs"] += sum(ab) < sum(ref["volume"][0])
        rows.append(dict(a_cpu=ax, a_memory=ay, b_cpu=bx, b_memory=by, feasible=ref["feasible"],
                         ab_a=ab[0], ab_b=ab[1], ba_a=ba[0], ba_b=ba[1],
                         fair_a=ref["fair"][0][0], fair_b=ref["fair"][0][1],
                         fair_ties=len(ref["fair"]), max_jobs=sum(ref["volume"][0]),
                         min_share_gap=sorted_gap[0], second_gap_at_equal_min=sorted_gap[1] if sorted_gap[0]==0 else ""))
    return rows, stats


def experiment(out):
    out.mkdir(parents=True, exist_ok=True)
    cases = {case: {order: run(Pool(*settings), order, trace=True) for order in ("AB", "BA")}
             for case, settings in CASES.items()}
    write_json(out / "cases.json", cases)
    grains = []
    for k in (1, 2, 3, 4, 6, 8, 12, 16, 24):
        report = run(Pool(*CASES["coarse"], split=k))
        for policy, result in report["policies"].items():
            grains.append(dict(split=k, policy=policy, a=result["counts"][0], b=result["counts"][1],
                               min_share=result["sorted"][0], upper_share=result["sorted"][1],
                               equivalent_work=result["equiv"], cpu_left=result["remaining"][0],
                               memory_left=result["remaining"][1]))
    write_csv(out / "granularity.csv", grains)
    raw, stats = grid()
    write_csv(out / "grid.csv", raw)
    write_json(out / "grid-summary.json", dict(stats))
    print(json.dumps(dict(stats), ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence/v1"))
    experiment(parser.parse_args().out)
