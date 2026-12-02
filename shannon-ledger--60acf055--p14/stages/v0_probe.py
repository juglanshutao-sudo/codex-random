"""Small V0 experiment: reduce three hand-specified truth functions and count from edges."""
from itertools import product


def probe(names, predicate):
    table = {}
    nodes = {}

    def build(prefix):
        if len(prefix) == len(names):
            return int(predicate(dict(zip(names, prefix))))
        low, high = (build(prefix + (bit,)) for bit in (0, 1))
        if low == high:
            return low
        signature = len(prefix), low, high
        if signature not in table:
            index = len(nodes) + 2
            table[signature] = index
            nodes[index] = signature
        return table[signature]

    def count(node, start):
        if node < 2:
            return node << (len(names) - start)
        level, low, high = nodes[node]
        return (count(low, level + 1) + count(high, level + 1)) << (level - start)

    root = build(())
    truth = sum(predicate(dict(zip(names, row))) for row in product((0, 1), repeat=len(names)))
    assert count(root, 0) == truth
    return root, len(nodes), truth


if __name__ == "__main__":
    for name, variables, predicate in [
        ("offset-gaps", "abcde", lambda v: v["b"] ^ v["d"]),
        ("constant", "abcde", lambda v: True),
        ("empty-universe", "", lambda v: True),
    ]:
        root, nodes, models = probe(variables, predicate)
        print(f"{name}: root={root} decisions={nodes} truth_models={models} edge_count={models}")
