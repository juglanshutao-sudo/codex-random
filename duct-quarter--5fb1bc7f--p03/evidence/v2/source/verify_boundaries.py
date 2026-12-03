"""独立评审阈值与拓扑回归；直接执行可回看每个小实验。"""
import math
import unittest
from duct import DEFAULT, evaluate

def solution(**patch):
    return evaluate(dict(DEFAULT,**patch))['series']

class Boundaries(unittest.TestCase):
    def full(self,b):
        self.assertEqual((b['status'],b['low'],b['high'],b['left_censored'],b['right_censored']),
                         ('censored',.1,1.9,True,True))
    def test_direct_threshold(self):
        for rho in (1.2,12):
            for inlet,outlet in ((1,3),(3,1),(.1,.3)):
                with self.subTest(rho=rho,inlet=inlet):
                    for delta in (-1e-8,0,1e-8):
                        b=solution(inlet_cm2=inlet,outlet_cm2=outlet,density_kg_m3=rho,threshold_pct=25+delta)['direct']['band']
                        if delta<0:
                            self.assertEqual(b['status'],'outside')
                        else:
                            self.full(b)
    def test_max_tangent(self):
        for inlet,outlet in ((1,9),(.1,.9),(9,1),(.6,5.4)):
            for delta in (-1e-8,0,1e-8):
                with self.subTest(inlet=inlet,delta=delta):
                    for m,s in solution(inlet_cm2=inlet,outlet_cm2=outlet,length_pct=13,threshold_pct=64+delta).items():
                        b=s['band']
                        if delta>=0:
                            self.full(b)
                        elif m=='direct':
                            self.assertEqual(b['status'],'outside')
                        else:
                            self.assertTrue(b['left_censored'])
                            self.assertFalse(b['right_censored'])
                            self.assertLess(b['high'],2/1.13)
    def test_isolated_tangent(self):
        # S=1,2,3 cm², quarter-wave r=(2²−1×3)/(2²+1×3).
        for delta in (0,-1e-8,1e-8):
            b=solution(outlet_cm2=3,threshold_pct=100/49+delta)['arithmetic']['band']
            if delta==0:
                self.assertEqual((b['status'],b['low'],b['high'],b['width']),('bounded',1.,1.,0.))
            elif delta<0:
                self.assertEqual(b['status'],'outside')
            else:
                self.assertGreater(b['width'],0)
    def test_registration(self):
        for length in (-10,-5,0,5,10):
            widths=[solution(outlet_cm2=a,length_pct=length)['geometric']['band']['width'] for a in (2,4,9,16)]
            self.assertTrue(all(l>r for l,r in zip(widths,widths[1:])))
if __name__=='__main__':unittest.main(verbosity=2)
