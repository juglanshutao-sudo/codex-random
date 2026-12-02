import unittest
import numpy as np
from constraint_rig.model import Rig
from constraint_rig.solver import simulate
from constraint_rig.study import vector,COORD

class Dynamics(unittest.TestCase):
    def test_linear_chart_known_angular_motion(self):
        # Parallelogram on the ordinary branch has constant effective inertia.
        # With zero forces, theta(t)=theta0+omega*t.
        for method in ('rattle','rk4'):
            r=Rig(pivot=(2.,0.),lengths=(1.,2.,1.),angle=.65,speed=.5,gravity=0.,steps=60)
            rows,info=simulate(r,method)
            self.assertEqual(info['status'],'ok')
            phi=.65+.5*r.duration
            b=np.array([np.cos(phi),np.sin(phi)])
            np.testing.assert_allclose(vector(rows[-1],COORD),np.r_[b,b+[2,0]],atol=1e-6)
            self.assertLess(max(s['radial_m_s'] for s in rows),1e-12)
            self.assertLessEqual(max(s['length_m'] for s in rows),r.tolerance*1.001)
            self.assertEqual(info['force'],r.steps*(2 if method=='rattle' else 4))

    def test_failure_keeps_work_and_prefix(self):
        r=Rig(steps=1,max_iterations=1)
        rows,info=simulate(r,'rattle')
        self.assertEqual(info['reason'],'newton_limit')
        self.assertEqual((len(rows),info['newton'],info['failure_time']),(1,1,r.duration))

    def test_tangent_has_no_manufactured_prefix(self):
        rows,info=simulate(Rig(pivot=(3.,0.),lengths=(1,1,1),angle=0.),'rk4')
        self.assertFalse(rows)
        self.assertEqual((info['failure_time'],info['force']),(0,0))

    def test_both_assembly_signs(self):
        for sign in (-1,1):
            r=Rig(sign=sign)
            q,v=r.initial()
            self.assertGreater(sign*r.orientation(q),0)
            np.testing.assert_allclose(r.jac(q)@v,0,atol=1e-14)
