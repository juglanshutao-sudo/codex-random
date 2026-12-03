import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import edge_year as e

ROOT = Path(__file__).resolve().parent


class EdgeYear(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = e.load_table()

    def item(self, mark, **changes):
        item = dict(id='A', manufacturer='Kodak', gauge_mm=16, origin='US',
                    mark=mark, attribution='carrier', source='specimen')
        return e.evaluate(dict(item, **changes), self.table)

    def test_source_rows(self):
        cases = {'○▲': [1923, 1943, 1963], 'circle': [1936, 1956, 1976],
                 'OOO': [1928, 1948], '++': [1968], 'XTX': [1983],
                 'TO': [1926, 1946, 1966], '●□×': [1982], '■○○': [2005]}
        for mark, years in cases.items():
            with self.subTest(mark=mark):
                self.assertEqual(self.item(mark)['years'], years)

    def test_country_cycles_and_union(self):
        self.assertEqual(self.item('+', origin='UK')['years'], [1929, 1948, 1969])
        self.assertEqual(self.item('+', origin=None)['years'], [1929, 1948, 1949, 1969])
        self.assertEqual(self.item('diamond circle', origin='CA')['years'], [1932, 1943])
        ca = self.item('++', origin='CA')['surviving'][0]
        self.assertEqual(len(ca['sources']), 2)
        self.assertTrue(ca['sources'][1]['url'].endswith('#page=1'))

    def test_table_has_one_code_per_covered_year_origin(self):
        for country, first in [('US', 1923), ('GB', 1923), ('CA', 1925)]:
            years = [r['year'] for r in self.table if r['origin'] == country]
            self.assertEqual(sorted(years), list(range(first, 2006)))

    def test_france_and_germany(self):
        for country, codes in [('FR', ['HHH', 'HSH', 'SHH', 'HHS', 'SSH', 'HSS']),
                               ('DE', ['SSS', 'OSO', 'SOO', 'OOS', 'SOS', 'SSO'])]:
            for y, code in enumerate(codes, 1934):
                r = self.item(code, origin=country)
                self.assertEqual(r['years'], [y])
                self.assertEqual(r['surviving'][0]['within_year']['state'], 'unmeasured')
            self.assertEqual(len([r for r in self.table if r['origin'] == country]), 6)
        self.assertEqual(self.item('●■●', origin='DE')['years'], [1935])
        self.assertEqual(self.item('●■●', origin='US')['years'], [2002])
        self.assertEqual(self.item('●■●', origin=None)['years'], [1935, 2002])

    def test_film_m_gap_is_evidence_for_local_rows_only(self):
        for inch, verified, state, months in [
            ('1/16', True, 'matched', [1, 6]), ('0.1875', True, 'matched', [7, 12]),
            ('3/16', True, 'matched', [7, 12]), ('1/8', True, 'unlisted_spacing', None),
            ('0.062499', True, 'unlisted_spacing', None),
            ('1/16', False, 'unverified', None), (None, False, 'unmeasured', None)]:
            gap = dict(inches=inch, verified=verified, source='inspection card 2')
            with self.subTest(inch=inch, verified=verified):
                r = self.item('HSH', origin='FR', film_m_gap=gap)
                self.assertEqual(r['years'], [1935])
                period = r['surviving'][0]['within_year']
                self.assertEqual((period['state'], period['months']), (state, months))
                self.assertIn('page=2', period['rule_source'])
                collision = self.item('●■●', origin=None, film_m_gap=gap)
                self.assertEqual(collision['years'], [1935, 2002])
                for row in collision['surviving']:
                    self.assertEqual(row['within_year'], period if row['origin'] == 'DE' else None)
        for inch in (False, 0.0625, '-1', '1/0', '0', 'lots'):
            with self.subTest(inch=inch), self.assertRaises(ValueError):
                self.item('HSH', origin='FR', film_m_gap=dict(inches=inch, verified=True, source='x'))

    def test_unknowns_keep_transcription(self):
        for change in [dict(mark='●?'), dict(mark=None), dict(origin='IT'), dict(gauge_mm=None),
                       dict(gauge_mm=8), dict(manufacturer=None), dict(attribution='uncertain'),
                       dict(attribution='printed_through')]:
            mark = change.pop('mark', 'circle')
            res = self.item(mark, **change)
            self.assertEqual(res['status'], 'unresolved')
            self.assertEqual(res['observation']['mark'], mark)
        self.assertEqual(self.item('XXXX')['status'], 'no_table_match')

    def test_acquisition_range_and_evidence(self):
        ev = dict(kind='acquisition', earliest=1948, latest=1950, verified=True, source='receipt')
        m = dict(kind='manufacture', earliest=1940, latest=1945, verified=True, source='stock sheet')
        res = self.item('OT', evidence=[ev, m])
        self.assertEqual(res['years'], [1943])
        self.assertEqual([r['evidence_numbers'] for r in res['excluded']], [[2], [1, 2]])
        self.assertEqual(self.item('OT', evidence=[ev])['years'], [1923, 1943])
        self.assertEqual(self.item('++', evidence=[ev])['status'], 'evidence_conflict')
        for item in [dict(ev, verified=False), dict(ev, kind='context'), dict(ev, latest=None)]:
            self.assertEqual(self.item('OT', evidence=[item])['years'], [1923, 1943, 1963])
        self.assertEqual(self.item('OT', evidence=[dict(ev, earliest=None, latest=1943)])['years'], [1923, 1943])

    def test_archive_example_and_cli_determinism(self):
        for name in ('bench', 'hoogerhyde', 'border'):
            with self.subTest(name=name):
                path = ROOT / 'examples' / (name + '.json')
                cmd = [sys.executable, str(ROOT / 'edge_year.py'), str(path)]
                output = subprocess.check_output(cmd + ['--json'], cwd=ROOT.parent)
                self.assertEqual(json.loads(output), e.analyze(json.loads(path.read_text())))
                saved = (ROOT / 'evidence' / (name + '.txt')).read_bytes()
                self.assertEqual(subprocess.check_output(cmd), saved)
        report = e.analyze(json.loads((ROOT / 'examples/hoogerhyde.json').read_text()))
        self.assertEqual(report['results'][0]['years'], [1936, 1956, 1976])

    def test_unicode_and_literal_stock_letters(self):
        for mark in ('ß', 'ſ', 'ſT', '?', 'SD 2000'):
            with self.subTest(mark=mark):
                self.assertEqual(self.item(mark)['status'], 'unresolved')
        for fmt in ('literal', 'unknown'):
            r = self.item('ST', mark_format=fmt)
            self.assertEqual(r['normalized_mark'], None)
            self.assertEqual(r['years'], [])
            self.assertEqual(r['observation']['mark'], 'ST')
        self.assertEqual(self.item('ST', mark_format='symbols')['years'], [1927, 1947, 1967])

    def test_duplicate_json_fields_never_emit_partial_report(self):
        doc = json.loads((ROOT / 'examples/bench.json').read_text())
        raw = json.dumps(doc, ensure_ascii=False)
        for original, repeated in [
            ('"case":', '"case":"other", "case":'),
            ('"mark":', '"mark":"++", "mark":'),
            ('"verified":', '"verified":false, "verified":'),
            ('"latest":', '"latest":1910, "latest":'),
        ]:
            with self.subTest(original=original), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'case.json'
                path.write_text(raw.replace(original, repeated, 1), encoding='utf-8')
                proc = subprocess.run([sys.executable, str(ROOT / 'edge_year.py'), str(path),
                                       '--json'], text=True, capture_output=True)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stdout, '')
                self.assertIn('duplicate JSON key', proc.stderr)

    def test_validation(self):
        doc = json.loads((ROOT / 'examples/bench.json').read_text())
        for mod in [dict(id='',),dict(origin=[]),dict(evidence=None),dict(gauge_mm=True),
                    dict(evidence=[dict(doc['observations'][0]['evidence'][0], earliest=1960)])]:
            item = dict(doc['observations'][0], **mod)
            with self.subTest(mod=mod), self.assertRaises(ValueError):
                e.analyze(dict(case='a', observations=[item]))
        a = copy.deepcopy(doc['observations'][0])
        with self.assertRaises(ValueError):
            e.analyze(dict(case='a', observations=[a, a]))


if __name__ == '__main__':
    unittest.main()
