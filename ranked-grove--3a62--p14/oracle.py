"""Small independent reference algorithms over the raw JSON schema."""
from itertools import product
import json
from pathlib import Path


def run_term(machine, tree):
    symbol, children = tree
    states = [run_term(machine, child) for child in children]
    return next((out for op, args, out in machine["rules"]
                 if op == symbol and args == states), None)


def partitions(total, slots):
    if slots == 0:
        if total == 0:
            yield ()
        return
    for head in range(1, total - slots + 2):
        for tail in partitions(total - head, slots - 1):
            yield (head,) + tail


def enumerate_trees(alphabet, max_nodes):
    layers = {0: []}
    for size in range(1, max_nodes + 1):
        layer = []
        for symbol, rank in alphabet.items():
            for split in partitions(size - 1, rank):
                for children in product(*(layers[n] for n in split)):
                    layer.append((symbol, children))
        layers[size] = layer
        yield size, layer


def show_tree(tree):
    sym, children = tree
    return sym + ("(" + ",".join(map(show_tree, children)) + ")" if children else "")


def oracle_layers(case, limit):
    report = []
    for size, trees in enumerate_trees(case["alphabet"], limit):
        different = []
        for tree in trees:
            accepted = [run_term(case[side], tree) in case[side]["final"]
                        for side in ("left", "right")]
            if accepted[0] != accepted[1]:
                different.append(show_tree(tree))
        report.append({"nodes": size, "tested": len(trees), "different": different})
    return report


def closure_by_height(case):
    # Synchronous height rounds, direct table scans, no costs or backpointers.
    reached = set()
    while True:
        old = reached.copy()
        for op, rank in case["alphabet"].items():
            for children in product(old, repeat=rank):
                parent = []
                for i, side in enumerate(("left", "right")):
                    args = [pair[i] for pair in children]
                    dest = next((out for sym, states, out in case[side]["rules"]
                                 if sym == op and args == states), None)
                    parent.append(dest)
                reached.add(tuple(parent))
        if reached == old:
            return reached


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    case = json.loads((here / "examples/assignment.json").read_text())
    report = oracle_layers(case, 4)
    assert [r["different"] for r in report] == [[], [], [], ["program(assign(number,variable))"]]
    print(json.dumps(report, indent=2))
