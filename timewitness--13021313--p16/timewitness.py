#!/usr/bin/env python3
"""Check integer event schedules and replay solver certificates."""
import argparse
import json
import sys

from formats import network_from, read_json, require
from replay import verify
from temporal import solve, explain


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("solve", help="emit a feasible schedule or a contradiction").add_argument("network")
    endpoint = sub.add_parser("explain", help="justify one tight or unbounded endpoint")
    endpoint.add_argument("network")
    endpoint.add_argument("event")
    endpoint.add_argument("side", choices=("min", "max"))
    check = sub.add_parser("verify", help="replay a JSON result against the original network")
    check.add_argument("network")
    check.add_argument("report")
    args = parser.parse_args()
    try:
        data = network_from(args.network)
        if args.action == "solve":
            report = solve(data)
        elif args.action == "explain":
            require(args.event in data["events"], f"unknown event {args.event!r}")
            report = explain(data, args.event, args.side)
        else:
            report = read_json(args.report)
            verify(data, report)
            report = {"verified": True, "status": report["status"]}
        print(json.dumps(report, indent=2))
    except (OSError, ValueError, RecursionError) as error:
        print(f"timewitness: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
