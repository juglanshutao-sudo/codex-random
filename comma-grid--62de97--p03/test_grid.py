import math
import unittest
from fractions import Fraction as F
from grid import HERE, dot, experiment, monzo, read_palette, sweep

P = read_palette(HERE/'intervals.csv')


class TuningTests(unittest.TestCase):
    def test_interval_factorization_and_product(self):
        for a in range(-5, 6):
            for b in range(-3, 4):
                for c in range(-2, 3):
                    r = F(2)**a * F(3)**b * F(5)**c
                    self.assertEqual(monzo(r), (a,b,c))
        with self.assertRaises(ValueError):
            monzo(F(7,6))

    def test_analytic_oracle(self):
        # 4a-b=4N forces the mapping of 5 once that of 3 is chosen.
        for n in range(1,73):
            r=experiment(n,2,F(81,80),P)
            a0,b0=(round(n*math.log2(k)) for k in (3,5))
            allowed={(n,a,4*(a-n)) for a in range(a0-2,a0+3) if abs(4*(a-n)-b0)<=2}
            self.assertEqual(allowed,{tuple(x['val']) for x in r['candidates']})
            scores=[]
            for v in allowed:
                es=[round(1.2e9*(dot(v,monzo(x))/n-math.log2(x))) for x,_ in P]
                scores.append((max(map(abs,es)), sum(e*e for e in es),v))
            chosen=r['methods'][-1]
            self.assertEqual((chosen['max_weighted_microcents'],chosen['weighted_sse'],
                              tuple(chosen['val'])), min(scores))

    def test_controls(self):
        r=experiment(31,0,F(81,80),P)
        self.assertEqual(r['methods'][0]['comma_steps'],1)
        self.assertEqual(r['methods'][1]['comma_steps'],0)
        self.assertEqual(r['methods'][1]['val'],r['methods'][2]['val'])
        self.assertEqual(experiment(22,0,F(81,80),P)['feasible'],0)
        self.assertEqual(experiment(12,2,F(2),P)['feasible'],0)
        self.assertEqual(experiment(12,2,F(1),P)['feasible'],25)
        for f in (F(80,81),F(81,80)):
            self.assertEqual(experiment(12,2,f,P)['methods'][-1]['val'],(12,19,28))

    def test_transposition_and_inverse(self):
        v=(22,35,52)
        x,y=F(9,8),F(10,9)
        self.assertEqual(dot(v,monzo(x*y)),dot(v,monzo(x))+dot(v,monzo(y)))
        self.assertEqual(dot(v,monzo(2/x)),22-dot(v,monzo(x)))
        self.assertEqual(dot(v,monzo(x/y)),0)

    def test_weighting(self):
        pal=[(F(3,2),3),(F(5,4),2)]
        m=experiment(22,2,F(81,80),pal)['methods'][-1]
        es=[(row['weight'],row['error_microcents']) for row in m['intervals']]
        self.assertEqual(max(w*abs(e) for w,e in es),m['max_weighted_microcents'])
        self.assertEqual(sum(w*e*e for w,e in es),m['weighted_sse'])


if __name__=='__main__':
    unittest.main()
