"""Solve a finite parity game or check a supplied positional certificate."""
import argparse
import json
import sys

from arena import parse_game, read_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("solve", help="emit a JSON certificate").add_argument("arena")
    check = commands.add_parser("check", help="independently verify a supplied certificate")
    check.add_argument("arena")
    check.add_argument("certificate")
    args = parser.parse_args()
    try:
        graph = parse_game(read_json(args.arena))
        if args.command == "solve":
            from solver import solve
            output = solve(graph)
        else:
            from verify import verify
            output = verify(graph, read_json(args.certificate))
    except (OSError, ValueError, RecursionError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    return int(output.get("valid") is False)


if __name__ == "__main__":
    sys.exit(main())
