"""Compare one heap or reproduce the registered suite. Python 3.10+."""
import argparse
import csv
import json
import random
import string
from pathlib import Path
from statistics import mean

from compact import compare, greedy, replay, shape
from followup import ablation, frontier, archived_frontiers

ARCHIVE = Path(__file__).parent / "evidence/v1/layouts.json"


def generate(seed, capacity, pin_start, pin_size):
    rng = random.Random(seed)
    alphabet = iter(string.ascii_lowercase)
    memory = []
    for side, region in enumerate((pin_start, capacity - pin_start - pin_size)):
        if side == 1:
            memory.extend("P" * pin_size)
        remaining = region
        while remaining:
            gap = min(rng.randint(0, 2), remaining)
            memory.extend("." * gap)
            remaining -= gap
            if remaining:
                size = min(rng.randint(1, 3), remaining)
                memory.extend(next(alphabet) * size)
                remaining -= size
    return "".join(memory)


def cases():
    for seed in range(32):
        layout = generate(seed, 24, 11, 2)
        for budget in (4, 8):
            yield dict(family="primary", case=str(seed), layout=layout, pins="P", budget=budget)
    for seed in range(100, 116):
        yield dict(family="oracle", case=str(seed), layout=generate(seed, 10, 5, 1),
                   pins="P", budget=3)
    for case, layout, pins, budget in [
        ("zero-budget", ".aP.", "P", 0),
        ("all-pinned", ".aa.bb.", "ab", 3),
        ("full", "aaPbb", "P", 2),
        ("contiguous", "abP....", "P", 3),
        ("crossing", ".aP.", "P", 1),
        ("empty", "......", "", 4),
        ("overlap", ".aaaPbb", "P", 3),
    ]:
        yield dict(family="control", case=case, layout=layout, pins=pins, budget=budget)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def study(out):
    out.mkdir(parents=True, exist_ok=True)
    inputs = list(cases())
    rows = []
    with (out / "moves.jsonl").open("w", encoding="utf-8", newline="\n") as plans:
        for case in inputs:
            result = compare(case["layout"], case["pins"], case["budget"], case["family"] != "primary")
            plans.write(json.dumps({**case, "result": result}, separators=(",", ":")) + "\n")
            row = {**case, "initial_largest": shape(case["layout"])[0], "free": case["layout"].count(".")}
            for name in ("stable", "greedy", "exact"):
                for field in ("largest", "copied"):
                    row[f"{name}_{field}"] = result.get(name, {}).get(field, "")
            row["difference"] = row["greedy_largest"] - row["stable_largest"]
            rows.append(row)
    write_json(out / "layouts.json", inputs)
    with (out / "cases.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    primary = [r for r in rows if r["family"] == "primary"]
    summaries = {}
    for key, selection in [("all", primary)] + [
        (str(b), [r for r in primary if r["budget"] == b]) for b in (4, 8)
    ]:
        deltas = [r["difference"] for r in selection]
        summaries[key] = {
            "cases": len(selection), "mean_gain": mean(deltas),
            "greedy_wins": sum(d > 0 for d in deltas), "ties": deltas.count(0),
            "stable_wins": sum(d < 0 for d in deltas),
            "mean_copied": {p: mean(r[f"{p}_copied"] for r in selection) for p in ("stable", "greedy")},
        }
    small = [r for r in rows if r["family"] == "oracle"]
    summary = {
        "hypothesis": "supported within registered scope" if summaries["all"]["mean_gain"] >= 1 else "refuted",
        "primary": summaries,
        "small_exact": {
            "cases": len(small),
            **{p: {"optimal_hole": sum(r[f"{p}_largest"] == r["exact_largest"] for r in small),
                   "also_least_copy": sum((r[f"{p}_largest"], r[f"{p}_copied"]) ==
                                          (r["exact_largest"], r["exact_copied"]) for r in small)}
               for p in ("stable", "greedy")},
        },
    }
    write_json(out / "summary.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("inspect", help="show both move lists, pin-invariant layouts and copy costs")
    one.add_argument("layout", help="dot is free; each contiguous alphanumeric run is one handle")
    one.add_argument("--pins", default="", help="handles which cannot move")
    one.add_argument("--budget", type=int, required=True)
    one.add_argument("--exact", action="store_true", help="enumerate reachable states for a small heap")
    one.add_argument("--regions", action="store_true", help="also inspect the pin-region-restricted greedy plan")
    suite = sub.add_parser("study", help="regenerate all registered data")
    suite.add_argument("--out", required=True, type=Path)
    post = sub.add_parser("ablation", help="compare matched greedy policies on the frozen input archive")
    post.add_argument("--out", required=True, type=Path)
    front = sub.add_parser("frontier", help="enumerate optimal regional and unrestricted plans at each budget")
    front.add_argument("layout", help="small heap as in inspect")
    front.add_argument("--pins", default="")
    front.add_argument("--budget", type=int, required=True, help="largest budget to explore (0..6)")
    fixed = sub.add_parser("frontiers", help="export exact policy frontiers for all 16 frozen small heaps")
    fixed.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "study":
            output = study(args.out)
        elif args.command == "ablation":
            output = ablation(ARCHIVE, args.out)
        elif args.command == "frontiers":
            output = archived_frontiers(ARCHIVE, args.out)
        elif args.command == "frontier":
            output = frontier(args.layout, args.pins, args.budget)
        else:
            output = compare(args.layout, args.pins, args.budget, args.exact)
            if args.regions:
                moves = greedy(args.layout, args.pins, args.budget, region_only=True)
                output["regional"] = replay(args.layout, args.pins, args.budget, moves)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
