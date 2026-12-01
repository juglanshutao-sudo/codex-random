import itertools
import math
import unittest
from calibration import calibrate, predict


def oracle(values, weights):
    """Exhaust all contiguous partitions; minimize the weighted primal objective."""
    best = math.inf
    for boundaries in itertools.product([False, True], repeat=len(values)-1):
        starts = [0] + [i+1 for i, cut in enumerate(boundaries) if cut] + [len(values)]
        candidate = []
        for a, b in zip(starts, starts[1:]):
            avg = sum(y*w for y,w in zip(values[a:b], weights[a:b]))/sum(weights[a:b])
            candidate.extend([avg]*(b-a))
        if sorted(candidate) == candidate:
            best = min(best, sum(w*(p-y)**2 for w,p,y in zip(weights,candidate,values)))
    return best


class CalibrationTests(unittest.TestCase):
    def test_oracle(self):
        weights = [1,3,2,4,1]
        for ys in itertools.product([-2,0,3], repeat=5):
            rows = [(i,y) for i,y in enumerate(ys) for _ in range(weights[i])]
            audit = []
            levels, models, blocks = calibrate(reversed(rows),audit=audit)
            self.assertTrue(all(b['prefix_nonnegative'] and b['mass_balanced'] for b in audit))
            fit = models['pava']
            self.assertEqual(levels,list(range(5)))
            self.assertEqual(fit,sorted(fit))
            self.assertEqual(sum(b.count for b in blocks),len(rows))
            self.assertAlmostEqual(sum(w*(p-y)**2 for w,p,y in zip(weights,fit,ys)),oracle(ys,weights))
    def test_cancellation_and_extremes(self):
        import sys
        for rows in [[(0,1e16),(1,1.),(2,-1e16)], [(0,1e16),(0,1.),(1,-1e16)]]:
            _, models, blocks = calibrate(rows)
            self.assertEqual(len(blocks),1)
            self.assertEqual(models["pava"], [1/3]*len(models["pava"]))
        top = sys.float_info.max
        self.assertEqual(calibrate([(0,top),(0,top)])[1]["means"],[top])
        tiny = math.ulp(0.)
        levels, models, _ = calibrate([(4,tiny),(4,2*tiny)])
        self.assertEqual(models["means"],[2*tiny])  # tie to even
        self.assertEqual(calibrate([(0,top),(1,-top)])[1]["pava"],[0.,0.])

    def test_prediction(self):
        for x,want in [(-9,2),(0,2),(3,5),(6,8),(10,8)]:
            self.assertEqual(predict([0,6],[2,8],x),want)
        self.assertEqual(predict([-1e308,1e308],[0,2],0),1)
    def test_bad_rows(self):
        for rows in [[],[(0,math.nan)],[(math.inf,1)]]:
            with self.assertRaises(ValueError):
                calibrate(rows)

if __name__ == '__main__':
    unittest.main()
