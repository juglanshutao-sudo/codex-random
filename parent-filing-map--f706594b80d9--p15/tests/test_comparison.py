"""Integration tests for changes between two publications. Run with plain Python."""
import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parents[1]
CASE = BASE / 'examples/audit'
RELEASES = BASE / 'examples/releases'


class CompareTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.paths = {f'--{p}-{kind}': CASE / f'{p}-{file}.xml'
                      for p in ('before', 'after') for kind, file in [('rr','rr'), ('exceptions','repex')]}
        self.watch = ['--watchlist', CASE/'watchlist.txt']

    def run_cli(self, *, fmt='json', ok=True):
        args = [v for pair in self.paths.items() for v in pair]
        run = subprocess.run([sys.executable, '-B', str(BASE/'compare_filings.py'), *map(str, args),
                              *map(str, self.watch), '--format', fmt], capture_output=True, text=True)
        if not ok:
            self.assertEqual(run.returncode, 2)
            self.assertEqual(run.stdout, '')
            self.assertNotIn('Traceback', run.stderr)
            return run.stderr
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout) if fmt == 'json' else list(csv.DictReader(io.StringIO(run.stdout)))

    def edit(self, side, kind, transform):
        flag = '--' + side + '-' + kind
        tree = ET.parse(self.paths[flag])
        transform(tree.getroot())
        path = self.tmp / (side+'-'+kind+'.xml')
        tree.write(path)
        self.paths[flag] = path

    def official(self, fixed):
        periods = (RELEASES/'2021-11-18', RELEASES/'2022-02-09')
        for side, d in zip(('before','after'), periods):
            self.paths[f'--{side}-rr'] = d/'rr.xml'
            self.paths[f'--{side}-exceptions'] = d/'repex.xml'
        self.watch = (['--watchlist', RELEASES/'fixed-watchlist.txt'] if fixed else
                      ['--before-watchlist', periods[0]/'watchlist.txt', '--after-watchlist', periods[1]/'watchlist.txt'])

    def test_audit_case_all_four_outcomes(self):
        data = self.run_cli()
        self.assertEqual(data, json.loads((BASE/'demo/changes-audit-case.json').read_text()))
        rows = data['rows']
        self.assertEqual([r['observation'] for r in rows], ['REPORTED_PARENT_CHANGED', 'FILING_TO_EXCEPTION',
                                                            'RELATIONSHIP_TIME_BOUNDARY', 'NO_EVIDENCE_BOTH'])
        self.assertEqual(rows[1]['before']['evidence'][0]['ref'], 'rr:RelationshipRecord[2]')
        self.assertEqual(rows[1]['after']['evidence'][0]['ref'], 'repex:Exception[1]')
        self.assertEqual(rows[2]['before']['parent_ids'], [rows[2]['after']['evidence'][0]['parent']])

    def test_official_fixed_population_and_separate_lists(self):
        for fixed in (False, True):
            with self.subTest(fixed=fixed):
                self.official(fixed)
                data = self.run_cli()
                saved = 'fixed' if fixed else 'release-rosters'
                self.assertEqual(data, json.loads((BASE/'demo'/f'changes-{saved}.json').read_text()))
                csv_rows = self.run_cli(fmt='csv')
                with (BASE/'demo'/f'changes-{saved}.csv').open(newline='') as f:
                    self.assertEqual(csv_rows, list(csv.DictReader(f)))
                for r, c in zip(data['rows'], csv_rows, strict=True):
                    for p in ('before','after'):
                        self.assertEqual(c[f'{p}_status'], r[p]['status'] if r[p] else 'OUTSIDE_WATCHLIST')
                        if r[p]:
                            self.assertEqual(r[p]['evidence'], json.loads(c[f'{p}_evidence_json']))
                summary = data['comparison']
                self.assertEqual(summary['union_slots'], 58)
                self.assertEqual(summary['comparable_slots'], 58 if fixed else 0)
                self.assertEqual(summary['before_coverage_on_comparable_slots']['percent'], 24.14 if fixed else None)
                self.assertEqual(summary['after_coverage_on_comparable_slots']['percent'], 62.07 if fixed else None)

    def test_overlap_of_separate_lists(self):
        first, second = (CASE/'watchlist.txt').read_text().splitlines()
        watch = self.tmp/'overlap.txt';watch.write_text(second+'\n'+second+'\n')
        self.watch = ['--before-watchlist', CASE/'watchlist.txt','--after-watchlist',watch]
        data = self.run_cli()
        self.assertEqual(data['comparison']['comparable_slots'], 2)
        self.assertEqual(data['comparison']['left_slots'], 2)
        self.assertEqual([r['observation'] for r in data['rows'] if r['child_lei'] == first], ['WATCHLIST_LEFT']*2)

    def test_scope_change_preserves_both_sides(self):
        def lou(root):
            header = root[0]
            header.find('{*}FileContent').text = 'LOU_FULL_PUBLISHED'
            ET.SubElement(header, root.tag.split('}')[0]+'}Originator').text = '5493007BPZS3LU7J0U61'
        for kind in ('rr','exceptions'):
            self.edit('after', kind, lou)
        data = self.run_cli()
        self.assertFalse(data['same_publication_scope'])
        self.assertEqual(data['comparison']['comparable_slots'], 0)
        self.assertEqual(data['comparison']['observations'], {'PUBLICATION_SCOPE_CHANGED': 4})
        self.assertTrue(data['rows'][0]['before']['evidence'] and data['rows'][0]['after']['evidence'])

    def test_exception_reasons_then_return_to_reported_parent(self):
        def before_ex(root):
            source = ET.parse(CASE/'after-repex.xml').getroot()[1][0]
            source.find('{*}ExceptionReason').text = 'NO_LEI'
            root[1].append(source)
            root[0].find('{*}RecordCount').text = '1'
        def before_rr(root):
            root[1].remove(root[1][1])
            root[0].find('{*}RecordCount').text = str(len(root[1]))
        self.edit('before','exceptions',before_ex)
        self.edit('before','rr',before_rr)
        self.assertEqual(self.run_cli()['rows'][1]['observation'], 'EXCEPTION_REASONS_CHANGED')
        def after_ex(root):
            root[1].clear()
            root[0].find('{*}RecordCount').text = '0'
        def after_rr(root):
            root[1].append(ET.parse(CASE/'before-rr.xml').getroot()[1][1])
            root[0].find('{*}RecordCount').text = str(len(root[1]))
        self.edit('after','exceptions',after_ex)
        self.edit('after','rr',after_rr)
        self.assertEqual(self.run_cli()['rows'][1]['observation'], 'EXCEPTION_TO_REPORTED')

    def test_renewal_deadline_is_a_clock_flag(self):
        p1 = ET.parse(CASE/'before-rr.xml').findtext('.//{*}EndNode/{*}NodeID')
        def deadline(root):
            row = root[1][0]
            row.find('.//{*}EndNode/{*}NodeID').text = p1
            row.find('.//{*}NextRenewalDate').text = '2024-07-01T00:00:00Z'
        for side in ('before','after'):
            self.edit(side,'rr',deadline)
        row = self.run_cli()['rows'][0]
        self.assertEqual(row['observation'], 'AS_OF_FLAGS_CHANGED')
        self.assertEqual((row['before']['status'], row['after']['status']), ('REPORTED', 'REPORTED'))

    def test_order_and_choice_of_watchlists(self):
        for kind in ('rr', 'exceptions'):
            self.paths['--after-'+kind] = self.paths['--before-'+kind]
        self.assertIn('strictly later', self.run_cli(ok=False))
        self.watch += ['--before-watchlist', CASE/'watchlist.txt']
        self.assertIn('supply --watchlist alone', self.run_cli(ok=False))

    def test_fact_order_and_equivalent_times(self):
        def consistent_role(root):
            rec = root[1][0]
            rec.find('.//{*}EndNode/{*}NodeID').text = ET.parse(CASE/'before-rr.xml').findtext('.//{*}EndNode/{*}NodeID')
            rec.find('.//{*}RelationshipPeriod/{*}StartDate').text = '2024-06-01T03:00:00.000+03:00'
            root[1].remove(rec)
            root[1].append(rec)
        self.edit('after','rr',consistent_role)
        row = self.run_cli()['rows'][0]
        self.assertEqual(row['observation'], 'UNCHANGED')
        self.assertNotEqual(row['before']['evidence'][0]['ref'], row['after']['evidence'][0]['ref'])

    def test_status_review_and_evidence_edits(self):
        get_parent = lambda rec: rec.find('.//{*}EndNode/{*}NodeID')
        def change(root):
            get_parent(root[1][0]).text = get_parent(ET.parse(CASE/'before-rr.xml').getroot()[1][0]).text
            root[1][0].find('.//{*}RelationshipPeriod/{*}StartDate').text = '2024-06-02T00:00:00Z'
        self.edit('after','rr',change)
        self.assertEqual(self.run_cli()['rows'][0]['observation'], 'PERIOD_EVIDENCE_REVISED')
        self.edit('after','rr',lambda root: setattr(root[1][0].find('.//{*}RegistrationStatus'),'text','LAPSED'))
        self.assertEqual(self.run_cli()['rows'][0]['observation'], 'FILING_STATUS_CHANGED')
        self.edit('after','rr',lambda root: setattr(get_parent(root[1][0]),'text',
                                                    root[1][0].findtext('.//{*}StartNode/{*}NodeID')))
        self.assertEqual(self.run_cli()['rows'][0]['observation'], 'REVIEW_REQUIRED')


if __name__ == '__main__':
    unittest.main(verbosity=2)
