"""Public CLI regressions for V2 and V3."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cli(*args, check=True):
    return subprocess.run([sys.executable,'-B',str(ROOT/'margin_witness.py'),*args],
                          cwd=ROOT,check=check,capture_output=True,text=True)


class Release(unittest.TestCase):
    def test_unchanged_v1_json(self):
        for name,args in [('release',['--merge','examples/release_map.csv']),('two_districts',[])]:
            output = cli(f'examples/{name}.csv',*args,'--json').stdout
            self.assertEqual(output,(ROOT/f'evidence/{name}.json').read_text())

    def test_weight_flip(self):
        r=json.loads(cli('examples/weight_flip.csv','--weights','--target=7/65','--json').stdout)
        before,after = r['fine'],r['released']
        self.assertEqual((before['regression']['slope'],before['population_regression']['slope']),('-11/13','1/2'))
        self.assertFalse(before['regression']['inside_bounds'])
        self.assertFalse(before['population_regression']['inside_bounds'])
        self.assertTrue(before['target']['attainable'])
        self.assertIsNone(after['population_regression']['slope'])

    def test_merge_preserves_lattice_gap(self):
        r=json.loads(cli('examples/skip_zero.csv','--merge','examples/skip_zero_map.csv',
                         '--target','0','--json').stdout)
        self.assertEqual(r['fine']['target']['reason'],'outside_bounds')
        self.assertEqual(r['released']['target'],dict(value='0',attainable=False,reason='off_lattice',
                                                      at_or_below='-14/55',at_or_above='2/55'))

    def test_plan_loss_and_failure(self):
        r=json.loads(cli('examples/decision.csv','--plan','2','--target=1/12','--json').stdout)
        self.assertEqual(r['scanned_partitions'],15)
        self.assertTrue(r['choices']['narrowest']['released']['target']['attainable'])
        self.assertFalse(r['choices']['narrowest_preserving_signs']['released']['target']['attainable'])
        r=json.loads(cli('examples/decision.csv','--plan','1','--json').stdout)
        self.assertIsNone(r['choices']['narrowest_preserving_signs'])
        self.assertIn('no feasible partition',cli('examples/decision.csv','--plan','1').stdout)

    def test_reject_invalid_requests(self):
        for opts in [('--plan','0'),('--plan','6'),('--plan','3','--merge','examples/release_map.csv'),
                     ('--target=nan',),('--target=1/0',)]:
            with self.subTest(opts=opts):
                proc=cli('examples/decision.csv',*opts,check=False)
                self.assertEqual(proc.returncode,2)
                self.assertEqual(proc.stdout,'')


if __name__=='__main__':
    unittest.main(verbosity=2)
