#!/usr/bin/env python3
"""Run an editable weak-key heap scenario. Use '-' to read standard input."""
import argparse
import json
from pathlib import Path
import re
import sys

from heap import collect


class Heap:
    def __init__(self):
        self.objects = set()
        self.roots = set()
        self.strong = set()
        self.weak = set()
        self.entries = {}

    def edit(self, op, args):
        arities = {"strong": 2, "weak": 2, "cut": 2, "unweak": 2, "entry": 3, "delete": 2}
        if op in ("alloc", "root", "unroot"):
            if not args:
                raise ValueError(f"{op} needs at least one object")
        elif op not in arities:
            raise ValueError(f"unknown command {op!r}")
        elif len(args) != arities[op]:
            raise ValueError(f"{op} needs {arities[op]} object labels")
        if op == "alloc":
            if len(args) != len(set(args)) or self.objects.intersection(args):
                raise ValueError("duplicate allocation")
            self.objects.update(args)
            return
        absent = set(args) - self.objects
        if absent:
            raise ValueError(f"unallocated object(s): {', '.join(sorted(absent))}")
        pair = tuple(args[:2])
        if op == "root":
            self.roots.update(args)
        elif op == "unroot":
            if not set(args) <= self.roots:
                raise ValueError("object is not rooted")
            self.roots.difference_update(args)
        elif op in ("strong", "weak"):
            getattr(self, op).add(pair)
        elif op == "entry":
            self.entries[pair] = args[2]
        else:
            edges = {"cut": self.strong, "unweak": self.weak, "delete": self.entries}[op]
            if pair not in edges:
                raise ValueError(f"no matching edge or entry: {' '.join(args)}")
            if op == "delete":
                del self.entries[pair]
            else:
                edges.remove(pair)

    def sweep(self, label):
        report = collect(self.objects, self.roots, self.strong, self.weak, self.entries)
        live = set(report["live"])
        self.objects = live
        self.strong = {(a, b) for a, b in self.strong if a in live}
        self.weak = {(a, b) for a, b in self.weak if a in live and b in live}
        self.entries = {(t, k): v for (t, k), v in self.entries.items() if t in live and k in live}
        report["name"] = label
        report["after"] = {"objects": sorted(live), "roots": sorted(self.roots),
                           "strong": sorted(self.strong), "weak": sorted(self.weak),
                           "entries": [[t, k, v] for (t, k), v in self.entries.items()]}
        return report


def run(lines):
    heap = Heap()
    collections = []
    pending = False
    for line_number, line in enumerate(lines, 1):
        tokens = line.partition("#")[0].split()
        if not tokens:
            continue
        op, *args = tokens
        try:
            if any(not re.fullmatch(r"[\w.-]+", name) for name in args):
                raise ValueError("labels accept letters, digits, underscore, dot and hyphen")
            if op == "gc":
                if len(args) != 1:
                    raise ValueError("gc needs one collection label")
                collections.append(heap.sweep(args[0]))
                pending = False
            else:
                heap.edit(op, args)
                pending = True
        except ValueError as exc:
            raise ValueError(f"line {line_number}: {exc}") from exc
    if pending or not collections:
        raise ValueError("end the scenario with gc NAME to inspect the heap")
    return {"collections": collections}


def describe(proof, obj):
    kind = proof["kind"]
    if kind == "root":
        return "root"
    if kind == "strong":
        return f"strong {proof['from']} -> {obj}"
    if kind == "entry":
        return f"{proof['table']}[{proof['key']}] -> {obj}"
    return f"{kind} from {proof['table']}"


def names(values):
    return ", ".join(values) or "∅"


def trace(report):
    print(f"GC {report['name']}")
    for epoch, fresh in enumerate(report["rounds"]):
        print(f"  wave {epoch}   {names(fresh)}")
        for obj in fresh:
            print(f"    {obj} <- {describe(report['witness'][obj], obj)}")
    print(f"  fixed point: {names(report['live'])}")
    print(f"  swept: {names(report['dead'])}")
    for row in report["blocked_entries"]:
        print(f"    blocked {row['table']}[{row['key']}] -> {row['value']} (unmarked {names(row['missing'])})")
    for owner, target in report["cleared_weak"]:
        print(f"    cleared weak {owner} -> {target}")
    for table, key, value in report["removed_entries"]:
        print(f"    removed {table}[{key}] -> {value}")
    print(f"  one snapshot wave misses: {names(report['single_wave']['missed'])}")
    print(f"  one in-place pass misses: {names(report['one_pass']['missed'])}")
    print(f"  strong table retains extra: {names(report['strong_table']['extra'])}")
    for obj, proof in report["strong_table"]["extra_witness"].items():
        print(f"    {obj} <- {describe(proof, obj)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", help="UTF-8 script ending in gc NAME")
    parser.add_argument("--json", action="store_true", help="export all results and swept heap snapshots")
    args = parser.parse_args()
    try:
        if args.scenario == "-":
            data = run(sys.stdin)
        else:
            with Path(args.scenario).open(encoding="utf-8") as stream:
                data = run(stream)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"weak-key-heap: {args.scenario}: {exc}\n")
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        for i, report in enumerate(data["collections"]):
            if i:
                print()
            trace(report)


if __name__ == "__main__":
    main()
