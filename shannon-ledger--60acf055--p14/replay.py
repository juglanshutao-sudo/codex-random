"""Rebuild a Shannon Ledger comparison and check each field of its saved report."""
import argparse
import json
from pathlib import Path
import sys

from ledger import compare, natural, prepare, replay, unique_fields


def read_object(path, limit):
    if path == "-":
        data = sys.stdin.buffer.read(limit + 1)
    else:
        with Path(path).open("rb") as stream:
            data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"file exceeds {limit} bytes")
    value = json.loads(data.decode("utf-8"), object_pairs_hook=unique_fields)
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return value


def same(actual, expected, path):
    # JSON distinguishes false from 0. Python's dict equality would conflate them.
    if type(actual) is not type(expected):
        raise ValueError(f"{path}: expected {type(expected).__name__}, got {type(actual).__name__}")
    if isinstance(expected, dict):
        if actual.keys() != expected.keys():
            raise ValueError(f"{path}: unexpected or missing fields {sorted(actual.keys() ^ expected.keys())}")
        for name in expected:
            same(actual[name], expected[name], path + "." + name)
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            raise ValueError(f"{path}: expected {len(expected)} entries, got {len(actual)}")
        for i, (a, b) in enumerate(zip(actual, expected)):
            same(a, b, f"{path}[{i}]")
    elif actual != expected:
        raise ValueError(f"{path}: value differs from recomputation")


def check(report, node_ceiling, cache_ceiling):
    fields = {"schema", "variables", "left", "right", "runs", "node_limit", "cache_limit", "universe_models"}
    if set(report) != fields or report["schema"] != "shannon-ledger/1":
        raise ValueError("expected a complete shannon-ledger/1 report")
    for key, ceiling in (("node_limit", node_ceiling), ("cache_limit", cache_ceiling)):
        value = report[key]
        if type(value) is not int or value < 0:
            raise ValueError(f"{key}: expected nonnegative integer")
        if value > ceiling:
            raise ValueError(f"{key} exceeds local verification ceiling {ceiling}")
    runs = report["runs"]
    if not isinstance(runs, list) or not all(isinstance(r, dict) and "order" in r for r in runs):
        raise ValueError("runs must be an array of ordered comparisons")
    case = {name: report[name] for name in ("variables", "left", "right")}
    case["orders"] = [r["order"] for r in runs]
    variables, orders, expressions = prepare(case, None)
    same(report["universe_models"], str(1 << len(variables)), "universe_models")
    completed = 0
    for index, (order, saved) in enumerate(zip(orders, runs)):
        rebuilt = compare(order, expressions["left"], expressions["right"], report["node_limit"], report["cache_limit"])
        same(saved, rebuilt, f"runs[{index}]")
        completed += saved["status"] == "ok"
    return completed, expressions


def assignment_from(path, names):
    if path is None:
        return None
    values = read_object(path, 2**20)
    if set(values) != set(names):
        missing = sorted(set(names) - set(values))
        extra = sorted(set(values) - set(names))
        raise ValueError(f"assignment must cover the universe: missing {missing}, extra {extra}")
    if any(type(bit) not in (bool, int) or bit not in (0, 1) for bit in values.values()):
        raise ValueError("assignment values must be true, false, 0, or 1")
    return {key: bool(value) for key, value in values.items()}


def follow(root, graph, assignment):
    node = root
    route = []
    while node > 1:
        row = graph[node]
        name = row["variable"]
        bit = assignment[name]
        route.append(f"#{node}[{name}={int(bit)}]")
        node = row["high" if bit else "low"]
    return node, " -> ".join([*route, str(node)])


def count_derivation(run, graph, side):
    order = run["order"]
    root = run["roots"][side]["id"]
    agenda = [root]
    reachable = set()
    while agenda:
        node = agenda.pop()
        if node < 2 or node in reachable:
            continue
        reachable.add(node)
        agenda.extend((graph[node]["low"], graph[node]["high"]))

    print(f"{side} model count (level {len(order)} terminals: false=0, true=1)")
    total = {0: 0, 1: 1}
    def rank(i):
        return len(order) if i < 2 else graph[i]["level"]
    for node in sorted(reachable, key=lambda i: (-rank(i), i)):
        parts = []
        total[node] = 0
        for branch in ("low", "high"):
            child = graph[node][branch]
            skip = rank(child) - rank(node) - 1
            total[node] += total[child] << skip
            parts.append(f"{total[child]} * 2^{skip} ({branch} #{child})")
        if str(total[node]) != graph[node]["suffix_models"]:
            raise ValueError(f"node #{node}: suffix count mismatch")
        print(f"  #{node} {graph[node]['variable']}: {' + '.join(parts)} = {total[node]}")
    models = total[root] << rank(root)
    if str(models) != run["roots"][side]["models"]:
        raise ValueError(f"{side}: root count mismatch")
    print(f"  free before root: {rank(root)}; {total[root]} * 2^{rank(root)} = {models} models")


def inspect(run, expressions, supplied, side):
    graph = {row["id"]: row for row in run.get("nodes", [])}
    if supplied is not None:
        values, source = supplied, "supplied assignment"
    elif run.get("counterexample") is not None:
        values, source = run["counterexample"]["assignment"], "saved witness"
    else:
        values, source = None, None
    if values is not None:
        print(source + ": " + (" ".join(f"{v}={int(values[v])}" for v in run["order"]) or "(empty)"))
        left = replay(expressions["left"], values)
        right = replay(expressions["right"], values)
        print(f"  original formulas: L={int(left)} R={int(right)} XOR={int(left != right)}")
    if run["status"] != "ok":
        print(f"  graph unavailable: {run['reason']}")
        return
    if values is not None:
        for name, expected in (("left", left), ("right", right), ("difference", left != right)):
            bit, route = follow(run["roots"][name]["id"], graph, values)
            if bit != expected:
                raise ValueError(f"{name}: graph path disagrees with formula under assignment")
            print(f"  {name} path: {route}")
    elif run["equivalent"]:
        print("  Equivalent; no distinguishing assignment.")
    if side is not None:
        count_derivation(run, graph, side)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", help="saved JSON report, or - for stdin")
    parser.add_argument("--max-nodes", type=natural, default=1000000, help="maximum accepted recorded node budget")
    parser.add_argument("--max-cache", type=natural, default=2000000, help="maximum accepted recorded cache budget")
    parser.add_argument("--run", type=int, metavar="N", help="inspect one run (1-based); all runs are verified")
    parser.add_argument("--assignment", metavar="FILE", help="evaluate a full JSON assignment, or - for stdin")
    parser.add_argument("--count", choices=("left", "right", "difference"), help="explain a root count by level gaps")
    args = parser.parse_args()
    try:
        report = read_object(args.report, 128 * 2**20)
        completed, expressions = check(report, args.max_nodes, args.max_cache)
        if args.assignment == "-" and args.report == "-":
            raise ValueError("only one of report and assignment may read stdin")
        values = assignment_from(args.assignment, report["variables"])
        if args.run is not None and not 1 <= args.run <= len(report["runs"]):
            raise ValueError(f"--run must be between 1 and {len(report['runs'])}")
        limited = len(report["runs"]) - completed
        print(f"Report matches recomputation: {completed} completed, {limited} resource-limited.")
        for number, run in enumerate(report["runs"], 1):
            if args.run is None or args.run == number:
                print(f"Run {number}: {' < '.join(run['order']) or '(empty order)'}")
                inspect(run, expressions, values, args.count)
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(2, f"replay error: {error}\n")


if __name__ == "__main__":
    main()
