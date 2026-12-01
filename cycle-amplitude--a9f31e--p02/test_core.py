import random
import unittest
from decimal import Decimal as D

from rainflow_core import extract, measured, proxy, reversals


def cycles(values, step=0):
    return list(extract(measured(map(lambda x: D(str(x)), values), D(str(step)))))


class CoreTests(unittest.TestCase):
    def test_published_example(self):
        result = cycles([-2, 1, -3, 5, -1, 3, -4, 4, -2])
        self.assertEqual([(c.count, c.span, c.mean, c.start, c.end) for c in result],
                         [(0.5,3,-0.5,0,1),(0.5,4,-1,1,2),(1,4,1,4,5),
                          (0.5,8,1,2,3),(0.5,9,0.5,3,6),(0.5,8,0,6,7),
                          (0.5,6,1,7,8)])

    def test_boundaries(self):
        for data in ([], [2], [2, 2, 2]):
            self.assertEqual(cycles(data), [])
        c, = cycles([0, 0, 1, 2, 2])
        self.assertEqual((c.start, c.end, c.count), (0, 4, 0.5))
        self.assertEqual(list(reversals([0,1,1,0,0])), [(0,0),(1,1),(4,0)])

    def test_half_even_decimal_thresholds(self):
        data = map(D, ["-0.3","-0.1","0.1","0.3"])
        self.assertEqual(list(measured(data,D(".2"))),list(map(D,["-.4","0","0",".4"])))

    def test_just_off_half_grid(self):
        # These literals differ at digits beyond the default Decimal context.
        samples = list(map(D, ["0.500000000000000000000000000001",
                               "-0.500000000000000000000000000001",
                               "1.499999999999999999999999999999",
                               "-1.499999999999999999999999999999"]))
        self.assertEqual(list(measured(samples, D(1))), list(map(D, ["1","-1","1","-1"])))

    def test_fine_grid_at_large_origin(self):
        origin = D("100.000000000000000000000000000001")
        step = D("0.000000000000000000000000000002")
        data = list(map(D, ["100.000000000000000000000000000002",
                            "100.0000000000000000000000000000020000000000001",
                            "100.000000000000000000000000000000",
                            "99.9999999999999999999999999999999999999999999"]))
        self.assertEqual(list(measured(data, step, origin)),
                         [origin, D("100.000000000000000000000000000003"),
                          origin, D("99.999999999999999999999999999999")])

    def test_conservation(self):
        rng = random.Random(781)
        for _ in range(80):
            x = [D(rng.randrange(-8,9)) for _ in range(rng.randrange(1,100))]
            events = list(extract(x))
            self.assertEqual(sum(c.count for c in events), (len(list(reversals(x)))-1)/2)
            variation = sum(abs(b-a) for a,b in zip(x,x[1:]))
            self.assertEqual(sum(c.span * int(2*c.count) for c in events), variation)
            self.assertEqual(proxy(events,3),proxy(list(extract([-v for v in x])),3))

    def test_counterexamples(self):
        for peak, sign in [(0.49,-1),(0.51,1)]:
            raw, coarse = cycles([0, peak, 0]), cycles([0, peak, 0],1)
            self.assertGreater(sign*(proxy(coarse,5)-proxy(raw,5)),0)


if __name__ == "__main__":
    unittest.main()
