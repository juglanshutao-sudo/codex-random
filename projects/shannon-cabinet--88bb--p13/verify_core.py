"""Exhaustive small-domain oracles; run with python3 verify_core.py."""
from itertools import permutations, product
import operator

from robdd import Manager


def from_table(manager, values, level=0):
    if len(values) == 1:
        return values[0]
    middle = len(values) // 2
    return manager.node(level, from_table(manager, values[:middle], level + 1),
                        from_table(manager, values[middle:], level + 1))


def verify():
    ops = {"&": operator.and_, "|": operator.or_, "^": operator.xor,
           "->": lambda a, b: int(not a or b), "<->": lambda a, b: int(a == b)}
    checked = 0
    for order in permutations("abc"):
        manager = Manager(order)
        assignments = list(product(range(2), repeat=3))
        roots = set()
        for values in product(range(2), repeat=8):
            root = from_table(manager, values)
            assert manager.count(root) == sum(values)
            rebuilt = 0
            for bits, expected in zip(assignments, values):
                assignment = dict(zip(order, bits))
                assert manager.evaluate(root, assignment) == expected
                if expected:
                    term = 1
                    for name, bit in assignment.items():
                        literal = manager.node(manager.levels[name], 1 - bit, bit)
                        term = manager.apply("&", term, literal)
                    rebuilt = manager.apply("|", rebuilt, term)
            assert root == rebuilt
            witness = manager.witness(root)
            assert (witness is not None) == bool(sum(values))
            if witness is not None:
                assert tuple(witness.values()) == assignments[values.index(1)]
            roots.add(root)
        assert len(roots) == 256
    manager = Manager(["a", "b"])
    tables = list(product(range(2), repeat=4))
    roots = [from_table(manager, values) for values in tables]
    for i, j in product(range(16), repeat=2):
        for symbol, op in ops.items():
            expected = tuple(op(a, b) for a, b in zip(tables[i], tables[j]))
            assert manager.apply(symbol, roots[i], roots[j]) == from_table(manager, expected)
            checked += 1
    print("256 three-variable functions × 6 orders: canonical DNF roots, counts, all rows, first witness verified")
    print(f"{checked} binary applications on every pair of two-variable functions verified")


if __name__ == "__main__":
    verify()
