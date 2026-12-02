import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np
from singularity_route.control import Arm, track, METHODS
from singularity_route.model import fk,jacobian


class ControlTest(unittest.TestCase):
    def test_one_step_independent_regularized_solution(self):
        a=Arm([.5,.3,.2],[.2,-.4,.7],[-3]*3,[3]*3,[100]*3,.02)
        start=fk(a.lengths,a.q0)
        v=np.array([.04,-.02])
        J=jacobian(a.lengths,a.q0)
        expected=np.linalg.solve(J.T@J+.08**2*np.eye(3),J.T@v)
        row=track(a,[start,start+a.dt*v],'fixed-dls',.08)[0]
        np.testing.assert_allclose([row[f'cmd{i}'] for i in (1,2,3)],expected)
        self.assertAlmostEqual(row['error_m'],row['actual_residual_mps']*a.dt)

    def test_shared_constraints_and_exact_singularity(self):
        a=Arm([.5,.3,.2],[0]*3,[-1]*3,[.0001,1,1],[.12]*3,.05)
        for method in METHODS:
            trace=track(a,[[1,0],[1,.1],[1.1,.2]],method)
            self.assertEqual(trace[0]['saturated'],1)
            self.assertEqual(trace[0]['sigma_min'],0)
            prev=a.q0
            for r in trace:
                pos=np.array([r[f'q{i}'] for i in (1,2,3)])
                self.assertTrue(np.all(pos>=a.lower) and np.all(pos<=a.upper))
                self.assertTrue(np.max(np.abs(pos-prev))<=.12*a.dt+1e-12)
                prev=pos

    def test_cli_reopens_trace_and_replay(self):
        import csv
        from xml.etree import ElementTree
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable,'-m','singularity_route','track','examples/arm.json',
                            'examples/path.csv','--out',tmp],capture_output=True,check=True)
            with open(Path(tmp,'trace.csv')) as f:
                trace=list(csv.DictReader(f))
            self.assertEqual(len(trace),80)
            svg=ElementTree.parse(Path(tmp,'replay.svg'))
            anim=next(n for n in svg.iter() if n.tag.endswith('animate'))
            self.assertEqual(len(anim.attrib['values'].split(';')),81)
            self.assertGreater(json.loads(Path(tmp,'metrics.json').read_text())['rms_m'],0)
