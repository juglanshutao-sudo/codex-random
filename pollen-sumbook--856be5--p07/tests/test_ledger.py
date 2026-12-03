import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pollen import Ledger


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)/'input'
        shutil.copytree(ROOT/'examples/core', self.folder)

    def cli(self, *args, status=0):
        p = subprocess.run([sys.executable,str(ROOT/'pollen.py'), *map(str,args)],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.assertEqual(p.returncode, status, p.stderr)
        return p

    def append(self, name, row):
        with (self.folder/name).open('a', newline='') as f:
            csv.writer(f).writerow(row)

    def test_exact_and_change_sum(self):
        book = Ledger(self.folder)
        a = book.trace('A','Pinus')
        self.assertEqual([v['value'] for v in a['profile']], ['50','25000'])
        self.assertEqual([v['value'] for v in book.trace('B','Pinus')['profile']], ['100','18000'])
        alt = Ledger(self.folder, self.folder/'with-sedges.csv')
        self.assertEqual([v['value'] for v in alt.trace('A','Pinus')['profile']], ['40','25000'])
        self.assertEqual(a['scopes'][1]['counts'][0]['source'], 'counts.csv:5')

    def test_absent_zero_and_target(self):
        book = Ledger(self.folder)
        for prep, pct, reason in [('C','75','marker_unobserved'),('D','50','marker_zero')]:
            rows = book.trace(prep,'Pinus')['profile']
            self.assertEqual((rows[0]['value'], rows[1]['value'], rows[1]['status']), (pct,'',reason))
        self.assertEqual(book.trace('B','Betula')['profile'][1]['value'], '0')
        self.assertEqual(book.trace('E','Pinus')['profile'][0]['status'], 'pollen_sum_incomplete')
        self.assertEqual(book.trace('E','Pinus')['profile'][1]['value'], '20000')
        self.assertIn('target_unobserved',book.trace('E','Betula')['profile'][1]['status'])

    def test_missing_partial_scope(self):
        counts = self.folder/'counts.csv'
        counts.write_text(counts.read_text().replace('A,r2,Betula,60\n',''))
        scopes = self.folder/'scopes.csv'
        scopes.write_text(scopes.read_text().replace('11,25,30','11,25,'))
        book = Ledger(self.folder)
        a = book.trace('A','Pinus')
        self.assertEqual([v['status'] for v in a['profile']], ['pollen_sum_incomplete','marker_unobserved'])
        self.assertIsNone(a['scopes'][1]['counts'][1]['source'])

    def test_zero_sum_does_not_hide_valid_concentration(self):
        counts = self.folder/'counts.csv'
        counts.write_text(counts.read_text().replace('B,r1,Pinus,10','B,r1,Pinus,0'))
        rows = Ledger(self.folder).trace('B','Cyperaceae')['profile']
        self.assertEqual([v['status'] for v in rows], ['pollen_sum_zero','ok'])
        self.assertEqual(rows[1]['value'], '9000')

    def test_overlapping_ranges_and_aggregate(self):
        for first,last,reason in [(10,30,'overlapping'),('','','preparation-wide')]:
            with self.subTest(reason=reason):
                path = self.folder/'scopes.csv'
                before = path.read_bytes()
                self.append('scopes.csv',['A','extra','slide-1',first,last,2])
                self.assertIn(reason, self.cli('check',self.folder,status=2).stderr)
                path.write_bytes(before)

    def test_bad_inputs_never_publish(self):
        for name, row, reason in [
            ('counts.csv',['A','r1','Pinus','2'],'duplicate'),
            ('counts.csv',['Z','r1','Pinus','2'],'unknown'),
            ('counts.csv',['B','r1','Abies','2'],'undeclared'),
            ('scopes.csv',['B','r3','other',1,2,'0.5'],'precision'),
            ('batches.csv',['bad','NaN'],'finite decimal'),
            ('preparations.csv',['F','S12','Training core','18','2','L9',1],'conflicting'),
        ]:
            with self.subTest(reason=reason):
                path = self.folder/name
                before = path.read_bytes()
                self.append(name,row)
                out = Path(self.temp.name)/'bad'
                self.assertIn(reason, self.cli('export',self.folder,out,status=2).stderr)
                self.assertFalse(out.exists())
                path.write_bytes(before)

    def test_save_reopen_and_recalculate(self):
        saved, out = (Path(self.temp.name)/k for k in ('saved','out'))
        self.cli('import',self.folder,saved,'--policy', self.folder/'with-sedges.csv')
        self.cli('export',saved,out)
        with (out/'profile.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows),30)
        selected = [r for r in rows if r['prep_id']=='A' and r['taxon']=='Pinus']
        self.assertEqual([(r['value'],r['unit']) for r in selected], [('40','%'),('25000','grains/cm3')])
        original = (out/'profile.csv').read_bytes()
        self.assertIn('output exists', self.cli('export',saved,out,status=2).stderr)
        self.assertEqual(original,(out/'profile.csv').read_bytes())
        trace = json.loads(self.cli('trace',out/'inputs','A','Pinus').stdout)
        self.assertEqual(trace['audit']['pollen_sum'], '250')
        self.assertIn('unknown preparation',self.cli('trace',saved,'Nope','Pinus',status=2).stderr)

    def test_real_fractional_grains_and_unknown_volume(self):
        book = Ledger(ROOT/'examples/furamoos')
        p = book.trace('FU-2','Pinus')
        self.assertEqual(p['audit']['target_count'],'45.5')
        self.assertEqual(p['profile'][1]['status'],'volume_unknown')
        self.assertEqual(p['audit']['added_markers'],'20848')


if __name__ == '__main__':
    unittest.main(verbosity=2)
