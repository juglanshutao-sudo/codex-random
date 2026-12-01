#!/usr/bin/env python3
"""Find a shortest reset word or verify a saved result for a complete DFA."""
import argparse
import json
import sys

from machine import Machine, read_json
from solve import solve
from verify import verify


def render(result):
    if "verified" in result:
        return json.dumps(result, ensure_ascii=False, indent=2)
    if result["status"] == "shortest":
        lines = [f"Shortest length {result['length']}", "  start  " + json.dumps(result["trace"][0], ensure_ascii=False)]
        for letter, states in zip(result["word"], result["trace"][1:]):
            lines.append(f"  {json.dumps(letter, ensure_ascii=False)}  {json.dumps(states, ensure_ascii=False)}")
        return "\n".join(lines)
    if result["status"] == "impossible":
        return ("Impossible. This pair stays distinct under every word.\n  "
                + json.dumps(result["pair"], ensure_ascii=False)
                + "\nClosed set of pairs\n  " + json.dumps(result["orbit"], ensure_ascii=False))
    if result["stage"] == "pairs":
        return (f"Pair budget reached. Synchronizability is unknown. "
                f"Required --max-pair-work {result['needed_pair_work']}.")
    if "reset_witness" in result:
        witness = result["reset_witness"]
        return (f"Shortest search stopped at {result['subsets_stored']} subsets. "
                f"Reset length is between {witness['pair_lower_bound']} and {len(witness['word'])}.\n"
                f"Witness to {json.dumps(witness['target'], ensure_ascii=False)}: "
                + json.dumps(witness["word"], ensure_ascii=False))
    return (f"All pairs merge. A reset word exists. Shortest search stopped after "
            f"{result['subsets_stored']} subsets. Increase --max-subsets.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    search = sub.add_parser("solve", help="solve a complete DFA")
    search.add_argument("dfa")
    search.add_argument("--max-pair-work", type=int, default=1000000,
                        help="budget for pairs × (1 + alphabet size)")
    search.add_argument("--max-subsets", type=int, default=100000,
                        help="maximum distinct subsets stored by forward BFS")
    search.add_argument("--fallback", action="store_true",
                        help="construct a reset word if the exact subset search reaches its budget")
    search.add_argument("--json", action="store_true", help="emit a machine-readable result")
    check = sub.add_parser("verify", help="replay and independently check a saved JSON result")
    check.add_argument("dfa")
    check.add_argument("report")
    check.add_argument("--max-subsets", type=int, default=100000,
                       help="maximum distinct subsets stored by reverse verification")
    args = parser.parse_args()
    try:
        machine = Machine.parse(read_json(args.dfa))
        if args.command == "solve":
            result = solve(machine, args.max_subsets, args.max_pair_work, args.fallback)
            print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render(result))
            return 3 if result["status"] == "limited" else 0
        result = verify(machine, read_json(args.report), args.max_subsets)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["verified"] else 3
    except (ValueError, OSError, RecursionError) as err:
        print(f"synchrony: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
