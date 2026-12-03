"""Exercise the normal CLI with official samples and targeted XML mutations."""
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
BOUND = BASE / 'examples/boundary'
OFF = BASE / 'examples/official'
RR_NS = {'': 'http://www.gleif.org/data/schema/rr/2016'}


class FilingMapTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.rr = BOUND / 'rr.xml'
        self.ex = BOUND / 'repex.xml'
        self.watch = BOUND / 'watchlist.txt'

    def cli(self, *more, fmt='json', success=True):
        result = subprocess.run([sys.executable, str(BASE / 'filing_map.py'), '--rr', str(self.rr),
                                 '--exceptions', str(self.ex), '--watchlist', str(self.watch),
                                 '--format', fmt, *map(str, more)], capture_output=True, text=True)
        if not success:
            self.assertEqual(result.returncode, 2, result)
            self.assertEqual(result.stdout, '')
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout) if fmt == 'json' else list(csv.DictReader(io.StringIO(result.stdout)))

    def official(self):
        self.rr = OFF / 'GoldenCopy_rr.xml'
        self.ex = OFF / 'GoldenCopy_repex.xml'
        self.watch = BASE / 'examples/watchlist.txt'

    def mutate(self, attribute, change):
        path = getattr(self, attribute)
        tree = ET.parse(path)
        change(tree.getroot())
        dest = self.work / path.name
        tree.write(dest, encoding='utf-8', xml_declaration=True)
        setattr(self, attribute, dest)

    def test_official_snapshot(self):
        self.official()
        data = self.cli('--as-of', '2021-11-10')
        self.assertEqual(data, json.loads((BASE / 'demo/official-map.json').read_text()))
        self.assertEqual(data['source_skew_seconds'], 7)
        self.assertEqual(data['summary']['covered_slots'], 14)
        self.assertEqual(data['ignored_non_parent_records_for_watchlist'], {'IS_FEEDER_TO': 1, 'IS_FUND-MANAGED_BY': 1})
        row = data['rows'][2]
        self.assertEqual(row['evidence'][0]['accounting_standards'], ['GOVERNMENT_ACCOUNTING_STANDARD'])
        self.assertEqual(row['parent_ids'], ['GOVERNMENTOFCANADA35'])
        self.assertIn('RENEWAL_DUE_PASSED', row['evidence'][0]['flags'])
        self.assertEqual(row['status'], 'REPORTED')

    def test_boundary_conflict_and_duplicates(self):
        data = self.cli()
        rows = data['rows']
        self.assertEqual([r['status'] for r in rows], ['CONFLICT', 'LAPSED', 'EXCEPTION', 'NOT_CURRENT'])
        self.assertEqual(len(rows[0]['parent_ids']), 2)
        self.assertEqual(len(rows[0]['evidence']), 4)
        self.assertEqual(len({e['ref'] for e in rows[0]['evidence']}), 4)
        self.assertEqual(rows[2]['exception_reasons'], ['NON_PUBLIC', 'NO_LEI'])
        self.assertEqual(rows[3]['evidence'][0]['disposition'], 'outside_period')
        self.assertEqual(data['summary']['covered_pct'], 25)

    def test_exact_duplicates_do_not_create_conflict(self):
        def keep_first_two(root):
            collection = root[1]
            for record in list(collection)[2:]:
                collection.remove(record)
            root[0].find('{*}RecordCount').text = '2'
        def remove_first(root):
            root[1].remove(root[1][0])
            root[0].find('{*}RecordCount').text = '1'
        self.mutate('rr', keep_first_two)
        self.mutate('ex', remove_first)
        row = self.cli()['rows'][0]
        self.assertEqual(row['status'], 'REPORTED')
        self.assertEqual(len(row['evidence']), 2)
        self.assertEqual(len(row['parent_ids']), 1)

    def test_conflicting_exception_sets(self):
        def different_reasons(root):
            root[1][0].find('{*}LEI').text = root[1][1].findtext('{*}LEI')
        self.mutate('ex', different_reasons)
        self.assertEqual(self.cli()['rows'][2]['status'], 'CONFLICT')

    def test_ambiguous_registration_does_not_confirm_parent(self):
        def pending(root):
            root[1][3].find('Registration/RegistrationStatus', RR_NS).text = 'PENDING_TRANSFER'
        self.mutate('rr', pending)
        row = self.cli()['rows'][1]
        self.assertEqual(row['status'], 'AMBIGUOUS')
        self.assertEqual(row['parent_ids'], [])
        self.assertTrue(row['evidence'][0]['parent'])

    def test_retired_annulled_null_and_provisional(self):
        for rel, reg, id_type, want in [('INACTIVE', 'RETIRED', 'LEI', 'NOT_CURRENT'),
                                       ('ACTIVE', 'ANNULLED', 'LEI', 'NOT_CURRENT'),
                                       ('NULL', 'PUBLISHED', 'LEI', 'AMBIGUOUS'),
                                       ('ACTIVE', 'PUBLISHED', 'PNI', 'AMBIGUOUS')]:
            with self.subTest(rel=rel, reg=reg, id_type=id_type):
                def update(root):
                    rec = root[1][3]
                    rec.find('Registration/RegistrationStatus', RR_NS).text = reg
                    rec.find('Relationship/RelationshipStatus', RR_NS).text = rel
                    rec.find('Relationship/EndNode/NodeIDType', RR_NS).text = id_type
                self.mutate('rr', update)
                self.assertEqual(self.cli()['rows'][1]['status'], want)

    def test_future_registration(self):
        self.mutate('rr', lambda r: setattr(r[1][3].find('Registration/LastUpdateDate', RR_NS),
                                            'text', '2026-01-01T00:00:00Z'))
        row = self.cli()['rows'][1]
        self.assertEqual(row['status'], 'AMBIGUOUS')
        self.assertIn('REGISTRATION_TIMELINE_INCONSISTENT', row['evidence'][0]['flags'])

    def test_negative_scope_checks(self):
        self.official()
        self.assertIn('same UTC snapshot day', self.cli('--lei', OFF / 'GoldenCopy_lei.xml', success=False))
        self.assertIn('same UTC snapshot day', self.cli('--as-of', '2021-11-09', success=False))
        self.assertIn('span 7s', self.cli('--max-skew-seconds', 6, success=False))
        self.mutate('rr', lambda r: setattr(r[0].find('{*}FileContent'), 'text', 'GLEIF_DELTA_PUBLISHED'))
        self.assertIn('not a full published snapshot', self.cli(success=False))

    def test_name_enrichment_from_matched_date(self):
        self.official()
        # A controlled timestamp mutation exercises the adapter. This is not an official matched file.
        tree = ET.parse(OFF / 'GoldenCopy_lei.xml')
        tree.getroot()[0].find('{*}ContentDate').text = '2021-11-10T05:21:24Z'
        p = self.work / 'mock-matched-lei.xml'
        tree.write(p, encoding='utf-8')
        row = self.cli('--lei', p, fmt='csv')[2]
        self.assertEqual(row['child_name'], 'Canadian Air Transport Security Authority')
        self.assertEqual(json.loads(row['evidence_json'])[0]['ref'], row['evidence_refs'])
        data = self.cli('--lei', p)
        self.assertEqual(data['names'][row['child_lei']]['lei_registration_status'], 'ISSUED')

    def test_damaged_count_wrong_namespace_and_invalid_watch(self):
        self.mutate('rr', lambda r: setattr(r[0].find('{*}RecordCount'), 'text', '500'))
        self.assertIn('parsed 5 records', self.cli(success=False))
        self.rr = self.ex
        self.assertIn('expected RelationshipData', self.cli(success=False))
        self.watch = self.work / 'bad.txt'
        self.watch.write_text('529900P5TAD0ABFTMV11\n')
        self.assertIn('check digits', self.cli(success=False))

    def test_future_window_and_ignored_filing_window(self):
        def update(root):
            per = root[1][3].find('Relationship/RelationshipPeriods/RelationshipPeriod', RR_NS)
            per.find('{*}StartDate').text = '2024-07-01T00:00:00Z'
        self.mutate('rr', update)
        row = self.cli()['rows'][1]
        self.assertEqual(row['status'], 'NOT_CURRENT')
        def update_kind(root):
            t = root[1][3].find('Relationship/RelationshipPeriods/RelationshipPeriod/PeriodType', RR_NS)
            t.text = 'DOCUMENT_FILING_PERIOD'
        self.mutate('rr', update_kind)
        row = self.cli()['rows'][1]
        self.assertEqual(row['status'], 'LAPSED')
        self.assertIn('NO_RELATIONSHIP_PERIOD', row['evidence'][0]['flags'])

    def test_self_parent_for_both_roles(self):
        for n, role in [(0, 'ultimate'), (1, 'direct')]:
            with self.subTest(role=role):
                self.official()
                def make_self(root):
                    rec = root[1][n]
                    rec.find('.//{*}EndNode/{*}NodeID').text = rec.findtext('.//{*}StartNode/{*}NodeID')
                self.mutate('rr', make_self)
                data = self.cli()
                pair = [r for r in data['rows'] if r['child_lei'] == '5493007BPZS3LU7J0U61']
                row, other = sorted(pair, key=lambda r: r['role'] != role)
                self.assertEqual((row['status'], other['status'], data['summary']['covered_slots']),
                                 ('AMBIGUOUS', 'REPORTED', 13))
                self.assertEqual(row['parent_ids'], [])
                self.assertEqual(row['evidence'][0]['ref'], f'rr:RelationshipRecord[{n+1}]')
                self.assertEqual(row['evidence'][0]['parent'], row['child_lei'])
                self.assertIn('SELF_PARENT', row['evidence'][0]['flags'])

    def test_nanosecond_edges_and_precise_error(self):
        cases = [('StartDate', '2021-11-10T05:21:24.00000000000Z', 'REPORTED'),
                 ('StartDate', '2021-11-10T05:21:24.0000001Z', 'NOT_CURRENT'),
                 ('EndDate', '2021-11-10T05:21:23.999999999Z', 'NOT_CURRENT'),
                 ('EndDate', '2021-11-10T06:21:24.000000000+01:00', 'REPORTED'),
                 ('StartDate', '2021-11-10T05:21:24.0000000001Z', 'error')]
        for key, value, status in cases:
            with self.subTest(value=value):
                self.official()
                def set_bound(root):
                    per = root[1][0].find('.//{*}RelationshipPeriod')
                    field = per.find('{*}' + key)
                    if field is None:
                        field = ET.SubElement(per, '{' + RR_NS[''] + '}' + key)
                    field.text = value
                self.mutate('rr', set_bound)
                if status == 'error':
                    self.assertIn('RelationshipRecord[1]: fraction finer than one nanosecond', self.cli(success=False))
                else:
                    data = self.cli()
                    self.assertEqual(data['rows'][3]['status'], status)
                    self.assertEqual(data['summary']['covered_slots'], 14 if status == 'REPORTED' else 13)

    def test_csv_and_json_align(self):
        self.official()
        csv_rows = self.cli(fmt='csv')
        with (BASE / 'demo/official-map.csv').open(newline='') as f:
            self.assertEqual(csv_rows, list(csv.DictReader(f)))
        for row, record in zip(csv_rows, self.cli()['rows'], strict=True):
            self.assertEqual(row['status'], record['status'])
            self.assertEqual(json.loads(row['evidence_json']), record['evidence'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
