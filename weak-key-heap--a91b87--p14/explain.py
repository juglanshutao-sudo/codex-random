"""Explain one object in a saved workbench JSON trace, without replaying its scenario."""
import argparse
from collections import defaultdict, deque
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import sys


def proof_lines(report, target):
    witnesses = report["witness"]
    deps = {}
    text = {}
    pending = [target]
    while pending:
        obj = pending.pop()
        if obj in deps:
            continue
        reason = witnesses[obj]
        kind = reason["kind"]
        if kind == "root":
            parents, description = [], "root"
        elif kind == "strong":
            parents = [reason["from"]]
            description = f"strong {parents[0]}"
        elif kind == "entry":
            parents = [reason["table"], reason["key"]]
            description = f"{parents[0]}[{parents[1]}] (table and key live)"
        else:
            raise ValueError(f"unknown marking rule {kind}")
        deps[obj] = parents
        text[obj] = f"  wave {reason['round']}  {obj} <- {description}"
        pending.extend(parents)
    return [text[name] for name in TopologicalSorter(deps).static_order()]


def blocked_lines(report, target):
    if "dead_incoming" not in report:
        raise ValueError("this trace lacks pre-sweep edges; re-export the scenario with --json")
    rules = defaultdict(list)
    observations = defaultdict(list)
    for owner, obj in report["dead_incoming"]["strong"]:
        rules[obj].append((f"strong {owner} (owner unmarked)", [owner]))
    for owner, obj in report["dead_incoming"]["weak"]:
        observations[obj].append(f"weak {owner} -> {obj}")
    for entry in report["blocked_entries"]:
        table, key, value = entry["table"], entry["key"], entry["value"]
        missing = entry["missing"]
        labels = ", ".join(f"unmarked {role} {entry[role]}" for role in missing)
        rules[value].append((f"{table}[{key}] ({labels})", [entry[role] for role in missing]))
        observations[key].append(f"weak key of {table}[{key}]")
    pending = deque([target])
    dependencies = {}
    lines = []
    while pending:
        obj = pending.popleft()
        if obj in dependencies:
            continue
        parents = []
        if not rules[obj]:
            lines.append(f"  {obj}: no incoming marking rule")
        for description, missing in rules[obj]:
            lines.append(f"  {obj} <- {description}")
            parents.extend(missing)
        for description in observations[obj]:
            lines.append(f"  {obj}: {description} cannot mark this object")
        dependencies[obj] = parents
        pending.extend(parents)
    try:
        TopologicalSorter(dependencies).prepare()
    except CycleError as exc:
        # graphlib returns prerequisite -> consumer. Present consumer -> unmet prerequisite.
        cycle = list(reversed(exc.args[1]))
        if target in cycle:
            ring = cycle[:-1]
            offset = ring.index(target)
            cycle = ring[offset:] + ring[:offset] + [target]
        lines.append("  unseeded dependency cycle: " + " -> ".join(cycle))
    return lines


def explain(data, index, obj):
    reports = data["collections"]
    if not 1 <= index <= len(reports):
        raise ValueError(f"collection number must be in 1..{len(reports)}")
    report = reports[index - 1]
    if obj in report["live"]:
        status = "live"
        lines = proof_lines(report, obj)
    elif obj in report["dead"]:
        status = "swept"
        lines = blocked_lines(report, obj)
    else:
        raise ValueError(f"{obj} was absent before collection {index} ({report['name']})")
    return "\n".join([f"GC {index} {report['name']} | {obj} {status}", *lines])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", help="saved --json export, or '-' for stdin")
    parser.add_argument("collection", type=int, help="1-based index into the saved collections")
    parser.add_argument("object", help="case-sensitive object name")
    args = parser.parse_args()
    try:
        if args.trace == "-":
            data = json.load(sys.stdin)
        else:
            with Path(args.trace).open(encoding="utf-8") as stream:
                data = json.load(stream)
        output = explain(data, args.collection, args.object)
    except (KeyError, TypeError, IndexError, ValueError, OSError) as exc:
        parser.exit(2, f"weak-key-heap: {exc}\n")
    print(output)


if __name__ == "__main__":
    main()
