"""Independent grid-state BFS (no point metric) for tiny orders and error cases."""
from collections import deque
import json
from pathlib import Path
import unittest

from aisle import Closure, SOLVERS, Warehouse, exact, route_record
from experiment import case

HERE = Path(__file__).resolve().parent


def walking_oracle(obj):
    grid, depot = obj["grid"], tuple(obj["depot"])
    at = {tuple(point): 1 << i for i, point in enumerate(obj["picks"])}
    full = (1 << len(at)) - 1
    seen = {(depot, 0)}
    queue = deque([(depot, 0, 0)])
    while queue:
        (x, y), mask, cost = queue.popleft()
        if (x, y) == depot and mask == full:
            return cost
        for a, b in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= b < len(grid) and 0 <= a < len(grid[0]) and grid[b][a] == ".":
                state = ((a, b), mask | at.get((a, b), 0))
                if state not in seen:
                    seen.add(state)
                    queue.append((*state, cost + 1))
    return None


class PlanChecks(unittest.TestCase):
    def test_direct_walk_oracle(self):
        sample = json.loads((HERE / "examples/short-order.json").read_text())
        for obj in [sample, case("middle", 97, 4), case("ends", 42, 4),
                    {"grid": ["...."], "depot": [0, 0], "picks": [[3, 0], [1, 0]]},
                    {"grid": ["."], "depot": [0, 0], "picks": []}]:
            with self.subTest(obj=obj):
                c = Closure(Warehouse.parse(obj))
                r = route_record(c, "exact", *exact(c.dist))
                self.assertEqual(r["steps"], walking_oracle(obj))

    def test_errors(self):
        invalid = [dict(grid=["..", "."], picks=[]), dict(grid=["."], picks=[[True, 0]]),
                   dict(grid=["."], picks=[[0, 0]]), dict(grid=["."], picks=[[2, 2]]),
                   dict(grid=["#."], picks=[])]
        for item in invalid:
            with self.assertRaises(ValueError):
                Warehouse.parse(dict(depot=[0, 0], **item))
        with self.assertRaisesRegex(ValueError, "unreachable"):
            Closure(Warehouse.parse(json.loads((HERE / "examples/unreachable.json").read_text())))
        with self.assertRaisesRegex(ValueError, "at most"):
            exact([[0] * 18] * 18)

    def test_empty_and_single(self):
        for obj, expected in [({"grid": [".."], "picks": []}, 0),
                              ({"grid": [".."], "picks": [[1, 0]]}, 2)]:
            c = Closure(Warehouse.parse(dict(depot=[0, 0], **obj)))
            for name, solve in SOLVERS.items():
                self.assertEqual(route_record(c, name, *solve(c.dist))["steps"], expected)

    def test_shared_inputs(self):
        small = case("middle", 201, 8)["picks"]
        self.assertEqual(small, case("ends", 201, 12)["picks"][:8])


if __name__ == "__main__":
    unittest.main()
