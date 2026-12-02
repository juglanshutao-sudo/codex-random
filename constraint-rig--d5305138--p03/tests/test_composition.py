import unittest
import numpy as np
from constraint_rig.model import Rig
from constraint_rig.solver import simulate

class Composition(unittest.TestCase):
    def test_signed_clocks(self):
        rig=Rig(steps=1,duration=.01,drive=2.)
        times=[]
        force=rig.force
        def logged(t):
            times.append(t)
            return force(t)
        rig.force=logged
        rows,info=simulate(rig,'triple')
        self.assertEqual(info['status'],'ok')
        a=1/(2-2**(1/3))
        np.testing.assert_allclose(times,.01*np.array([0,a,a,1-a,1-a,1]),atol=1e-16)
        self.assertEqual(info['substeps_completed'],3)

    def test_analytic_motion_and_invariants(self):
        rig=Rig(pivot=(2.,0.),lengths=(1.,2.,1.),angle=.65,speed=.5,gravity=0.,steps=40)
        rows,info=simulate(rig,'triple')
        self.assertEqual(info['status'],'ok')
        for row in rows:
            theta=.65+.5*row['time']
            radius=np.array([np.cos(theta),np.sin(theta)])
            vel=.5*np.array([-radius[1],radius[0]])
            actual=[row[k] for k in ('bx','by','cx','cy','vbx','vby','vcx','vcy')]
            np.testing.assert_allclose(actual,np.r_[radius,radius+[2,0],vel,vel],rtol=0,atol=3e-10)
            self.assertAlmostEqual(row['energy_J'],.5*2.6*.5**2,places=10)

    def test_backward_driven_and_failed_attempt(self):
        rig=Rig(drive=2.,steps=20)
        rows,info=simulate(rig,'triple')
        end=rows[-1]
        q=np.array([end[k] for k in ('bx','by','cx','cy')])
        v=np.array([end[k] for k in ('vbx','vby','vcx','vcy')])
        back,info=simulate(rig,'triple',(q,v),backward=True)
        self.assertEqual(info['status'],'ok')
        self.assertEqual(info['initialization_solves'],0)
        self.assertEqual(info['force'],120)
        for key in ('bx','by','cx','cy','vbx','vby','vcx','vcy'):
            self.assertAlmostEqual(back[-1][key],rows[0][key],places=9)
        partial,info=simulate(Rig(steps=1,max_iterations=1),'triple')
        self.assertEqual(info['status'],'failed')
        self.assertEqual((len(partial),info['failed_substage'],info['substeps_completed'],info['force']),(1,1,0,1))
        self.assertGreater(info['failure_time'],info['failure_macro_endpoint'])
