import unittest
import mpmath as mp
import numpy as np
from sqrt_observer.attribution import physical, posterior, represented, pieces, psd, boundary
from sqrt_observer.core import Tracker


class Attribution(unittest.TestCase):
    def test_scalar_fraction_and_scale(self):
        model = dict(x=[1],F=[[2]],H=[[1]],L=[[1]],G=[[1,2]],V=[[3]])
        with mp.workdps(90):
            for method in ('qr','joseph','subtractive'):
                tracker=Tracker(model,method,'float32',[8])
                b=next(posterior(represented(tracker),[[8]]))
                for k,expected in zip(b,(5,4.5,.5)):
                    self.assertEqual(k[0],expected)

    def test_signed_cancellation(self):
        with mp.workdps(90):
            a,b,c=[mp.matrix([x]) for x in (10,12,11)]
            p=pieces(a,b,c)
            self.assertAlmostEqual(p['input'],.2)
            self.assertAlmostEqual(p['arithmetic'],.1)
            self.assertEqual(p['cosine'],-1)
            self.assertEqual(p['closure'],0)

    def test_common_input_and_precision_convergence(self):
        from sqrt_observer.attribution import conditions, evaluate
        for label,model,z,scale in conditions():
            if label not in ('near-r0.001-e4','common-dyadic'):
                continue
            with mp.workdps(90):
                low,info=evaluate(label,model,z,scale,'qr','float64')
            with mp.workdps(120):
                high,_=evaluate(label,model,z,scale,'qr','float64')
            for a,b in zip(low,high,strict=True):
                for field in ('input','arithmetic','total'):
                    self.assertAlmostEqual(a[field],b[field],delta=max(abs(b[field])*1e-12,1e-65))
                if label=='common-dyadic':
                    self.assertEqual(a['input'],0)
                self.assertLess(a['closure'],1e-65)

    def test_invalid_rounded_covariance(self):
        model,_,_=boundary()
        t=Tracker(model,'joseph','float32',[1,1])
        self.assertFalse(psd(t.C)['valid'])
        self.assertTrue(psd(np.diag([0.,1.]))['valid'])
