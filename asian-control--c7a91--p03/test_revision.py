import types
import unittest

import numpy as np

import asian
import study


class InferenceTests(unittest.TestCase):
    def test_partial_undefined_bootstrap_withholds_ratio(self):
        config = types.SimpleNamespace(seed=1,bootstrap=1000)
        ratio, diff, invalid = study.bootstrap(np.array([0.,1.]), np.array([.1,.3]), np.array([.1,.2]), config)
        self.assertEqual(invalid,521)
        self.assertIsNone(ratio)
        self.assertIsNotNone(diff)

    def test_unavailable_component_never_masks_contradiction(self):
        for r,d in [(None,[.1,.2]),(None,[-.2,-.1]),([.3,.4],None)]:
            self.assertEqual(study.decision(r,d),'contradicted')
        self.assertEqual(study.decision(None,[0.,0.]),'inconclusive')

    def test_legacy_summary_explicit_scope(self):
        self.assertTrue(hasattr(study,'legacy_inference'))
        v = study.legacy_inference([.001,.002],[-.01,.01])
        self.assertEqual(v['sample_rule'],'supported')
        self.assertEqual(v['decision'],'population_variance_refuted')
        self.assertEqual(v['population_mean'],'undefined')


class BoundedTests(unittest.TestCase):
    def test_underflow_scale_pilot_still_clips(self):
        self.assertTrue(hasattr(asian,'bounded_estimate'))
        a = np.r_[np.zeros(127), 1., 2., 3.]
        for eps in (1e-2,1e-100,1e-300,np.nextafter(0.,1.)):
            g = np.r_[np.zeros(127),eps,.2,.3]
            self.assertEqual(asian.bounded_estimate(a,g,128,6.5),(15.,2.,'upper'))

    def test_fallback_negative_and_interior(self):
        self.assertTrue(hasattr(asian,'bounded_estimate'))
        g = np.array([1.,2.,3.,4.])
        for a, expected in [(np.array([4.,3.,5.,6.]),(5.5,0.,'lower')),
                            (np.array([1.,2.,5.,6.]),(5.,1.,'interior'))]:
            self.assertEqual(asian.bounded_estimate(a,g,2,3),expected)
        self.assertEqual(asian.bounded_estimate(g,np.zeros(4),2,1.),(3.5,0.,'zero_variance'))

    def test_reachable_near_zero_fixings(self):
        import importlib.util
        self.assertIsNotNone(importlib.util.find_spec('bounded_study'))
        from bounded_study import reachable_stress
        rows = reachable_stress()
        self.assertGreater(rows[-1]['unbounded_beta'],1e8)
        self.assertEqual({r['bounded_event'] for r in rows},{'upper'})
        self.assertEqual({r['bounded_beta'] for r in rows},{2.})

class FollowupWorkflowTests(unittest.TestCase):
    def test_fresh_streams_costs_bounds_and_labels(self):
        import csv
        import pathlib
        import json
        import subprocess
        import sys
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            dest = pathlib.Path(tmp) / 'followup'
            args=[sys.executable,'-B','bounded_study.py','--quick','--out',str(dest)]
            proc=subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(proc.returncode,0,proc.stderr)
            summary=json.loads((dest/'summary.json').read_text())
            self.assertEqual(summary['analysis'],'exploratory_smoke')
            self.assertEqual(len(summary['scenarios']),8)
            with (dest/'trials.csv').open() as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(len({r['stream'] for r in rows}),len(rows))
            with (dest/'reference.csv').open() as f:
                refs=list(csv.DictReader(f))
            self.assertFalse({r['stream'] for r in refs} & {r['stream'] for r in rows})
            for r in rows:
                self.assertTrue(0<=float(r['bounded_beta'])<=2)
                self.assertEqual(int(r['bounded_pilot'])+int(r['bounded_production']),int(r['plain_paths']))
                self.assertEqual(r['fixed_production'],r['plain_paths'])
                for method in ('plain','bounded','fixed'):
                    self.assertGreater(float(r[method+'_ms']),0.)
            self.assertTrue((dest/'diagnostic.png').exists())
            self.assertNotEqual(subprocess.run(args,capture_output=True).returncode,0)
