#!/usr/bin/env python3
"""Inspect and execute an offline adjoint schedule."""
import argparse
import json
from engine import execute, reference
from planner import METHODS, plan

DEMO = [1, 1, 18, 18, 1, 1, 1, 1, 1, 1, 1, 1]


def weights_arg(raw):
    try:
        weights = [int(x) for x in raw.split(",")]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use comma-separated integers") from exc
    if not 1 <= len(weights) <= 96 or any(not 1 <= w <= 128 for w in weights):
        raise argparse.ArgumentTypeError("use 1..96 weights, each between 1 and 128")
    return weights


def compare(weights, estimate, slots, method, show_trace):
    result = plan(estimate, slots, method)
    actions = list(result.actions)
    run = execute(weights, slots, actions)
    loss, gradient = reference(weights)
    if run.loss != loss or run.gradient != gradient:
        raise ValueError("schedule disagrees with full-tape gradient")
    if weights == estimate and run.replay != result.predicted_replay:
        raise ValueError("actual replay differs from prediction")
    row = {"method": method, "predicted_replay": result.predicted_replay, **run.fields(),
           "initial_static_cuts": result.cuts}
    if show_trace:
        row["actions"] = actions
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=weights_arg, default=DEMO,
                        help="actual microsteps per transition, e.g. 1,8,2,1")
    parser.add_argument("--estimate", type=weights_arg, help="costs used to choose the schedule")
    parser.add_argument("--slots", type=int, default=2, help="snapshot capacity, excluding x0")
    parser.add_argument("--method", choices=(*METHODS, "all"), default="all")
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    parser.add_argument("--trace", action="store_true", help="include each action in execution order")
    args = parser.parse_args()
    estimate = args.estimate or args.weights
    if args.slots < 0 or len(estimate) != len(args.weights):
        parser.error("slots must be nonnegative and estimates must match the chain length")
    methods = METHODS if args.method == "all" else (args.method,)
    rows = [compare(args.weights, estimate, args.slots, m, args.trace) for m in methods]
    if args.json:
        print(json.dumps({"weights": args.weights, "estimate": estimate, "slots": args.slots,
                          "runs": rows}, indent=2))
        return
    print(f"Chain length {len(args.weights)} | snapshot slots {args.slots} | first forward {sum(args.weights)} microsteps")
    print("Method       Predicted   Replay   Peak   Saves   Loads   Initial static cuts")
    for row in rows:
        cuts = row["initial_static_cuts"]
        locations = ",".join(map(str, cuts)) if cuts else ("dynamic" if cuts is None else "none")
        print(f"{row['method']:<11} {row['predicted_replay']:>9} {row['replay']:>8}"
              f" {row['peak']:>6} {row['saves']:>7} {row['loads']:>7}   {locations}")
        if args.trace:
            print("  " + " / ".join(f"{op} {i}" for op, i in row["actions"]))
    print(f"Loss {rows[0]['loss']:.12g} | gradient dL/dx0 {rows[0]['gradient']:.12g} (full-tape checked)")


if __name__ == "__main__":
    main()
