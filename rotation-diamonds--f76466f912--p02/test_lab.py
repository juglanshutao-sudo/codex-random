import copy
import itertools
import json
import unittest

from engine import explore, intervene, replay, validate
from lab import EXAMPLE, checked, compare, sweep


class LatticeTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(EXAMPLE.read_text())

    def test_diamond_and_chain(self):
        base = checked(self.case)
        changed = intervene(self.case,"left",0,1)
        chain = checked(changed)
        effect = compare(self.case,changed,base,chain)
        self.assertEqual((base["paths"],chain["paths"]),(2,1))
        self.assertEqual(len(effect["retained"]),2)
        self.assertEqual(effect["removed"],{"1032":[(0,0)]})
        a,b = base["diamonds"][0]["first"]
        self.assertEqual(replay(base,[a,b])[-1],replay(base,[b,a])[-1])
        first, second = chain["precedes"][0]
        self.assertEqual(replay(chain,[first,second]),["3012","3210","1230"])
        with self.assertRaises(ValueError):
            replay(chain,[second])

    def test_all_size_two_profiles(self):
        rows = list(itertools.permutations(range(2)))
        for profile in itertools.product(rows, repeat=4):
            left, right = profile[:2], profile[2:]
            checked({"left":list(map(list,left)),"right":list(map(list,right))})

    def test_singleton_and_invalid(self):
        self.assertEqual(checked({"left":[[0]],"right":[[0]]})["paths"],1)
        for wrong in (None, {}, {"left":[],"right":[]},{"left":[[True]],"right":[[0]]},
                      {"left":[[1,1],[0,1]],"right":[[0,1],[0,1]]}):
            with self.assertRaises(ValueError):
                validate(wrong)
        for side,person,pos in (("left",0,-1),("left",0,3),("left",4,0),("x",1,1)):
            with self.assertRaises(ValueError):
                intervene(self.case,side,person,pos)

    def test_neighborhood_and_mismatched_covers(self):
        from oracle import verify
        self.assertEqual(len(sweep(self.case)),24)
        graph = explore(self.case)
        graph["edges"].pop()
        with self.assertRaises(RuntimeError):
            verify(self.case,graph)

    def test_independent_tamper_rejection(self):
        from oracle import verify
        graph = checked(self.case)
        for path, replacement in [
                (("edges", 0, "rotation"), "0:0>0"), (("states", 0), graph["states"][1]),
                (("precedes",), [graph["rotations"]]), (("paths",), True),
                (("paths",), 37), (("diamonds", 0, "end"), "0000"),
                (("diamonds", 0, "first"), list(reversed(graph["rotations"]))),
                (("rotations",), []), (("start",), "0000"), (("end",), "0000"),
                (("oracle", "covers"), 17)]:
            altered = copy.deepcopy(graph)
            node = altered
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] = replacement
            with self.subTest(path=path), self.assertRaises(RuntimeError):
                verify(self.case, altered)

    def test_cube_and_constrained_product(self):
        from audit_routes import audit
        for name, counts in (("cube", (8,6,6,36)), ("chain-product", (6,2,3,9))):
            graph = checked(json.loads((EXAMPLE.parent / (name+".json")).read_text()))
            result = audit(graph)
            fields = ("stable_matchings","local_squares","full_paths","certified_pairs")
            self.assertEqual(tuple(result[k] for k in fields), counts)

    def test_route_errors_and_degenerate_square(self):
        from routes import connect, positions_to_moves, verify_route
        graph = checked(self.case)
        a,b = graph["rotations"]
        cert = connect(graph,[a,b],[b,a])
        cert["steps"][0]["new_middle"] = cert["steps"][0]["old_middle"]
        with self.assertRaises(ValueError):
            verify_route(graph,cert)
        with self.assertRaises(ValueError):
            connect(graph,[a],[a,b])
        with self.assertRaises(ValueError):
            positions_to_moves(graph,[-1,1])
        singleton = checked({"left":[[0]],"right":[[0]]})
        cert = connect(singleton,[],[])
        self.assertEqual(verify_route(singleton,cert)["swaps"],0)


if __name__ == "__main__":
    unittest.main()
