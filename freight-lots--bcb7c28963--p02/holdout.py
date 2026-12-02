"""Replay alternative first dispatches on held-out networks, with an exact lower bound."""
import argparse
import csv
from pathlib import Path
from experiment import network
from freight import solve


def compare(output):
    rows = []
    for seed in [*range(512, 544), 740]:
        for donors in (2, 3):
            for multiplier in (0, 3):
                case = network(seed, donors)
                case["routes"] = [[i, j, cap, fee*multiplier, unit]
                                  for i, j, cap, fee, unit in case["routes"]]
                results = {p: solve(case, p) for p in ("unit", "batch", "multistart", "exact")}
                totals = {p: result["total"] for p, result in results.items()}
                if not totals["exact"] <= totals["multistart"] <= totals["batch"]:
                    raise AssertionError(f"invalid bounds for {seed}, {donors}, {multiplier}")
                rows.append(dict(seed=seed, donors=donors, fee_multiplier=multiplier,
                                 **totals, batch_fill=results["batch"]["fill_rate"],
                                 multistart_fill=results["multistart"]["fill_rate"]))
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    rows = compare(parser.parse_args().output)
    held = [r for r in rows if r["seed"] != 740]
    print(len(held), "held-out networks,", sum(r["multistart"] < r["batch"] for r in held),
          "improvements,", sum(r["multistart"] == r["exact"] for r in held), "optimal.")
    print("Aggregate gaps before/after:",
          sum(r["batch"] - r["exact"] for r in held),
          sum(r["multistart"] - r["exact"] for r in held))
    print("Reviewer case:", next(r for r in rows if (r["seed"],r["donors"],r["fee_multiplier"]) == (740,3,3)))
