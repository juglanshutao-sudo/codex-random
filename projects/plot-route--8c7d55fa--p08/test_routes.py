import copy
from itertools import permutations, product
import math
import random
import unittest
from planner import read_job, solve, measure


def make_doc(groups, finish=None):
    return {
        "format": "plot-route/1", "title": "test", "page_mm": [200, 140],
        "start_mm": [6, 5], "finish_mm": finish,
        "layers": [
            {"id": f"pen{i}", "color": "#17394a", "width_mm": 0.4,
             "strokes": [{"id": f"s{i}-{j}", "points": p, "locked": lock}
                         for j, (p, lock) in enumerate(rows)]}
            for i, rows in enumerate(groups)]}


def brute(doc):
    """Independent full permutation x direction product. Uses raw JSON only."""
    candidates = []
    for layer in doc["layers"]:
        sequences = []
        for perm in permutations(layer["strokes"]):
            choices = [[s["points"]] if s["locked"] else [s["points"], list(reversed(s["points"]))] for s in perm]
            sequences.extend(product(*choices))
        candidates.append(sequences)
    costs = []
    for sequence in product(*candidates):
        at = doc["start_mm"]
        travel = 0.0
        for group in sequence:
            for points in group:
                travel += math.dist(at, points[0])
                at = points[-1]
        if doc["finish_mm"] is not None:
            travel += math.dist(at, doc["finish_mm"])
        costs.append(travel)
    return min(costs)


class PlannerTests(unittest.TestCase):
    def test_cross_layer_counterexample(self):
        doc = make_doc([[([[5, 5], [5, 6]], True), ([[9, 5], [9, 6]], False)],
                        [([[0, 6], [1, 6]], True)]])
        job = read_job(doc)
        route, method = solve(job)
        self.assertEqual(method, "exact")
        self.assertAlmostEqual(measure(job, route), 12.12310562561766)
        self.assertAlmostEqual(measure(job, route), brute(doc))

    def test_oracle(self):
        for seed in range(40):
            rng = random.Random(seed)
            rows = [[([[rng.randrange(20), rng.randrange(20)] for _ in range(3)], rng.choice((True, False)))
                     for _ in range(n)] for n in ((4, 2) if seed % 3 else (2, 1, 2))]
            doc = make_doc(rows, [0, 0] if seed % 2 else None)
            job = read_job(doc)
            for mode in ("exact", "quick"):
                route, method = solve(job, mode)
                self.assertEqual(sorted(i for i, _ in route), list(range(len(job.strokes))))
                self.assertEqual([job.strokes[i].layer for i, _ in route], sorted(job.strokes[i].layer for i, _ in route))
                self.assertFalse(any(rev and job.strokes[i].locked for i, rev in route))
                value = measure(job, route)
                self.assertLessEqual(value, measure(job, [(i, False) for i in range(len(route))]) + 1e-8)
                if method == "exact":
                    self.assertAlmostEqual(value, brute(doc))

    def test_malformed(self):
        doc = make_doc([[([[1, 1], [2, 2]], True)]])
        for key, v in (("locked", "false"), ("points", [[1,2]]), ("points", [[1,2],[-1,2]]),
                       ("points", [[1, 2], [float("nan"), 1]]), ("locekd", True)):
            bad = copy.deepcopy(doc)
            bad["layers"][0]["strokes"][0][key] = v
            with self.assertRaises(ValueError):
                read_job(bad)
