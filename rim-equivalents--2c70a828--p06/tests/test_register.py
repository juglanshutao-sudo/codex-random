import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from itertools import combinations, product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rim import link_components

def read_rows(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))

class Workflow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.src = Path(self.tmp.name)/'register'
        shutil.copytree(ROOT/'examples/training', self.src)
        self.dest = Path(self.tmp.name)/'result'

    def run_report(self, register=None, *args):
        return subprocess.run([sys.executable, ROOT/'rim.py', register or self.src, self.dest, *args],
                              capture_output=True, text=True)

    def append(self, file, row):
        with (self.src/file).open('a') as f:
            f.write(row+'\n')

    def test_crossing_nonadditive_group_counts_and_zero(self):
        res = self.run_report()
        self.assertEqual(res.returncode, 0, res.stderr)
        groups = {r['context']:r for r in read_rows(self.dest/'groups.csv')}
        self.assertEqual((groups['101']['eve'], groups['101']['maximum_vessels']), ('0.6', '1'))
        self.assertEqual((groups['102']['eve'], groups['102']['measured']), ('', '0'))
        self.assertEqual((groups['103']['eve'], groups['103']['coverage_percent']), ('0', '100.00'))
        self.assertEqual(groups['104']['coverage_percent'], '')
        self.assertEqual(sum(int(r['maximum_vessels']) for r in groups.values()), 5)
        report = json.loads((self.dest/'report.json').read_text())
        self.assertEqual(report['whole_register']['maximum_vessels'], 4)
        cross = read_rows(self.dest/'cross-context.csv')
        self.assertEqual(json.loads(cross[0]['members']), ['T01','T02','T03'])
        self.assertEqual(len(read_rows(self.dest/'joins.csv')), 4)

    def test_public_single_sherds(self):
        res = self.run_report(ROOT/'examples/claverham', '--by', 'fabric,form')
        self.assertEqual(res.returncode, 0, res.stderr)
        total = json.loads((self.dest/'report.json').read_text())['whole_register']
        self.assertEqual((total['eve'], total['sherds']), ('0.39', 7))

    def test_archive_and_detached_scope(self):
        result = self.run_report(ROOT/'examples/claverham')
        self.assertEqual(result.returncode, 0)
        manifest = json.loads((self.dest/'report.json').read_text())
        self.assertIn('Count=1', manifest['sample_scope'])
        self.assertIn('scope.txt', manifest['hashes_sha256'])
        source = ROOT/'examples/claverham/WESTM_2023_22_Pottery_detailed.csv'
        rows = source.read_text(encoding='utf-8-sig').splitlines()
        bad = self.src/'upstream.csv'
        bad.write_text('\n'.join(rows[:10]+rows[11:]))
        bad_run = subprocess.run([sys.executable, ROOT/'evidence/check_claverham.py',bad],capture_output=True)
        self.assertEqual(bad_run.returncode, 2)
        audit = json.loads(subprocess.check_output([sys.executable, ROOT/'evidence/check_claverham.py',source]))
        self.assertEqual(audit['source_minus_appendix'], {'sherds':3,'grams':37})
        self.assertEqual(audit['source_positive_single_sherds']['grams'], 295)

    def test_group_audit_changes_with_grouping_and_keeps_local_arcs(self):
        for grouping, local, repeats in [('context','5',1), ('form','4',0)]:
            with self.subTest(grouping=grouping):
                self.dest = Path(self.tmp.name)/grouping
                self.assertEqual(self.run_report(None, '--by', grouping).returncode, 0)
                rows = read_rows(self.dest/'component-groups.csv')
                tally = json.loads((self.dest/'report.json').read_text())['grouping_audit']
                self.assertEqual(tally['sum_of_local_maxima'], int(local))
                self.assertEqual(tally['repeated_group_appearances'], repeats)
                entries = [r for r in rows if r['component']=='T01']
                if grouping=='context':
                    self.assertEqual([(r['local_eve'],r['unmeasured_rims']) for r in entries],
                                     [('0.6','0'),('','1')])
                    self.assertEqual(json.loads(entries[0]['confirmed_boundary_pairs']),[['T02','T03']])
                else:
                    self.assertEqual(json.loads(entries[0]['confirmed_boundary_pairs']),[])

    def test_transitive_contradiction(self):
        self.append('joins.csv', 'T01,T03,different,Distinct profile')
        self.assertIn('contradictory', self.run_report().stderr)
        self.assertFalse(self.dest.exists())

    def test_component_over_one(self):
        self.append('sherds.csv', 'T07,101,grey,jar,rim,55,book 2')
        self.append('joins.csv', 'T07,T03,confirmed,J-3')
        self.assertIn('115%', self.run_report().stderr)
        self.assertFalse(self.dest.exists())

    def test_multi_vessel_eve_can_exceed_one(self):
        self.append('sherds.csv', 'T07,101,grey,jar,rim,55.125,book 2')
        self.assertEqual(self.run_report().returncode, 0)
        self.assertEqual(json.loads((self.dest/'report.json').read_text())['whole_register']['eve'], '1.15125')

    def test_input_validation(self):
        for file, row in [('sherds.csv','T01,101,g,j,rim,5,book'),
                          ('sherds.csv','X,101,g,j,rim,101,book'),
                          ('sherds.csv','X,101,g,j,body,0,book'),
                          ('sherds.csv','X,101,g,j,rim,NaN,book'),
                          ('joins.csv','T04,xx,confirmed,book'),
                          ('joins.csv','T01,T02,confirmed,again'),
                          ('joins.csv','T01,T04,confirmed,')]:
            with self.subTest(row=row):
                shutil.copyfile(ROOT/'examples/training'/file, self.src/file)
                self.append(file,row)
                res = self.run_report()
                self.assertEqual(res.returncode, 2)
                self.assertIn(file+':',res.stderr)
                self.assertFalse(self.dest.exists())
                shutil.copyfile(ROOT/'examples/training'/file, self.src/file)

    def test_freezes_prior_export(self):
        self.assertEqual(self.run_report().returncode, 0)
        before = (self.dest/'report.json').read_bytes()
        self.append('sherds.csv', 'T07,101,grey,jar,rim,13,b7')
        self.assertIn('output exists', self.run_report().stderr)
        self.assertEqual(before, (self.dest/'report.json').read_bytes())

    def test_all_graphs_against_exhaustive_assignments(self):
        ids = ['A','B','C','D']
        edges = list(combinations(ids,2))
        sherds = {sid:{'rim_percent':'0'} for sid in ids}
        assignments = [dict(zip(ids, x)) for x in product(range(4),repeat=4)]
        for mask in range(64):
            pairs = [edge for i,edge in enumerate(edges) if mask & (1<<i)]
            joins = [dict(left=a,right=b,status='confirmed') for a,b in pairs]
            _, units = link_components(sherds,joins)
            valid = [len(set(row.values())) for row in assignments if all(row[a]==row[b] for a,b in pairs)]
            self.assertEqual(len(units),max(valid))
