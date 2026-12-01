"""Compare exact grid searches or reproduce the preregistered experiment."""
import argparse
import json
from pathlib import Path

from grid import Grid, Landmarks, bfs, search, validate, zero
from study import run
from sensitivity import run as run_sensitivity


def coordinate(value):
    try:
        x, y = value.split(",")
        return int(x), int(y)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use X,Y (zero-based coordinates)") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    study = sub.add_parser("study", help="reproduce all fixed queries and controls")
    study.add_argument("--out", type=Path, required=True)
    sensitivity = sub.add_parser("sensitivity", help="compare crossing, same-chamber and mixed queries")
    sensitivity.add_argument("--out", type=Path, required=True)
    route = sub.add_parser("route", help="compare one query on an ASCII grid")
    route.add_argument("map", type=Path)
    route.add_argument("--start", type=coordinate, required=True)
    route.add_argument("--goal", type=coordinate, required=True)
    route.add_argument("--budget", type=int, default=4, help="corner landmarks, 0..4")
    args = parser.parse_args()
    try:
        if args.command == "study":
            result = run(args.out)
        elif args.command == "sensitivity":
            result = run_sensitivity(args.out)
        else:
            grid = Grid(args.map.read_text().splitlines())
            s, t = grid.vertex(*args.start), grid.vertex(*args.goal)
            index = Landmarks(grid, args.budget)
            truth = bfs(grid.out,s)[0].get(t)
            result = dict(start=args.start, goal=args.goal, oracle=truth,
                          landmarks=[grid.xy(v) for v in index.vertices],
                          preprocessing_edge_scans=index.scans, distance_entries=index.entries, runs={})
            for method, estimate in [("dijkstra",zero),("manhattan",grid.manhattan),("alt",index.bound)]:
                answer = search(grid, s, t, estimate)
                result["runs"][method] = dict(distance=answer.distance, expanded=answer.expanded,
                                              edge_scans=answer.edge_scans, bound=estimate(s,t),
                                              valid=validate(grid,answer,s,t,truth),
                                              path=[grid.xy(v) for v in answer.path])
        print(json.dumps(result, indent=2))
    except (ValueError, OSError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
