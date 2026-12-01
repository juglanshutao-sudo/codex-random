from fractions import Fraction
from itertools import product
import math
import unittest

from model import fit, read_rows
from pathlib import Path


class BoundsTests(unittest.TestCase):
    def test_crossed_counterexample(self):
        rows = read_rows(Path(__file__).parent/'fixtures/crossed-ambiguous.csv')
        answer = fit(rows, Fraction(4,5))
        self.assertEqual((answer['status'],answer['km']),('crossed',2))
        self.assertEqual(answer['sample_quantile_bounds'],dict(rank=5,lower=1,upper=None))
        for d in (1,9,10**9):
            world = [d]*5+[2]
            self.assertEqual([min(d,c) for d,(_,c) in zip(world,rows)], [s for s,_ in rows])
            self.assertEqual(sorted(world)[4], d)

    def test_bounds_against_every_completion_up_to_limit(self):
        # 3 observed days, six possible sale/cap pairs, and four target levels.
        # Raising the finite cap on latent completions changes the boundary only
        # when arbitrarily large quantiles are compatible with the observed rows.
        pairs = [(0,0),(0,1),(1,1),(1,2),(2,2),(2,3)]
        for rows in product(pairs,repeat=3):
            for p in [Fraction(1,4),Fraction(1,2),Fraction(2,3),Fraction(3,4)]:
                rank = math.ceil(p*len(rows))
                bounds = fit(rows,p)['sample_quantile_bounds']
                for limit in (3,5):
                    options = [[s] if s<c else range(s,limit+1) for s,c in rows]
                    possible = {sorted(world)[rank-1] for world in product(*options)}
                    upper = limit if bounds['upper'] is None else bounds['upper']
                    self.assertEqual(possible,set(range(bounds['lower'],upper+1)))
