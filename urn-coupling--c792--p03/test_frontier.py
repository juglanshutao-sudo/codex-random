from fractions import Fraction as F
from itertools import permutations
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import unittest

from urn_model import Case, metrics
from urn import FIXTURES, read_cases

ROOT = FIXTURES.parent.parent


def assignment_optimum(left, right, payoff, minimum):
    """Lower envelope at a threshold, by assignment points and two-point mixtures."""
    n = len(left)
    mean = F(sum(payoff[i] for i in left) - sum(payoff[j] for j in right), n)
    best = {}
    for assignment in set(permutations(right)):
        agree = F(sum(i == j for i,j in zip(left,assignment)), n)
        var = F(sum((payoff[i]-payoff[j])**2 for i,j in zip(left,assignment)), n) - mean**2
        best[agree] = min(best.get(agree,var), var)
    candidates = [v for a,v in best.items() if a>=minimum]
    for a,x in best.items():
        for b,y in best.items():
            if a < minimum < b:
                candidates.append(x + (y-x)*(minimum-a)/(b-a))
    return min(candidates)


class FrontierTest(unittest.TestCase):
    def setUp(self):
        import urn_frontier
        self.solver = urn_frontier

    def points(self, case):
        points = self.solver.frontier(case)
        for point in points:
            self.assertEqual(list(map(sum,point.joint)), list(case.p))
            self.assertEqual(list(map(sum,zip(*point.joint))), list(case.q))
            self.assertTrue(all(v>=0 for row in point.joint for v in row))
            m = metrics(case,point.joint)
            self.assertEqual((m['agreement'],m['variance']),(point.agreement,point.variance))
        return points

    def test_analytic_segment_and_infeasible_requirement(self):
        case = read_cases(FIXTURES)[1]
        points = self.points(case)
        self.assertEqual([(p.agreement,p.variance) for p in points],[(0,F(6,25)),(F(1,5),F(16,25))])
        mid = self.solver.at_least(points,F(1,10))
        self.assertEqual((mid.agreement,mid.variance),(F(1,10),F(11,25)))
        self.assertEqual(metrics(case,mid.joint)['variance'], F(11,25))
        for bad in [F(-1,10),F(1,4)]:
            with self.assertRaises(ValueError):
                self.solver.at_least(points,bad)

    def test_three_corner_frontier(self):
        case = read_cases(ROOT/'examples/frontier-bends.json')[0]
        points = self.points(case)
        self.assertEqual([(p.agreement,p.variance) for p in points],
                         [(F(1,7),F(48,49)),(F(2,7),F(76,49)),(F(4,7),F(244,49))])
        for minimum in [F(0),F(1,7),F(2,7),F(3,7),F(4,7)]:
            opt = self.solver.at_least(points,minimum)
            self.assertEqual(opt.variance,assignment_optimum([0,2,3,3,3,4,4],[0,1,1,2,4,4,4],case.payoff,minimum))
            self.assertGreaterEqual(opt.agreement,minimum)

    def test_small_ground_truth_including_ties_and_zero_masses(self):
        rng = Random(20261201)
        for trial in range(32):
            k = rng.choice([2,3,4,5])
            n = rng.choice([3,4,5])
            left, right = [rng.choices(range(k),k=n) for _ in range(2)]
            scores = [rng.randrange(-2,3) for _ in range(k)]
            case = Case.from_dict(dict(name=str(trial),labels=list('ABCDE')[:k],
                        p=[left.count(i) for i in range(k)],q=[right.count(i) for i in range(k)],payoff=scores))
            points = self.points(case)
            last = sum(min(x,y) for x,y in zip(case.p,case.q))
            for threshold in [F(0),last/2,last]:
                got = self.solver.at_least(points,threshold)
                self.assertEqual(got.variance, assignment_optimum(left,right,scores,threshold))
                self.assertEqual(metrics(case,got.joint)['agreement'],got.agreement)
                self.assertEqual(metrics(case,got.joint)['variance'],got.variance)

    def test_degenerate_flat_objective_prefers_maximum_agreement(self):
        case = read_cases(FIXTURES)[-1]
        points = self.points(case)
        self.assertEqual([(p.agreement,p.variance) for p in points],[(F(3,4),0)])
        self.assertEqual(self.solver.at_least(points,0).agreement,F(3,4))

    def test_command_returns_exact_interpolated_plan(self):
        p = subprocess.run([sys.executable,str(ROOT/'urn.py'),'frontier','--input',
                            str(ROOT/'examples/frontier-bends.json'),'--agreement','3/7','--json'],
                           capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        doc = json.loads(p.stdout)
        self.assertEqual(doc['solution']['variance'],'160/49')
        self.assertEqual(doc['solution']['agreement'],'3/7')
        self.assertEqual(len(doc['vertices']),3)
