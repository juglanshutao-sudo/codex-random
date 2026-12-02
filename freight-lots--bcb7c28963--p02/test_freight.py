"""Small independent certificates for the capacitated, optional-flow model."""
import itertools
import random
import unittest

from freight import solve, check_case, score


def oracle(case):
    """Enumerate arc flows; recompute the objective independently of production."""
    supply, demand, penalty, routes = (case[k] for k in ("supply", "demand", "penalty", "routes"))
    optimum = sum(x * p for x, p in zip(demand, penalty))
    for amounts in itertools.product(*(range(1 + route[2]) for route in routes)):
        sent, received = [0] * len(supply), [0] * len(demand)
        transport = 0
        for (i, j, _, setup, unit), q in zip(routes, amounts):
            sent[i] += q
            received[j] += q
            transport += setup * (q > 0) + unit * q
        if any(a > b for a, b in zip(sent, supply)) or any(a > b for a, b in zip(received, demand)):
            continue
        cost = transport + sum((d - n) * p for d, n, p in zip(demand, received, penalty))
        optimum = min(optimum, cost)
    return optimum


THRESHOLD = dict(supply=[3], demand=[3], penalty=[5], routes=[[0, 0, 3, 6, 2]])
CONFLICT = dict(supply=[4, 3], demand=[4, 3], penalty=[6, 7],
                routes=[[0, 0, 4, 1, 1], [0, 1, 3, 0, 1], [1, 0, 3, 0, 1]])


class FreightTests(unittest.TestCase):
    def test_opening_threshold(self):
        self.assertEqual([solve(THRESHOLD, p)["total"] for p in ("none", "unit", "batch", "exact")],
                         [15, 15, 12, 12])

    def test_exact_service_fraction_and_first_route_choices(self):
        case = dict(supply=[1], demand=[10**17], penalty=[2], routes=[[0, 0, 1, 0, 1]])
        self.assertEqual(solve(case, "exact")["fill_rate"], 1e-17)
        self.assertEqual(solve(CONFLICT, "multistart")["total"], 8)
        self.assertEqual(solve(THRESHOLD, "multistart")["total"], 12)

    def test_network_conflict(self):
        self.assertEqual(solve(CONFLICT, "batch")["total"], 26)
        self.assertEqual(solve(CONFLICT, "exact")["total"], 8)

    def test_oracle(self):
        rng = random.Random(702)
        for seed in range(40):
            case = dict(supply=[rng.randrange(4) for _ in range(2)],
                        demand=[rng.randrange(4) for _ in range(2)],
                        penalty=[rng.randrange(8) for _ in range(2)],
                        routes=[[i, j, rng.randrange(3), rng.randrange(7), rng.randrange(4)]
                                for i in range(2) for j in range(2) if rng.random() < .8])
            with self.subTest(seed=seed):
                self.assertEqual(solve(case, "exact")["total"], oracle(case))

    def test_no_routes_and_no_demand(self):
        base = dict(supply=[2], demand=[3], penalty=[4], routes=[])
        self.assertEqual(solve(base, "exact")["total"], 12)
        self.assertIsNone(solve(dict(base, demand=[0]), "batch")["fill_rate"])

    def test_validation(self):
        for bad in [dict(THRESHOLD, supply=[True]), dict(THRESHOLD, routes=THRESHOLD["routes"] * 2),
                    dict(THRESHOLD, routes=[[0, 1, 1, 1, 1]]), dict(THRESHOLD, penalty=[])]:
            with self.assertRaises(ValueError):
                check_case(bad)
        for flow in [[4], [-1], [], [0.2]]:
            with self.assertRaises(ValueError):
                score(THRESHOLD, flow)

    def test_tie_break(self):
        case = dict(supply=[1], demand=[1, 1], penalty=[6, 6],
                    routes=[[0, 1, 1, 0, 1], [0, 0, 1, 0, 1]])
        self.assertEqual(solve(case, "unit")["shipments"], [[0, 0, 1]])


if __name__ == "__main__":
    unittest.main()
