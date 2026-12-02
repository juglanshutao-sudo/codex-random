#!/usr/bin/env python3
"""Braess Court CLI and preregistered experiment. Run python lab.py --help."""
import argparse
import csv
import json
from pathlib import Path
import sys
from fractions import Fraction as F
from court import compare, read_network, unpack, rational

ROOT = Path(__file__).resolve().parent
DIAMOND = ROOT / "fixtures" / "diamond.json"


def update(doc, demand=None, cost=None):
    # Validate the original specification as well as the counterfactual.
    _, _, _, shortcut, _ = unpack(doc)
    if demand is not None:
        doc["demand"] = rational(demand, "demand")
    if cost is not None:
        value = rational(cost, "cost")
        if value < 0:
            raise ValueError("shortcut cost must be nonnegative")
        for edge in doc["edges"]:
            if edge["id"] == shortcut:
                edge["base"] = value
    return doc


def analytic_cross(demand, cost, factor):
    return min(demand, max(F(0), 2 * (1 - cost) / factor - demand))


def study():
    doc = read_network(DIAMOND)
    for i in range(1, 25):
        for j in range(13):
            d, c = F(i, 8), F(j, 8)
            data = compare(update(doc, d, c))
            row = dict(demand=d, shortcut_cost=c)
            for phase in ("before", "after"):
                for method in ("wardrop", "optimal"):
                    sol = data[phase][method]
                    row[f"{phase}_{method}_mean"] = sol["mean_time"]
                    if sol["flow_residual"] or sol["complementarity_gap"]:
                        raise ArithmeticError(f"failed {phase} {method} certificate at {(d,c)}")
            for name, factor in (("wardrop", 1), ("optimal", 2)):
                measured = data["after"][name]["edge_flows"]["bridge"]
                oracle = analytic_cross(d, c, factor)
                if measured != oracle:
                    raise ArithmeticError(f"shortcut flow mismatch at {(d,c,name)}")
                row[f"{name}_cross_flow"] = measured
                row[f"{name}_cross_oracle"] = oracle
            if row["after_optimal_mean"] > row["before_optimal_mean"]:
                raise ArithmeticError(f"increased social optimum at {(d,c)}")
            row.update(delta=data["mean_equilibrium_change"],
                       after_poa=data["after"]["price_of_anarchy"], effect=data["effect"])
            yield row


def show_phase(rows):
    print("Effect on mean Wardrop travel time after adding the shortcut")
    print("B = benefit    . = unchanged    H = harm")
    costs = sorted({r["shortcut_cost"] for r in rows})
    print("demand " + " ".join(f"{str(c):>4}" for c in costs) + "   shortcut cost →")
    signs = {"benefit": "B", "neutral": ".", "harm": "H"}
    for d in sorted({r["demand"] for r in rows}):
        print(f"{str(d):>6} " + " ".join(f"{signs[r['effect']]:>4}" for r in rows
                                          if r["demand"] == d))


def show_result(data):
    print(f"Demand {data['demand']}  |  shortcut {data['shortcut']}  |  {data['effect']}")
    for phase in ("before", "after"):
        for method in ("wardrop", "optimal"):
            s = data[phase][method]
            print(f"{phase:6} {method:7} mean {s['mean_time']}, total {s['total_time']}")
            for path in s["routes"]:
                print(f"  {' → '.join(path['edges'])}   flow {path['flow']}"
                      f"   time {path['actual_time']}   decision gap {path['gap_to_minimum']}")
    print(f"Equilibrium mean change {data['mean_equilibrium_change']}")
    ratio = data["after"]["price_of_anarchy"]
    print("Post-installation price of anarchy", ratio if ratio is not None else "undefined (zero optimum)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    solve = commands.add_parser("compare", help="compare with and without a named edge")
    solve.add_argument("network", type=Path, nargs="?", default=DIAMOND)
    solve.add_argument("--demand", help="positive integer, fraction or decimal")
    solve.add_argument("--cost", help="override the shortcut latency intercept")
    solve.add_argument("--json", action="store_true", help="emit full exact certificates")
    sweep = commands.add_parser("sweep", help="repeat the fixed 24 by 13 diamond experiment")
    sweep.add_argument("--csv", action="store_true", help="emit CSV data to standard output")
    args = parser.parse_args()
    try:
        if args.command == "compare":
            result = compare(update(read_network(args.network), args.demand, args.cost))
            if args.json:
                print(json.dumps(result, default=str, indent=2))
            else:
                show_result(result)
        else:
            rows = list(study())
            if args.csv:
                writer = csv.DictWriter(sys.stdout, rows[0].keys(), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            else:
                show_phase(rows)
    except (OSError, ValueError, ArithmeticError) as exc:
        parser.exit(2, f"braess-court: {exc}\n")


if __name__ == "__main__":
    main()
