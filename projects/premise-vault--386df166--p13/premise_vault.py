"""Canonical implications in a finite binary context."""
from __future__ import annotations

import argparse
import csv
import json
import io
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

MAX_ATTRIBUTES = 16


def includes(attribute_set: int, subset: int) -> bool:
    return attribute_set & subset == subset


def context_closure(premise: int, rows: list[int], universe: int) -> int:
    intersection = universe
    for row in rows:
        if includes(row, premise):
            intersection &= row
            if intersection == premise:
                break
    return intersection


def saturate(initial: int, rules: list[tuple[int, int]],
             steps: list[tuple[int, int, int]] | None = None) -> int:
    """Forward-chain, optionally recording each productive rule firing."""
    reached = initial
    while True:
        start = reached
        for index, (premise, consequence) in enumerate(rules):
            if includes(reached, premise):
                after = reached | consequence
                if after != reached:
                    if steps is not None:
                        steps.append((index, reached, after))
                    reached = after
        if reached == start:
            return reached


def derive(initial: int, rules: list[tuple[int, int]]) -> tuple[int, list[tuple[int, int, int]]]:
    steps = []
    return saturate(initial, rules, steps), steps


def next_candidate(current: int, width: int, rules: list[tuple[int, int]]) -> int:
    """Least larger mask closed under rules, including a rule just added for current."""
    for position in range(width):
        bit = 1 << position
        if current & bit:
            continue
        # A larger successor first differs at this bit, with all higher bits fixed.
        prefix = current >> (position + 1)
        seed = (prefix << (position + 1)) | bit
        closed = saturate(seed, rules)
        if closed >> (position + 1) == prefix:
            return closed
    raise AssertionError("a non-full set always has a successor")


def canonical_basis(attribute_count: int, rows: list[int]) -> list[tuple[int, int]]:
    """Lectic enumeration of intents and pseudo-intents, with high bits compared first."""
    universe = (1 << attribute_count) - 1
    # Multiplicity affects support, but intersections depend only on distinct signatures.
    signatures = list(dict.fromkeys(rows))
    candidate = 0
    rules = []
    while candidate != universe:
        closed = context_closure(candidate, signatures, universe)
        if closed != candidate:
            rules.append((candidate, closed & ~candidate))
        # Compute the successor of candidate itself under the updated set of rules.
        candidate = next_candidate(candidate, attribute_count, rules)
    return rules


@dataclass
class Context:
    attributes: list[str]
    objects: list[str]
    rows: list[int]

    def names(self, mask: int) -> list[str]:
        return [name for index, name in enumerate(self.attributes) if mask & (1 << index)]

    def mask(self, names: list[str]) -> int:
        selected = 0
        for name in names:
            if name not in self.attributes:
                raise ValueError(f"unknown attribute {name!r}")
            selected |= 1 << self.attributes.index(name)
        return selected


def read_context(stream: TextIO) -> Context:
    records = csv.reader(stream, strict=True)
    header = next(records, None)
    if not header or header[0] != "object":
        raise ValueError("expected a CSV header whose first field is 'object'")
    attributes = header[1:]
    if len(attributes) > MAX_ATTRIBUTES:
        raise ValueError(f"at most {MAX_ATTRIBUTES} attributes are supported")
    if any(not name.strip() for name in attributes) or len(set(attributes)) != len(attributes):
        raise ValueError("attribute names must be nonblank and unique")
    objects = []
    rows = []
    seen = set()
    for record, fields in enumerate(records, start=2):
        if len(fields) != len(header):
            raise ValueError(f"CSV record {record}: expected {len(header)} fields, got {len(fields)}")
        name = fields[0]
        if not name.strip() or name in seen:
            raise ValueError(f"CSV record {record}: blank or duplicate object ID {name!r}")
        mask = 0
        for index, value in enumerate(fields[1:]):
            if value not in ("0", "1"):
                raise ValueError(f"CSV record {record}, attribute {attributes[index]!r}: expected 0 or 1")
            if value == "1":
                mask |= 1 << index
        seen.add(name)
        objects.append(name)
        rows.append(mask)
    return Context(attributes, objects, rows)


def rule_record(ctx: Context, rules: list[tuple[int, int]], index: int) -> dict:
    premise, consequence = rules[index]
    return {"id": f"R{index + 1}", "if": ctx.names(premise), "then": ctx.names(consequence)}


def explain(ctx: Context, rules: list[tuple[int, int]], initial: int) -> dict:
    closed, steps = derive(initial, rules)
    extent = [index for index, row in enumerate(ctx.rows) if includes(row, initial)]
    return {
        "given": ctx.names(initial),
        "closure": ctx.names(closed),
        "support": len(extent),
        "matching_objects": [ctx.objects[index] for index in extent],
        "vacuous": not extent,
        "chain": [
            {**rule_record(ctx, rules, index), "before": ctx.names(before),
             "added": ctx.names(after & ~before), "after": ctx.names(after)}
            for index, before, after in steps
        ],
    }


def run(args: argparse.Namespace) -> dict:
    if str(args.context) == "-":
        with io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8-sig", newline="") as stream:
            ctx = read_context(stream)
    else:
        with args.context.open(encoding="utf-8-sig", newline="") as stream:
            ctx = read_context(stream)
    initial = ctx.mask(getattr(args, "given", []))
    target = ctx.mask(getattr(args, "want", []))
    rules = canonical_basis(len(ctx.attributes), ctx.rows)
    if args.command == "basis":
        return {
            "attributes": ctx.attributes, "objects": len(ctx.objects),
            "rules": [{**rule_record(ctx, rules, index),
                       "support": sum(includes(row, premise) for row in ctx.rows)}
                      for index, (premise, _) in enumerate(rules)],
        }
    result = explain(ctx, rules, initial)
    if args.command == "check":
        missing = target & ~ctx.mask(result["closure"])
        result.update({"want": ctx.names(target), "holds": not missing,
                       "unproved": ctx.names(missing), "counterexample": None})
        if missing:
            for index, row in enumerate(ctx.rows):
                if includes(row, initial) and (target & ~row):
                    result["counterexample"] = {
                        "object": ctx.objects[index], "csv_record": index + 2,
                        "present": ctx.names(row), "missing_from_target": ctx.names(target & ~row),
                    }
                    break
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, description in [("basis", "mine the Duquenne–Guigues basis"),
                              ("close", "derive all consequences of observations"),
                              ("check", "test an implication and show a proof or a refuting object")]:
        command = sub.add_parser(name, help=description)
        command.add_argument("context", type=Path, help="UTF-8 binary CSV file, or - for stdin")
        if name != "basis":
            command.add_argument("--given", action="append", default=[], metavar="ATTRIBUTE",
                                 help="premise attribute (repeat for a set, omit for the empty set)")
        if name == "check":
            command.add_argument("--want", action="append", default=[], metavar="ATTRIBUTE",
                                 help="conclusion attribute (repeat for a set, omit for the empty set)")
    try:
        result = run(parser.parse_args())
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"premise-vault: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
