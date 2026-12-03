import csv
import io
import math
import tempfile
import unittest
from pathlib import Path

from flow import COLUMNS, analyze, load, run


def trial(kind, tin, moisture, blows=''):
    return ['TEST', kind, tin, str(blows), '10', str(20 + moisture / 10), '20', '']


def dataset(rows):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(COLUMNS)
    writer.writerows(rows)
    buf.seek(0)
    return load(buf)


def inspect(rows, spread=2):
    return analyze('TEST', dataset(rows)['TEST'], spread)


def ll():
    return [trial('LL', str(n), 40 - 12 * math.log10(n / 25), n) for n in (16, 22, 30)]


def pl():
    return [trial('PL', 'A', 20), trial('PL', 'B', 22)]


class FlowTests(unittest.TestCase):
    def test_published_fixture(self):
        with Path('examples/fhwa.csv').open() as f:
            sample, rows = next(iter(load(f).items()))
        out = analyze(sample, rows, 2)
        self.assertAlmostEqual(out['ll_pct'], 35.37305300879, 9)
        self.assertIsNone(out['pi'])
        self.assertEqual([x['tin'] for x in out['observations']], ['1','2','3'])

    def test_exact_curve_and_repeat(self):
        out = inspect(ll() + pl())
        self.assertAlmostEqual(out['ll_pct'], 40, 10)
        self.assertAlmostEqual(out['fit']['slope'], -12, 10)
        self.assertEqual((out['ll_whole'], out['pl_whole'], out['pi']), (40,21,19))
        self.assertEqual(out['status'], 'READY')

    def test_independent_channels(self):
        rows = ll() + pl()
        rows[0][6] = '10'
        out = inspect(rows)
        self.assertIsNone(out['ll_pct'])
        self.assertEqual(out['pl_whole'],21)
        self.assertIn('MASS_ORDER', str(out['issues']))
        self.assertEqual(len(out['observations']), 5)

    def test_reversal_holds_only_ll_and_worst_pair_is_in_blow_order(self):
        rows = [trial('LL','high',35,35),trial('LL','low',40,15),trial('LL','mid',5,25)] + pl()
        out = inspect(rows)
        issue = next(i for i in out['issues'] if i['code'] == 'MOISTURE_REVERSAL')
        self.assertEqual((issue['lines'],issue['increase_pp'],issue['limit_pp']),([4,2],30,1))
        self.assertEqual((out['status'],out['ll_pct'],out['pl_whole'],out['pi']),('HOLD',None,21,None))
        self.assertAlmostEqual(out['fit']['diagnostic_ll25'],26.0269212,5)

    def test_reversal_border_and_context(self):
        rows = [trial('LL','A',40,15),trial('LL','B',30,25),trial('LL','C',31,35)]
        out=inspect(rows)
        self.assertIsNotNone(out['ll_pct'])
        self.assertEqual(out['issues'][0]['context_lines'],[2,3,4])
        self.assertEqual(out['issues'][0]['lines'],[])
        strict=analyze('TEST',dataset(rows)['TEST'],2,0.99)
        self.assertIsNone(strict['ll_pct'])
        incomplete=inspect(ll()+pl()[:1])
        self.assertEqual(incomplete['issues'][0]['lines'],[5])
        self.assertNotIn('context_lines',incomplete['issues'][0])

    def test_same_side(self):
        rows = [trial('LL', str(n), 70-n, n) for n in (26,30,35)]
        out = inspect(rows + pl())
        self.assertIsNone(out['ll_pct'])
        self.assertIn('EXTRAPOLATION', str(out['issues']))
        self.assertIsNotNone(out['fit']['diagnostic_ll25'])

    def test_duplicate_blow(self):
        rows = ll()
        rows[1][3] = rows[0][3]
        out = inspect(rows + pl())
        self.assertIn('REPEATED_BLOWS', str(out['issues']))
        self.assertIsNone(out['ll_pct'])

    def test_spread_threshold(self):
        out = inspect(ll() + [trial('PL','A',20),trial('PL','B',23)])
        self.assertIsNone(out['pi'])
        self.assertEqual(out['pl_span_pp'], 3)
        self.assertEqual(out['ll_whole'], 40)
        self.assertEqual(inspect(ll() + pl(), 0.5)['status'], 'HOLD')

    def test_np_observation_vs_missing_and_conflict(self):
        marker = ['TEST','NP','','','','','','Thread would not roll']
        self.assertEqual(inspect([marker])['pi'], 'NP')
        self.assertEqual(inspect(ll() + [marker])['ll_whole'],40)
        self.assertIsNone(inspect(ll())['pi'])
        self.assertIsNone(inspect(ll() + pl() + [marker])['pi'])
        marker[-1] = ''
        self.assertIsNone(inspect([marker])['pi'])

    def test_pi_np_when_pl_exceeds_ll(self):
        out = inspect(ll() + [trial('PL','A',42), trial('PL','B',43)])
        self.assertEqual(out['pi'], 'NP')
        self.assertEqual(out['pi_basis'], 'LIMIT_ORDER')

    def test_bad_row_numbers(self):
        for field, value in [(5,'NaN'),(5,'-1'),(5,'abc'),(3,'1.1'),(3,'0'),(4,'-3')]:
            with self.subTest(field=field,value=value):
                rows = ll() + pl()
                rows[0][field] = value
                self.assertIsNone(inspect(rows)['ll_pct'])

    def test_duplicate_tin_and_bad_slope(self):
        rows = ll() + pl()
        rows[1][2] = rows[0][2]
        self.assertIn('DUPLICATE_TIN', str(inspect(rows)['issues']))
        rows = [trial('LL',str(n),n,n) for n in (16,22,30)]
        self.assertIsNone(inspect(rows+pl())['ll_pct'])

    def test_structural_errors(self):
        for bad in ['', 'sample,test\nA,LL\n', ','.join(COLUMNS)+'\n', ','.join(COLUMNS)+'\nA,LL\n']:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                load(io.StringIO(bad))

    def test_export_exclusive(self):
        import json
        from xml.etree import ElementTree
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / 'audit'
            run(Path('examples/fhwa.csv'), dst, 2)
            record = json.loads((dst/'audit.json').read_text())['samples'][0]
            ElementTree.parse(dst / record['chart'])
            self.assertTrue((dst/'ledger.csv').is_file())
            with self.assertRaises(ValueError):
                run(Path('examples/fhwa.csv'), dst, 2)
