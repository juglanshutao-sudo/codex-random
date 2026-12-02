import csv
import gzip
import json
import itertools
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
FIXTURES = json.loads((ROOT / 'examples/fixtures.json').read_text())


class ProbeTest(unittest.TestCase):
    def test_probe_recovers_closed_form_ratios(self):
        cli = subprocess.run([sys.executable, str(ROOT / 'v0_probe.py')], capture_output=True, text=True)
        self.assertEqual(cli.returncode, 0, cli.stderr)
        rows = json.loads(cli.stdout)
        self.assertEqual(F(rows['middle-common']['variance_ratio']), 2)
        self.assertEqual(F(rows['high-overlap']['variance_ratio']), F(64, 1089))


class ModelTest(unittest.TestCase):
    def setUp(self):
        import urn_model
        self.model = urn_model

    def test_margins_match_all_fixtures_and_residual_branch(self):
        several = dict(name='residual', labels=list('ABCD'), p=[4, 4, 1, 1],
                       q=[1, 1, 6, 2], payoff=[0, 1, 3, -2])
        for row in [*FIXTURES, several]:
            c = self.model.Case.from_dict(row)
            joints = self.model.couplings(c)
            for matrix in joints.values():
                self.assertEqual(tuple(map(sum, matrix)), c.p)
                self.assertEqual(tuple(map(sum, zip(*matrix))), c.q)
                self.assertTrue(all(m >= 0 for r in matrix for m in r))
            target = sum(min(x, y) for x, y in zip(c.p, c.q))
            self.assertEqual(self.model.metrics(c, joints['maximal'])['agreement'], target)
        self.assertEqual(joints['maximal'][0][2], F(1, 4))

    def test_counterexample_and_covariance(self):
        c = self.model.Case.from_dict(FIXTURES[1])
        for name, joint in self.model.couplings(c).items():
            m = self.model.metrics(c, joint)
            expected = {'independent': F(8,25), 'maximal': F(16,25),
                        'label-cdf': F(16,25), 'payoff-cdf': F(6,25)}[name]
            self.assertEqual(m['variance'], expected)
            self.assertEqual(m['mean'], F(8,5))
            self.assertEqual(expected, F(8,25) - 2 * m['covariance'])

    def test_payoff_cdf_attains_exhaustive_four_ticket_minimum(self):
        # A uniform four-ticket bijection enumerates all assignment vertices.
        case = self.model.Case.from_dict(dict(name='ties',labels=['A','B','C'],
                       p=[2,1,1],q=[1,1,2],payoff=[1,-3,1]))
        left, right = (0,0,1,2),(0,1,2,2)
        costs = []
        for pairing in set(itertools.permutations(right)):
            d = [case.payoff[x]-case.payoff[y] for x,y in zip(left,pairing)]
            mean = sum(d)/4
            costs.append(sum((x-mean)**2 for x in d)/4)
        optimum = self.model.metrics(case,self.model.couplings(case)['payoff-cdf'])['variance']
        self.assertEqual(optimum,min(costs))

    def test_zero_variance_and_single_category(self):
        c = self.model.Case.from_dict(dict(name='unit', labels=['only'], p=[2], q=[1], payoff=['1/7']))
        for table in self.model.couplings(c).values():
            self.assertEqual(table, [[F(1)]])
            self.assertEqual(self.model.metrics(c, table)['variance'], 0)

    def test_bad_input_is_rejected(self):
        for overrides in [dict(p=[]),dict(q=[0,0,0]),dict(payoff=[True,0,2]),
                          dict(p=[1,-1,1]),dict(labels=['A','A','C']),dict(p=[1,'1/0',1])]:
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                self.model.Case.from_dict({**FIXTURES[0], **overrides})


class FlowTest(unittest.TestCase):
    def cli(self, *args, ok=True):
        cmd = [sys.executable, str(ROOT / 'urn.py'), *map(str,args)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def test_inspect_external_input_and_fractions(self):
        doc = json.loads(self.cli('inspect','--input',ROOT/'examples/middle-common.json','--json').stdout)
        self.assertEqual(doc['methods']['maximal']['variance'], '16/25')
        self.assertEqual(doc['methods']['payoff-cdf']['joint'][0][2], '1/5')

    def test_runs_are_reproducible_and_keep_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = [Path(tmp)/s for s in ('a','b')]
            for dest in (a,b):
                self.cli('run','--draws',12,'--replicates',5,'--seed',2,'--out',dest)
            for name in ('blocks.csv.gz','summary.json','manifest.json'):
                self.assertEqual((a/name).read_bytes(), (b/name).read_bytes())
            self.assertNotEqual(self.cli('run','--out',a,ok=False).returncode,0)
            with gzip.open(a/'blocks.csv.gz','rt', newline='') as h:
                rows = list(csv.DictReader(h))
            self.assertEqual(len(rows), 5 * 5 * 4)
            for row in rows:
                self.assertEqual(sum(map(int,row['counts'].split())),12)
            summary = json.loads((a/'summary.json').read_text())
            self.assertTrue(all(summary['hypotheses'].values()))
            self.assertEqual(summary['cases']['flat']['methods']['payoff-cdf']['paired_mse_diff_ci95'],[0.0,0.0])

    def test_audit_recomputes_and_rejects_edited_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'e'
            self.cli('run','--draws',7,'--replicates',4,'--out',out)
            cmd = [sys.executable,str(ROOT/'audit.py'),str(out)]
            audit = subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(audit.returncode,0,audit.stderr)
            self.assertIn('80 blocks',audit.stdout)
            summary = json.loads((out/'summary.json').read_text())
            summary['cases']['middle-common']['methods']['maximal']['observed_mean'] = 1234
            (out/'summary.json').write_text(json.dumps(summary))
            bad = subprocess.run(cmd,capture_output=True,text=True)
            self.assertNotEqual(bad.returncode,0)
            self.assertIn('observed_mean',bad.stderr)

    def test_single_repeat_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.cli('run','--replicates',1,'--out',Path(tmp)/'out',ok=False)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('replicates',result.stderr)


if __name__ == '__main__':
    unittest.main()
