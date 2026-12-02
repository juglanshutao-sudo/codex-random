#!/usr/bin/env python3
"""Explore the formal concepts and implications of a binary CSV context."""
import argparse
import csv
import json
from pathlib import Path


def positions(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def labels(mask, names):
    return [names[i] for i in positions(mask)]


class Context:
    def __init__(self, attrs, objects, rows):
        self.attrs = tuple(attrs)
        self.objects = tuple(objects)
        self.rows = tuple(rows)
        self.all_attrs = (1 << len(attrs)) - 1
        self.all_objects = (1 << len(objects)) - 1
        columns = [0] * len(attrs)
        for j, row in enumerate(rows):
            for i in positions(row):
                columns[i] |= 1 << j
        self.columns = tuple(columns)

    @classmethod
    def read(cls, stream):
        reader = csv.reader(stream, strict=True)
        def records():
            try:
                yield from reader
            except csv.Error as exc:
                raise ValueError(f"line {reader.line_num}: {exc}") from exc

        records_with_locations = records()
        header = next(records_with_locations, [])
        if not header or header[0] != "object":
            raise ValueError("first column must be named object")
        attrs = header[1:]
        if any(not a.strip() for a in attrs) or len(set(attrs)) != len(attrs):
            raise ValueError("attribute names must be nonblank and unique")
        objects, rows, seen = [], [], set()
        for record in records_with_locations:
            if len(record) != len(header):
                raise ValueError(f"line {reader.line_num}: expected {len(header)} columns")
            name, *cells = record
            if not name.strip() or name in seen:
                raise ValueError(f"line {reader.line_num}: blank or duplicate object name")
            if any(value not in ("0", "1") for value in cells):
                raise ValueError(f"line {reader.line_num}: incidence must be 0 or 1")
            seen.add(name)
            objects.append(name)
            rows.append(sum(1 << i for i, value in enumerate(cells) if value == "1"))
        return cls(attrs, objects, rows)

    def extent(self, intent):
        objects = self.all_objects
        for i in positions(intent):
            objects &= self.columns[i]
        return objects

    def intent(self, extent):
        attrs = self.all_attrs
        for j in positions(extent):
            attrs &= self.rows[j]
        return attrs

    def closure(self, intent):
        return self.intent(self.extent(intent))

    def intents(self):
        current = self.closure(0)
        yield current
        while current != self.all_attrs:
            for i in reversed(range(len(self.attrs))):
                bit = 1 << i
                if current & bit:
                    continue
                prefix = current & (bit - 1)
                candidate = self.closure(prefix | bit)
                if candidate & (bit - 1) == prefix:
                    current = candidate
                    yield current
                    break
            else:
                raise RuntimeError("no lectic successor before the full intent")

    def covers(self, intent):
        candidates = {self.closure(intent | (1 << i))
                      for i in positions(self.all_attrs ^ intent)}
        return {b for b in candidates
                if not any(a != b and a & b == a for a in candidates)}

    def query(self, premise, conclusion):
        support = self.extent(premise)
        failed = support & ~self.extent(conclusion)
        return {
            "premise": labels(premise, self.attrs), "conclusion": labels(conclusion, self.attrs),
            "holds": failed == 0, "vacuous": support == 0,
            "support": labels(support, self.objects),
            "premise_closure": labels(self.intent(support), self.attrs),
            "counterexamples": [
                {"object": self.objects[j], "missing": labels(conclusion & ~self.rows[j], self.attrs)}
                for j in positions(failed)
            ],
        }

    def mask(self, names):
        mask = 0
        for name in names:
            if name not in self.attrs:
                raise ValueError(f"unknown attribute {name!r}")
            mask |= 1 << self.attrs.index(name)
        return mask


def infer(premise, implications):
    """Forward-chain attribute implications to a fixed point."""
    while True:
        before = premise
        for antecedent, added in implications:
            if antecedent & premise == antecedent:
                premise |= added
        if premise == before:
            return premise


def closure_basis(ctx):
    """Enumerate pseudo-intents in a linear extension of the subset order."""
    if len(ctx.attrs) > 12:
        raise ValueError("basis supports at most 12 attributes (exhaustive subset check)")
    basis = []
    for premise in range(1 << len(ctx.attrs)):
        if infer(premise, basis) != premise:
            continue
        conclusion = ctx.closure(premise) & ~premise
        if conclusion:
            basis.append((premise, conclusion))
    return basis


def enumerate_lattice(ctx, limit):
    intents = []
    for intent in ctx.intents():
        if len(intents) >= limit:
            raise ValueError(f"more than {limit} concepts; increase --limit to enumerate")
        intents.append(intent)
    ids = {intent: i for i, intent in enumerate(intents)}
    edges = [(i, j) for i, intent in enumerate(intents)
             for j in sorted(ids[child] for child in ctx.covers(intent))]
    return intents, edges


def export(ctx, intents, edges):
    return {
        "objects": list(ctx.objects), "attributes": list(ctx.attrs),
        "concepts": [{"id": i, "extent": labels(ctx.extent(intent), ctx.objects),
                      "intent": labels(intent, ctx.attrs)} for i, intent in enumerate(intents)],
        "covers_general_to_specific": edges,
    }


def check(ctx):
    from oracle import concept_pairs, hasse

    if len(ctx.objects) > 12 or len(ctx.attrs) > 7:
        raise ValueError("oracle accepts at most 12 objects and 7 attributes")
    rows = [[bool(row & (1 << i)) for i in range(len(ctx.attrs))] for row in ctx.rows]
    expected = concept_pairs(ctx.attrs, rows)
    intents, edges = enumerate_lattice(ctx, 128)
    as_set = [frozenset(positions(intent)) for intent in intents]
    pairs = {(frozenset(positions(ctx.extent(intent))), key)
             for intent, key in zip(intents, as_set)}
    ordered = sorted(as_set, key=lambda key: tuple(i in key for i in range(len(ctx.attrs))))
    actual_edges = {(as_set[parent], as_set[child]) for parent, child in edges}
    if len(intents) != len(expected) or pairs != expected or as_set != ordered:
        raise ValueError("oracle mismatch in concept pairs or lectic order")
    if len(edges) != len(actual_edges) or actual_edges != hasse(expected):
        raise ValueError("oracle mismatch in cover relation")
    return {"verified": True, "concepts": len(intents), "covers": len(edges),
            "object_subsets_tested": 1 << len(ctx.objects)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    lattice = sub.add_parser("lattice", help="enumerate concepts and downward covers")
    lattice.add_argument("csv", type=Path)
    lattice.add_argument("--limit", type=int, default=2000, help="maximum number of output concepts")
    query = sub.add_parser("query", help="test one implication and print every counterexample")
    query.add_argument("csv", type=Path)
    query.add_argument("--if", dest="premise", action="append", default=[], metavar="ATTR")
    query.add_argument("--then", dest="conclusion", action="append", default=[], metavar="ATTR")
    basis = sub.add_parser("basis", help="derive a nonredundant implication basis for up to 12 attributes")
    basis.add_argument("csv", type=Path)
    verify = sub.add_parser("verify", help="compare against the small-context object-subset oracle")
    verify.add_argument("csv", type=Path)
    args = parser.parse_args()
    try:
        with args.csv.open(encoding="utf-8-sig", newline="") as stream:
            ctx = Context.read(stream)
        if args.command == "query":
            result = ctx.query(ctx.mask(args.premise), ctx.mask(args.conclusion))
        elif args.command == "basis":
            result = {"attributes": list(ctx.attrs),
                      "implications": [{"if": labels(a, ctx.attrs), "add": labels(b, ctx.attrs),
                                        "support_count": ctx.extent(a).bit_count()}
                                       for a, b in closure_basis(ctx)]}
        elif args.command == "verify":
            result = check(ctx)
        else:
            if args.limit < 1:
                raise ValueError("--limit must be positive")
            result = export(ctx, *enumerate_lattice(ctx, args.limit))
    except (OSError, UnicodeError, ValueError, csv.Error) as err:
        parser.error(str(err))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
