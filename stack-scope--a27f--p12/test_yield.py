from fractions import Fraction as F
import unittest
import stackscope as s
from exact_yield import exact_probability


def law(mode, sign=1):
    return s.Part('part',F(0),F(0),F(1),F(sign),'uniform' if mode is None else 'triangular',F(mode or 0))


def probability(parts, limits, **kwargs):
    model=s.Model('test','mm',F(0),tuple(map(F,limits)),tuple(parts))
    # Parts may share labels in this mathematical fixture; calculate support separately.
    lo=sum(min(p.c*p.lo,p.c*p.hi) for p in parts)
    width=sum(abs(p.c)*(p.hi-p.lo) for p in parts)
    return exact_probability(model,lo,width,**kwargs)


class ExactYieldTests(unittest.TestCase):
    def test_hand_integrals_and_reflection(self):
        for mode, ref in [(None,F(1,4)),(0,F(7,16)),(1,F(1,16)),(F(1,2),F(1,8))]:
            self.assertEqual(F(probability([law(mode)],(0,'0.25'))['fraction']),ref)
            self.assertEqual(F(probability([law(mode,-1)],('-.25',0))['fraction']),ref)

    def test_triangular_and_uniform_convolution(self):
        # U(0,1) + rising triangular, below 1: integral of (1-x)*2x = 1/3.
        self.assertEqual(F(probability([law(None),law(1)],(0,1))['fraction']),F(1,3))
        # For two uniforms P(U+V <= 1/2) is a right triangle of area 1/8.
        self.assertEqual(F(probability([law(None)]*2,(0,'.5'))['fraction']),F(1,8))
        self.assertEqual(F(probability([law(0),law(1)],(0,1))['fraction']),F(1,2))

    def test_size_budget_does_not_affect_worst_case_or_sampling(self):
        q=probability([law(None)]*5,(0,1),max_products=2)
        self.assertEqual(q['method'],'unavailable')
        self.assertIn('products',q['reason'])
        q=probability([law(None)]*19,(0,1))
        self.assertIn('18',q['reason'])

    def test_point_mass_and_window_touch(self):
        p=law(None)
        self.assertEqual(probability([p],(0,0))['fraction'],'0')
        self.assertEqual(probability([p],(-1,0))['fraction'],'0')
        self.assertEqual(probability([p],(0,1))['fraction'],'1')
        self.assertEqual(probability([], (0,0))['fraction'],'1')

    def test_model_end_to_end(self):
        from pathlib import Path
        model=s.read_model(Path(__file__).parent/'examples/carriage.json')
        result=s.analyze(model,20000,2026)
        self.assertIn('exact_yield',result)
        p=F(result['exact_yield']['fraction'])
        self.assertGreater(float(p),result['simulation']['yield_wilson95'][0])
        self.assertLess(float(p),result['simulation']['yield_wilson95'][1])
