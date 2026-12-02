"""A finite-model risk probe for the boundary between let and lambda.

Enumerate each use's assignment to a single formal variable. A quantified
variable gets a private assignment per use. A captured variable shares one.
"""
from itertools import product


def solutions(uses, quantified):
    universe = ("Int", "Bool")
    width = len(uses) if quantified else 1
    for choices in product(universe, repeat=width):
        assigned = choices if quantified else choices * len(uses)
        if assigned == uses:
            yield choices


def probe():
    queries = [
        (("Int", "Bool"), True, [("Int", "Bool")]),
        (("Int", "Bool"), False, []),
        (("Bool", "Bool"), False, [("Bool",)]),
    ]
    for types, quantified, answer in queries:
        actual = list(solutions(types, quantified))
        assert actual == answer
        print(f"uses={types}, quantified={quantified}, assignments={actual}")


if __name__ == "__main__":
    probe()
