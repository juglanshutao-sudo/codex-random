import copy
import tempfile
import unittest
from pathlib import Path

from check_result import check
from compare import comparison
from loop_head import read,save
from hydraulics import solve

HERE = Path(__file__).resolve().parent


class ReopenTests(unittest.TestCase):
    def setUp(self):
        self.model = read(HERE/'examples/fork.json')
        self.report = solve(self.model)

    def test_files_and_four_named_failures(self):
        self.report['components'][0]['edges'][3]['flow_L_s'] = -2.5
        with tempfile.TemporaryDirectory() as t:
            path = Path(t)/'result.json'
            save(path,self.report)
            result = check(self.model,read(path))
        self.assertFalse(result['passed'])
        failures = {r['entity']:r['residual'] for r in result['checks'] if not r['passed']}
        self.assertEqual(failures, {'TB':-11.0,'T':-.5,'B':.5,'+RA +AT +TB -RB':11.})

    def test_missing_data_and_fake_tolerance(self):
        c = self.report['components'][0]
        self.report['head_tolerance_m'] = 1e99
        c['nodes'][1]['head_m'] += 1
        self.assertFalse(check(self.model,self.report)['passed'])
        del c['edges'][2]
        with self.assertRaises(ValueError):
            check(self.model,self.report)

    def test_relative_and_infeasible(self):
        m = read(HERE/'examples/islands.json')
        r = solve(m)
        self.assertTrue(check(m,r)['passed'])
        r['components'][1]['nodes'][0]['head_m'] = 1
        self.assertFalse(check(m,r)['passed'])

    def test_two_edits(self):
        m = read(HERE/'examples/fork-equal.json')
        r = solve(m)
        rows = {k:(a,b,delta) for k,_,a,b,delta,_ in comparison(self.model,self.report,m,r)}
        self.assertEqual(rows['T'],(28,59.5,31.5))
        self.assertEqual(rows['TB'],(-3,-4.5,-1.5))

    def test_small_head_powers_real_flow(self):
        # Delta H is smaller than the absolute head gate, but Q=0.1 L/s is measurable.
        m = {"nodes":[{"id":"a","head":1e-10},{"id":"b","head":0}],
             "edges":[{"id":"ab","from":"a","to":"b","r":1e-8}]}
        c = solve(m)['components'][0]
        self.assertAlmostEqual(c['edges'][0]['flow_L_s'],.1,places=12)

    def test_tiny_parallel_flow(self):
        m = copy.deepcopy(self.model)
        m['nodes'][-1]['demand'] = 9e-220
        c = solve(m)['components'][0]
        self.assertAlmostEqual(c['edges'][0]['flow_L_s']/1e-220,6)
        self.assertAlmostEqual(c['edges'][3]['flow_L_s']/1e-220,-3)

    def test_large_head_cancellation_not_certified(self):
        # Float arithmetic rounds both the drop and the reported head difference to 1e24.
        m = {"nodes":[{"id":"a","head":1},{"id":"b","demand":1e8}],
             "edges":[{"id":"ab","from":"a","to":"b","r":1e8}]}
        r = solve(m)
        c = r['components'][0]
        self.assertEqual(c['status'],'unconverged')
        self.assertEqual(c['edges'][0]['law_error_m'],1)
        self.assertFalse(check(m,r)['passed'])
