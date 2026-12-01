"""Independent checks of the exact feasible polygon, including degenerate faces."""
import itertools
import json
import random
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path

from spoke import parameter_intervals


def vertices(points, error):
    # Use the original inequalities directly. Enumerate all intersections of
    # two of their bounding lines, including the two coordinate axes.
    inequalities = [(-1, 0, Fraction(0)), (0, -1, Fraction(0))]
    for x, y in points:
        inequalities.extend([(1, x, y/(1-error)**2), (-1, -x, -y/(1+error)**2)])
    found = []
    for (a,b,c), (d,e,f) in itertools.combinations(inequalities, 2):
        det = a*e-b*d
        if det:
            t, slope = (c*e-b*f)/det, (a*f-c*d)/det
            if all(i*t+j*slope <= k for i,j,k in inequalities):
                found.append((t,slope))
    return found


class IntervalOracleTests(unittest.TestCase):
    def test_rational_vertices(self):
        rng = random.Random(446713)
        seen = set()
        for i in range(160):
            xs = sorted(n*n for n in rng.sample(range(1,10),rng.randint(2,5)))
            intercept = Fraction(rng.choice([0,5,100]))
            slope = rng.choice([Fraction(0),Fraction(1,10**20),Fraction(-1,10**20),Fraction(2)])
            error = rng.choice([Fraction(0),Fraction(1,100),Fraction(1,10**17)])
            points = []
            for x in xs:
                y = max(Fraction(1,10**25),intercept+slope*x)
                if i%3:
                    y *= (1+error*rng.choice([-2,-1,0,1,2]))**2
                points.append((x,y))
            oracle = vertices(points,error)
            answer = parameter_intervals(Fraction(1),points,error)
            seen.add(answer['status'])
            self.assertEqual(bool(oracle),answer['status']=='feasible')
            if oracle:
                for j,k in enumerate(['tension_N','pi_squared_times_rigidity_N_m2']):
                    vals = [v[j] for v in oracle]
                    self.assertEqual([min(vals),max(vals)],list(map(Fraction,answer['exact_bounds'][k])))
                self.assertEqual(any(s == 0 for _,s in oracle),answer['zero_rigidity_possible'])
        self.assertEqual(seen,{'feasible','no_nonnegative_solution'})

    def test_cli_retains_sub_float_decimal_input(self):
        sub_float = '200.00000000000000000000000001'
        self.assertEqual(float(sub_float),200.)
        cli = [sys.executable,'-B',str(Path(__file__).with_name('spoke.py')),
               '--length','.24','--mu','.02','--modes','1','2','--hz','100',sub_float,
               '--relative-hz-bound','0']
        answer = json.loads(subprocess.check_output(cli,text=True))
        self.assertGreater(answer['rigidity_N_m2'],0)
        self.assertFalse(answer['bounded_error_intervals']['zero_rigidity_possible'])


if __name__=='__main__':
    unittest.main()
