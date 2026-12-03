"""Compare a charged NEH-style insertion construction to the two V1 starts."""
import argparse
import gzip
import io
import itertools
import json
from pathlib import Path
from statistics import mean

from experiment import LEVELS, SEEDS, instance
from sensitivity import MOVE_SEEDS, csv_rows, grouped
from tandem import Shop, exact, improve, integer, move_stream, starts


def construct(shop):
    priority = sorted(shop.jobs, key=lambda j: (-sum(shop.jobs[j][1:]), j))
    order = ()
    steps = []
    for job in priority:
        candidates = []
        for pos in range(len(order) + 1):
            proposal = order[:pos] + (job,) + order[pos:]
            candidates.append((shop.evaluate(proposal), proposal))
        score, order = min(candidates)
        steps.append({"inserted": job, "order": list(order), "makespan": score,
                      "objective_calls": len(candidates), "job_visits": len(order) * len(candidates)})
    return {"order": list(order), "makespan": score, "steps": steps,
            "calls": sum(s["objective_calls"] for s in steps),
            "job_visits": sum(s["job_visits"] for s in steps)}


def finish(shop, built, budget, seed):
    integer(budget, "budget", built["calls"], 100000)
    order = built["order"][:]
    score = built["makespan"]
    n = len(order)
    moves = 0
    for i, j in itertools.islice(move_stream(n, seed), budget - built["calls"]):
        test = order[:]
        test.insert(j, test.pop(i))
        cost = shop.evaluate(test)
        moves += 1
        if cost < score:
            order, score = test, cost
    return {"end": order, "end_makespan": score, "calls": built["calls"] + moves,
            "full_length_calls": n + moves, "job_visits": built["job_visits"] + n * moves}


def compare_three(shop, built, budget, move_seed):
    insertion = finish(shop, built, budget, move_seed)
    runs = {}
    for name, sequence in starts(shop).items():
        arm = improve(shop, sequence, budget, move_seed)
        runs[name] = {"end": arm["end"], "end_makespan": arm["end_makespan"], "calls": arm["calls"],
                      "full_length_calls": arm["calls"], "job_visits": len(sequence) * arm["calls"]}
    runs["insertion"] = insertion
    return runs


def observe(out):
    rows = []
    for seed in SEEDS:
        spec = instance(seed)
        for level in LEVELS:
            shop = Shop(spec, level)
            opt = exact(shop)["makespan"]
            built = construct(shop)
            for move_seed in MOVE_SEEDS:
                for budget in (24, 72):
                    arms = compare_three(shop, built, budget, move_seed)
                    row = {"shop_seed": seed, "scale": level, "move_seed": move_seed,
                           "budget": budget, "opt": opt, "insertion_start": built["makespan"]}
                    for name, arm in arms.items():
                        for key in ("end_makespan", "calls", "full_length_calls", "job_visits"):
                            row[f"{name}_{key}"] = arm[key]
                    rows.append(row)
    results = []
    for (level, budget), members in sorted(grouped(rows, ["scale", "budget"]).items()):
        shops = list(grouped(members, ["shop_seed"]).values())
        record = {"scale": level, "budget": budget, "shops": len(shops), "move_seeds": len(MOVE_SEEDS)}
        for name in ("johnson", "family", "insertion"):
            record[name + "_mean_gap_pct"] = mean(
                mean(100 * (r[name + "_end_makespan"] - r["opt"]) / r["opt"] for r in group)
                for group in shops)
        for rival in ("johnson", "family"):
            # All moves within a shop have the same optimum, so compare integer sums.
            diff = [sum(r["insertion_end_makespan"] - r[rival + "_end_makespan"] for r in group)
                    for group in shops]
            record["insertion_vs_" + rival] = {"wins": sum(x < 0 for x in diff),
                                               "ties": diff.count(0),
                                               "losses": sum(x > 0 for x in diff)}
        results.append(record)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "charged.csv.gz").open("wb") as f:
        with gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as g:
            with io.TextIOWrapper(g, encoding="utf8", newline="") as stream:
                csv_rows(stream, rows)
    (out / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="mode", required=True)
    batch = subs.add_parser("experiment", help="replay the supplementary three-arm comparison")
    batch.add_argument("out", type=Path)
    case = subs.add_parser("case", help="inspect all insertion stages for one shop")
    case.add_argument("file", type=Path)
    case.add_argument("--budget", type=int, default=24)
    case.add_argument("--scale", type=int, default=1)
    case.add_argument("--seed", type=int, default=47)
    args = parser.parse_args()
    try:
        if args.mode == "experiment":
            observe(args.out)
        else:
            shop = Shop(json.loads(args.file.read_text(encoding="utf8")), args.scale)
            n = len(shop.jobs)
            integer(args.budget, "budget", n * (n + 1) // 2, 100000)
            built = construct(shop)
            case_report = {"scale": args.scale, "budget": args.budget, "seed": args.seed,
                           "construction": built, "arms": compare_three(shop, built, args.budget, args.seed),
                           "exact": exact(shop)}
            print(json.dumps(case_report, indent=2, ensure_ascii=False))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"construction: {exc}\n")


if __name__ == "__main__":
    main()
