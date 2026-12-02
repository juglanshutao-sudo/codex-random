"""Run with python3 cli.py --help."""
import argparse
import json
import sys

from calculus import MAX_CHARS, MAX_STEPS, run, parse


def main():
    parser = argparse.ArgumentParser(description="Inspect strong normal-order beta reductions.")
    parser.add_argument("term", nargs="?", help="named lambda term; reads UTF-8 stdin if omitted")
    parser.add_argument("--steps", type=int, default=32, help=f"beta-step budget, 0–{MAX_STEPS} (default 32)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable trace")
    args = parser.parse_args()
    try:
        source = args.term if args.term is not None else sys.stdin.read(MAX_CHARS + 1)
        data = run(parse(source), args.steps)
    except (ValueError, OSError) as exc:
        print(f"debruijn-lock: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(f"0  {data['initial']['named']}   {data['initial']['db']}")
        for i, step in enumerate(data['trace'], 1):
            print(f"{i}  {step['path']}   {step['after']['named']}   {step['after']['db']}")
        print(f"{data['status']} after {data['steps']} step(s)")
        if data['next_path']:
            print(f"next redex at {data['next_path']}")
    return 3 if data['status'] == "budget" else 0


if __name__ == "__main__":
    sys.exit(main())
