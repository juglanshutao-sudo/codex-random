"""Enumerate every simultaneous 2×2 target triple and every possible solid."""
from itertools import product
import unittest
from hull import carve, dimensions
from inspect_obj import inspect
from mesh import surface_obj

VIEWS = ["front", "right", "top"]
CELLS = list(product(range(2), repeat=3))


def rays(cell):
    x, y, z = cell
    return (2*(1-z)+x, 4 + 2*(1-z)+y, 8 + 2*(1-y)+x)


def masks(bits):
    drawing = {}
    for view_index, view in enumerate(VIEWS):
        offset = 4*view_index
        sequence = "".join("#" if bits & (1 << i) else "." for i in range(offset, offset+4))
        drawing[view] = [sequence[:2], sequence[2:]]
    return drawing


def census():
    exact = {}
    for state in range(256):
        solid = {cell for i, cell in enumerate(CELLS) if state & (1 << i)}
        shadow = 0
        for cell in solid:
            for ray in rays(cell):
                shadow |= 1 << ray
        exact.setdefault(shadow, set()).update(solid)
    for target in range(4096):
        result = carve(masks(target))
        assert (not result.missing) == (target in exact), target
        if target in exact:
            assert result.cells == exact[target], target
        wanted_missing = set()
        for bit in range(12):
            if not target & (1 << bit):
                continue
            ray_cells = [c for c in CELLS if bit in rays(c)]
            if any(all(target & (1 << i) for i in rays(c)) for c in ray_cells):
                continue
            wanted_missing.add((VIEWS[bit//4], (bit%4)//2, bit%2))
        assert {(d["view"], d["row"], d["column"]) for d in result.missing} == wanted_missing, target
        for item in result.missing:
            a, b = item["permitted"].values()
            assert set(a).isdisjoint(b), item
    return len(exact)


class OracleTests(unittest.TestCase):
    def test_exhaustive_triples(self):
        actual = census()
        self.assertGreater(actual, 0)
        self.assertLess(actual, 256)

    def test_empty_solid(self):
        result = carve(dict(front=[".."], right=["."], top=[".."]))
        checked = inspect(surface_obj(result.cells), result.size)
        self.assertEqual(checked["faces"], 0)
        self.assertFalse(checked["closed_two_manifold"])
        self.assertFalse(result.missing)

    def test_invalid_masks(self):
        for drawing in [None, [], {}, dict(front=["##", "#"], right=["#", "#"], top=["##"]),
                        dict(front=["#"], right=["."], top=[".."]),
                        dict(front=["?"], right=["#"], top=["#"])]:
            with self.subTest(drawing=drawing), self.assertRaises(ValueError):
                dimensions(drawing)

if __name__ == "__main__":
    count = census()
    print(f"256 solids tested; 4096 shadow triples; {count} feasible, {4096-count} incompatible")
