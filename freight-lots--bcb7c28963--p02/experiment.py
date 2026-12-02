"""Rebuild paired synthetic order-cutoff experiments without network or extra packages."""
import argparse
import csv
import io
import json
import math
import random
from collections import defaultdict
from pathlib import Path

from freight import POLICIES, solve

ROOT = Path(__file__).resolve().parent
FEES = {"zero": 0, "low": 1, "high": 3}


def network(seed, donors):
    rng = random.Random(seed * 13 + donors)
    return dict(supply=[rng.randint(1, 5) for _ in range(donors)],
                demand=[rng.randint(1, 5) for _ in range(3)],
                penalty=[rng.randint(6, 12) for _ in range(3)],
                routes=[[i, j, rng.randint(1, 5), rng.randint(2, 6), rng.randint(1, 5)]
                        for i in range(donors) for j in range(3) if rng.random() < .78])


def cases():
    for seed in range(32):
        for donors in (2, 3):
            base = network(seed, donors)
            for fee, factor in FEES.items():
                routes = [[i, j, cap, fixed * factor, unit] for i, j, cap, fixed, unit in base["routes"]]
                yield f"s{seed:02d}-d{donors}-{fee}", seed, donors, fee, dict(base, routes=routes)


def paired_summary(seed_pairs):
    """Resample seed clusters, keeping both network sizes and policy runs paired."""
    def reduction(pairs):
        baseline, candidate = map(sum, zip(*pairs))
        return 100 * (baseline - candidate) / baseline

    rng = random.Random(72026)
    draws = sorted(reduction(rng.choices(seed_pairs, k=len(seed_pairs))) for _ in range(4000))
    return reduction(seed_pairs), draws[math.ceil(.025 * len(draws)) - 1], draws[math.ceil(.975 * len(draws)) - 1]


def dumps(record):
    return json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def build():
    raw, plans, rows = [], [], []
    clusters = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for key, seed, donors, fee, instance in cases():
        raw.append(dumps(dict(id=key, case=instance)))
        outputs = {policy: solve(instance, policy) for policy in POLICIES}
        optimal = outputs["exact"]["total"]
        for policy, plan in outputs.items():
            plans.append(dumps(dict(id=key, policy=policy, plan=plan)))
            gap = plan["total"] - optimal
            if gap < 0:
                raise AssertionError(f"oracle dominated by {policy} on {key}")
            rows.append(dict(id=key, seed=seed, donors=donors, fee=fee, policy=policy,
                             total=plan["total"], optimal=optimal, gap=gap,
                             gap_pct=round(100 * gap / optimal, 4) if optimal else "",
                             fixed=plan["fixed"], variable=plan["variable"], shortage=plan["shortage"],
                             fill_rate=round(plan["fill_rate"], 6), open_routes=len(plan["shipments"])))
        pair = clusters[fee][seed]
        pair[0] += outputs["unit"]["total"]
        pair[1] += outputs["batch"]["total"]

    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    report = {}
    for fee in FEES:
        estimate, lower, upper = paired_summary(list(clusters[fee].values()))
        policies = {}
        for policy in POLICIES:
            subset = [r for r in rows if r["fee"] == fee and r["policy"] == policy]
            policies[policy] = dict(total=sum(r["total"] for r in subset),
                                    mean_gap=sum(r["gap"] for r in subset) / len(subset),
                                    no_ship=sum(r["open_routes"] == 0 for r in subset),
                                    optimal_hits=sum(r["gap"] == 0 for r in subset))
        report[fee] = dict(percent_savings=estimate, paired_ci95=[lower, upper], policies=policies)
    worst = max((r for r in rows if r["policy"] == "batch"), key=lambda r: r["gap"])
    results = dict(by_fee=report, high_minus_zero_pp=report["high"]["percent_savings"] - report["zero"]["percent_savings"],
                   high_fee_hypothesis_met=report["high"]["percent_savings"] >= 5 and report["high"]["paired_ci95"][0] > 0,
                   worst_batch_absolute_gap=worst, cases=len(raw), policy_runs=len(rows))
    return {"instances.jsonl": "\n".join(raw) + "\n", "plans.jsonl": "\n".join(plans) + "\n",
            "runs.csv": stream.getvalue(), "summary.json": json.dumps(results, indent=2) + "\n"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "evidence")
    parser.add_argument("--check", action="store_true", help="rebuild in memory and compare with stored evidence")
    args = parser.parse_args()
    files = build()
    if args.check:
        for name, content in files.items():
            if (args.out / name).read_bytes() != content.encode():
                parser.exit(1, f"evidence mismatch: {name}\n")
        print(f"Verified {len(files)} deterministic files, 192 cases, 768 policy runs.")
    else:
        args.out.mkdir(exist_ok=True, parents=True)
        for name, content in files.items():
            (args.out / name).write_bytes(content.encode())
        print(files["summary.json"])


if __name__ == "__main__":
    main()
