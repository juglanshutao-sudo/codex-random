"""Independent cold evaluator for generated sheets; executable deterministic differential test."""
import argparse
import json
import operator
import random
import unittest
from collections import Counter

from sheet import Workbook


# Test language is a tuple grammar, intentionally independent of formula.py's AST.
# Leaves: exact small integer or address. Internal nodes: (operator, arguments...).
OPS = {"+":operator.add, "-":operator.sub, "*":operator.mul, "/":operator.truediv,
       ">=":operator.ge, "<":operator.lt, "=":operator.eq, "<>":operator.ne}
CELLS = tuple(f"{col}1" for col in "ABCDEFG")


def render(term):
    if isinstance(term, (str, int)):
        return str(term)
    op, *args = term
    if op == "IF":
        return "IF(" + ",".join(map(render, args)) + ")"
    if op == "neg":
        return "(-" + render(args[0]) + ")"
    return "(" + render(args[0]) + op + render(args[1]) + ")"


def raw(term):
    if term is None or isinstance(term, int):
        return term
    return "=" + render(term)


class CellError(Exception):
    pass


def full_sheet(cells):
    """Start at every defined cell with a new empty call path; no cache or old edges."""
    values, graph = {}, {}
    for root in cells:
        direct = set()

        def read(name, path):
            if name not in cells:
                raise CellError({"error":"#REF!", "cell":name})
            if name in path:
                loop = path[path.index(name):]
                # Independent canonicalization: lexicographically smallest rotation.
                variants = (loop[i:] + loop[:i] for i in range(len(loop)))
                ring = min(variants)
                raise CellError({"error":"#CYCLE!", "cycle":list(ring + (ring[0],))})
            return calc(cells[name], path + (name,))

        def calc(node, path):
            if isinstance(node, int):
                return float(node)
            if isinstance(node, str):
                if path == (root,):
                    direct.add(node)
                return read(node, path)
            op, *args = node
            left = calc(args[0], path)
            if op == "IF":
                return calc(args[1 if left != 0 else 2], path)
            if op == "neg":
                return -left
            right = calc(args[1], path)
            if op == "/" and right == 0:
                raise CellError({"error":"#DIV/0!"})
            return float(OPS[op](left, right))

        try:
            values[root] = read(root, ())
        except CellError as exc:
            values[root] = exc.args[0]
        graph[root] = sorted(direct)
    return {"values": values, "reads": graph}


def generate(rng, depth):
    if depth == 0 or rng.random() < 0.30:
        return rng.choice((0, 1, -2, 3, *CELLS, "X9"))
    op = rng.choice(("IF", "IF", "IF", "neg", *OPS))
    size = 3 if op == "IF" else 1 if op == "neg" else 2
    return (op, *(generate(rng, depth-1) for _ in range(size)))


def edges(graph):
    return {(cell, src) for cell, refs in graph.items() for src in refs}


def check_seed(seed, edits):
    rng = random.Random(seed)
    cells = {cell: generate(rng, 2) for cell in CELLS}
    initial = {k: raw(v) for k, v in cells.items()}
    book = Workbook(initial)
    history = []
    previous = {"values": {}, "reads": {}}
    totals = Counter()
    for index in range(edits+1):
        if index == 0:
            trace = book.initial
        else:
            changes = {}
            for cell in rng.sample(CELLS, rng.choice((1, 1, 2, 3))):
                term = None if rng.random() < 0.14 else generate(rng, 3)
                if term is None:
                    cells.pop(cell, None)
                else:
                    cells[cell] = term
                changes[cell] = raw(term)
            history.append({"set":changes})
            trace = book.edit(changes)
        expected = full_sheet(cells)
        try:
            assert book.snapshot() == expected, (book.snapshot(), expected)
            before, after = edges(previous["reads"]), edges(expected["reads"])
            assert set(map(tuple, trace["added"])) == after - before
            assert set(map(tuple, trace["removed"])) == before - after
            evaluated = trace["evaluated"]
            assert len(evaluated) == len(set(evaluated))
            # Derive invalidation by fixed point against the oracle's OLD graph.
            dirty = set(trace["edited"])
            while True:
                new = {c for c, refs in previous["reads"].items() if dirty.intersection(refs)}
                if new <= dirty:
                    break
                dirty.update(new)
            assert dirty == set(trace["invalidated"])
            assert set(evaluated) == dirty.intersection(cells)
        except AssertionError as exc:
            example = json.dumps({"cells":initial,"edits":history})
            raise AssertionError(f"seed={seed} edit={index} replay={example}") from exc
        totals["snapshots"] += 1
        totals["full_roots"] += len(cells)
        totals["incremental_roots"] += len(trace["evaluated"])
        totals["edge_additions"] += len(trace["added"])
        totals["edge_removals"] += len(trace["removed"])
        for value in expected["values"].values():
            if isinstance(value, dict):
                totals[value["error"]] += 1
        previous = expected
    return totals


class DifferentialTests(unittest.TestCase):
    def test_fixed_seeds(self):
        for seed in range(12):
            with self.subTest(seed=seed):
                check_seed(seed, 35)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=64)
    parser.add_argument("--edits", type=int, default=75)
    args = parser.parse_args()
    if args.seeds < 1 or args.edits < 0:
        parser.error("seeds must be positive and edits nonnegative")
    total = Counter()
    for seed in range(args.seeds):
        total.update(check_seed(seed, args.edits))
    print(json.dumps({"seeds":[0,args.seeds-1],"edits_per_seed":args.edits,
                      "mismatches":0, **total}, sort_keys=True, indent=2))
