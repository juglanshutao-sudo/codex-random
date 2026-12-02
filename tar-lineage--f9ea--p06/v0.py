"""Minimal in-memory test of the order trap in OCI opaque directories."""
import json
from itertools import permutations


def replay(lower, members):
    mask = "a/.wh..wh..opq"
    visible = {p for p in lower if mask not in members or not p.startswith("a/")}
    return sorted(visible | (set(members) - {mask}))


if __name__ == "__main__":
    lower = {"a/b/c/old", "ab/sibling"}
    members = ["a/b/c/new", "a/.wh..wh..opq"]
    expected = ["a/b/c/new", "ab/sibling"]
    cases = []
    for order in permutations(members):
        actual = replay(lower, order)
        assert actual == expected
        cases.append({"order": order, "expected": expected, "visible": actual})
    print(json.dumps(cases, indent=2))
