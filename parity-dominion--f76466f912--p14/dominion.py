"""胜区契约 · Parity Dominion"""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys

from arena import game_text, read_game, read_solution, solution_text
from verify import verify


def load(path):
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")


def edit(game, args):
    if args.priority:
        v, priority = args.priority
        if v not in game or priority < 0:
            raise ValueError("priority edit requires a known vertex and a nonnegative priority")
        game[v] = replace(game[v], priority=priority)
    else:
        v, old, new = args.edge
        if v not in game or old not in game[v].edges or new not in game:
            raise ValueError("edge edit requires an existing edge and a known target")
        if new in game[v].edges and old != new:
            raise ValueError("replacement would duplicate an edge")
        game[v] = replace(game[v], edges=tuple(new if w == old else w for w in game[v].edges))
    return game_text(game)


def main():
    parser = argparse.ArgumentParser(description="Solve and audit finite max-parity games.")
    commands = parser.add_subparsers(dest="command", required=True)
    solve_cmd = commands.add_parser("solve", help="write a complete PGSolver strategy to stdout")
    solve_cmd.add_argument("game", help="PGSolver game file, or - for stdin")
    solve_cmd.add_argument("--max-calls", type=int, default=100000, help="Zielonka recursion budget")
    check_cmd = commands.add_parser("check", help="audit a saved solution, output JSON")
    check_cmd.add_argument("game")
    check_cmd.add_argument("certificate")
    edit_cmd = commands.add_parser("edit", help="write a modified copy of a game to stdout")
    edit_cmd.add_argument("game")
    edits = edit_cmd.add_mutually_exclusive_group(required=True)
    edits.add_argument("--priority", type=int, nargs=2, metavar=("VERTEX", "PRIORITY"))
    edits.add_argument("--edge", type=int, nargs=3, metavar=("VERTEX", "OLD", "NEW"))
    args = parser.parse_args()
    try:
        game = read_game(load(args.game))
        if args.command == "solve":
            from solver import solve
            sys.stdout.write(solution_text(solve(game, args.max_calls)))
        elif args.command == "edit":
            sys.stdout.write(edit(game, args))
        else:
            if args.game == args.certificate == "-":
                raise ValueError("only one input may read from stdin")
            result = verify(game, read_solution(load(args.certificate)))
            print(json.dumps(result, ensure_ascii=False))
            return 0 if result["valid"] else 1
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
