"""Compare the best achievable outcomes after accepting versus declining one order."""
import argparse
import json
from pathlib import Path
import sys
from shelf import exact, parse, trace


def compare(data, target):
    lots, orders = parse(data)
    ids = [order.id for order in orders]
    if target not in ids:
        raise ValueError(f"unknown order: {target}")
    result = {"order": target}
    for accept, key in [(True, "accept"), (False, "decline")]:
        front, _ = exact(lots, orders, ids.index(target), accept)
        result[key] = [trace(lots, orders, mask) for mask in front.values()]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", type=Path)
    parser.add_argument("order", help="order ID for the forced decision")
    args = parser.parse_args()
    try:
        print(json.dumps(compare(json.loads(args.scenario.read_text(encoding="utf-8")), args.order), indent=2))
    except (ValueError, OSError) as exc:
        print(f"counterfactual: {exc}", file=sys.stderr)
        sys.exit(2)
