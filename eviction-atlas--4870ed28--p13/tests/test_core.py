from copy import deepcopy
from itertools import product
from pathlib import Path
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from obstruction import check_core, extract
from place import place


def case(slots, pairs):
    return {"slots": slots, "keys": [{"id": str(i), "at": list(p)} for i, p in enumerate(pairs)]}


def fits(pairs):
    return any(len(set(assign)) == len(assign) for assign in product(*pairs))


class MinimalCore(unittest.TestCase):
    def check_oracle(self, slots, pairs, expected):
        obj = case(slots, pairs)
        report = place(obj)
        proof = extract(obj, report, "canonical")
        self.assertTrue(check_core(obj, proof)["edge_minimal"])
        self.assertEqual(set(map(int, proof["keys"])), set(expected))
        core = [pairs[i] for i in expected]
        self.assertFalse(fits(core))
        for i in range(len(core)):
            self.assertTrue(fits(core[:i] + core[i+1:]))

    def test_multigraph_families(self):
        # Two self-loops; three parallel edges; two loops linked by a bridge;
        # two cycles sharing a vertex, with a previously accepted hanging tree.
        for slots, pairs, ids in [
            (1, [(0, 0), (0, 0)], [0, 1]),
            (2, [(0, 1)] * 3, [0, 1, 2]),
            (4, [(0, 0), (0, 1), (2, 2), (2, 3), (1, 2)], [0, 1, 2, 4]),
            (5, [(0, 1), (1, 0), (0, 2), (2, 3), (3, 4), (3, 0)], [0, 1, 2, 3, 5]),
        ]:
            with self.subTest(pairs=pairs):
                self.check_oracle(slots, pairs, ids)

    def test_nonminimal_connected_witness(self):
        obj = case(3, [(0, 1), (1, 2), (0, 0), (0, 1)])
        proof = extract(obj, place(obj))
        proof["keys"].append("1")
        proof["slots"].append(2)
        with self.assertRaisesRegex(ValueError, "叶边"):
            check_core(obj, proof)

    def test_invalid_horizon(self):
        obj = case(3, [(0, 0), (0, 0), (0, 0)])
        proof = extract(obj, place(obj))
        for field, val in [("at_key", "0"), ("keys", ["1", "2"]), ("slots", [False]),
                           ("deficit", 2), ("keys", ["1", "1"]), ("at_key", None)]:
            altered = deepcopy(proof)
            altered[field] = val
            with self.subTest(field=field, val=val), self.assertRaises(ValueError):
                check_core(obj, altered)

    def test_feasible_input(self):
        obj = case(2, [(0, 1), (1, 0)])
        with self.assertRaisesRegex(ValueError, "成功报告"):
            extract(obj, place(obj))


if __name__ == "__main__":
    unittest.main()
