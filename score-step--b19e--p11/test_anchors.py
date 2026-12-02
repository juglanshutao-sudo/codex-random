import itertools
import math
import unittest
from alignment import BASELINE, decode
from test_score_step import paths, take


def walk(path):
    s = p = 0
    result = []
    for op in path:
        s += op != "I"
        p += op != "D"
        result.append((s if op != "I" else None, p if op != "D" else None))
    return result


class ConditionedInference(unittest.TestCase):
    def test_conditional_probability_against_explicit_path_enumeration(self):
        rec = take([60,64,62],[61,64,62])
        all_paths = {}
        for path in paths(3,3):
            route = walk(path)
            loss = sum(i is None or j is None or rec["score"][i-1][0] != rec["performance"][j-1][0] for i,j in route)
            all_paths[path] = (route,math.exp(-loss))
        anchors = list(itertools.product(range(1,4),repeat=2))
        cases = [(pair,) for pair in anchors]
        cases += [(a,b) for a in anchors for b in anchors if a[0]<b[0] and a[1]<b[1]]
        for constraints in cases:
            with self.subTest(constraints=constraints):
                filtered = {p:(route,w) for p,(route,w) in all_paths.items() if set(constraints)<=set(route)}
                total = sum(w for route,w in filtered.values())
                out = decode(rec,BASELINE,constraints)
                self.assertIn(out["path"],filtered)
                self.assertAlmostEqual(out["path_posterior"],max(w for route,w in filtered.values())/total)
                for row in out["rows"]:
                    pair = row["score_id"],row["performance_id"]
                    mass = sum(w for route,w in filtered.values() if pair in route)/total
                    self.assertAlmostEqual(row["posterior"],mass)

    def test_invalid_anchor_lists(self):
        rec = take([60,61],[62,63])
        for anchors in [[(0,1)],[(1,3)],[(1,1),(1,2)],[(1,2),(2,1)]]:
            with self.assertRaisesRegex(ValueError,"anchors"):
                decode(rec,BASELINE,anchors)
