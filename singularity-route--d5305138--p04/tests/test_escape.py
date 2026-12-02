import unittest
import numpy as np
from singularity_route.control import Arm, METHODS, track
from singularity_route.escape import Policy


class EscapeTest(unittest.TestCase):
    def test_reachable_radial(self):
        arm=Arm([.5,.3,.2],[0]*3,[-3]*3,[3]*3,[2]*3,.05)
        a=np.arccos(.95)
        witness=.5*np.exp(-1j*a)+.5*np.exp(1j*a)
        self.assertAlmostEqual(witness.real,.95)
        self.assertAlmostEqual(witness.imag,0)
        path=[[1,0]]+[[.95,0]]*20
        for method in METHODS:
            old=track(arm,path,method)
            new=track(arm,path,method,policy=Policy())
            self.assertAlmostEqual(old[-1]['error_m'],.05)
            self.assertLess(new[-1]['error_m'],.025)
            self.assertEqual(sum(r['accepted'] for r in new),1)

    def test_budget_work_constraints_and_units(self):
        from unittest.mock import patch
        import singularity_route.escape as escape
        arm=Arm([.5,.3,.2],[0]*3,[-3]*3,[3]*3,[.7,1.1,1.6],.05)
        path=np.array([[1.,0]]+[[.95,0]]*20)
        scale=1000.
        other=Arm(scale*arm.lengths,arm.q0,arm.lower,arm.upper,arm.speed,arm.dt)
        for method in METHODS:
            with patch.object(escape,'fk',wraps=escape.fk) as fk_calls, patch.object(
                    np.linalg,'svd',wraps=np.linalg.svd) as svd_calls:
                rows=track(arm,path,method,policy=Policy())
                self.assertEqual(svd_calls.call_count,20)
                self.assertEqual(fk_calls.call_count,sum(r['comparison_fk']+r['probe_fk'] for r in rows))
            scaled=track(other,scale*path,method,.075*scale,.14*scale,policy=Policy())
            for i,(r,s) in enumerate(zip(rows,scaled)):
                for j in range(1,4):
                    self.assertAlmostEqual(r[f'q{j}'],s[f'q{j}'],places=8)
                    self.assertLessEqual(abs(r[f'vel{j}']),arm.speed[j-1]+1e-12)
                    prev=rows[i-1][f'q{j}'] if i else arm.q0[j-1]
                    self.assertAlmostEqual(prev+arm.dt*r[f'vel{j}'],r[f'q{j}'])
                self.assertAlmostEqual(r['error_m'],s['error_m']/scale,places=9)
                if r['accepted']:
                    self.assertLess(r['chosen_distance'],min(r['baseline_distance'],r['current_distance']))
        outward=np.array([[1.,0]]+[[1.05,0]]*20)
        limited=track(arm,outward,'pinv',policy=Policy(budget=5))
        self.assertEqual(sum(r['attempts'] for r in limited),5)
        self.assertEqual(sum(r['accepted'] for r in limited),0)
        self.assertEqual(limited[-1]['decision'],'budget_exhausted')
