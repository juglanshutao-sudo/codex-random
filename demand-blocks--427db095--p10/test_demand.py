from copy import deepcopy
import json
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

from demand import A, E

PUBLIC = Path(__file__).parent / 'examples/green-button-nine-days.xml'


def fixture(path, rows, *, exp=0, unit=72, direction=1, accumulation=4, duration=3600):
    root = ET.Element(A + 'feed')

    def resource(href, kind, links):
        entry = ET.SubElement(root, A + 'entry')
        for rel, url in [('self', href), *links]:
            ET.SubElement(entry, A + 'link', rel=rel, href=url)
        return ET.SubElement(ET.SubElement(entry, A + 'content'), E + kind)

    for meter, values in [('shop', rows), ('annex', [(0, 3600, 999999)])]:
        bucket = '/collection/' + meter
        block = resource('/block/' + meter, 'IntervalBlock', [('up', bucket)])
        span = ET.SubElement(block, E + 'interval')
        ET.SubElement(span, E + 'start').text = '0'
        ET.SubElement(span, E + 'duration').text = str(duration)
        for start, length, raw in values:
            row = ET.SubElement(block, E + 'IntervalReading')
            t = ET.SubElement(row, E + 'timePeriod')
            ET.SubElement(t, E + 'start').text = str(start)
            ET.SubElement(t, E + 'duration').text = str(length)
            ET.SubElement(row, E + 'value').text = str(raw)
        resource('/' + meter, 'MeterReading', [('related', '/definition'), ('related', bucket)])
    r = resource('/definition', 'ReadingType', [])
    for k, v in dict(uom=unit, accumulationBehaviour=accumulation, flowDirection=direction,
                     commodity=1, kind=12, powerOfTenMultiplier=exp).items():
        ET.SubElement(r, E + k).text = str(v)
    ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


def cli(path, *args, status):
    p = subprocess.run([sys.executable, '-B', str(PUBLIC.parents[1] / 'demand.py'), str(path), *args],
                       capture_output=True, text=True)
    if status == 2 and p.returncode == 2 and p.stdout:
        raise AssertionError('输入无效时不得产生排名')
    if p.returncode != status:
        raise AssertionError((p.returncode, p.stderr))
    return json.loads(p.stdout) if p.stdout else p.stderr


class Workflow(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'two.xml'
        self.rows = [(0, 900, 100), (900, 900, 300), (1800, 900, 450), (2700, 900, 350)]
        self.args = ['audit', '--origin', '1970-01-01T00:00:00Z', '--minutes', '30']

    def audit(self, rows, status=0, **types):
        fixture(self.path, rows, **types)
        return cli(self.path, *self.args, '--meter', '/shop', status=status)

    def test_selection_order_multiplier_and_hand_baseline(self):
        result = self.audit(self.rows[::-1], exp=-1)
        self.assertEqual(list(cli(self.path, 'meters', status=0)), ['/shop', '/annex'])
        self.assertIn('唯一电表', cli(self.path, *self.args, status=2))
        self.assertEqual([r['kw'] for r in result['ranking']], ['0.16', '0.08'])
        self.assertEqual(result['ranking'][0]['records'], ['B1#2', 'B1#1'])
        self.assertEqual(result['readings']['B1#1']['raw'], 350)
        self.assertEqual(result['reading_count'], 4)

    def test_missing_overlap_and_boundaries(self):
        g = self.audit(self.rows[:-1])
        self.assertEqual(g['ranking'][0]['kw'], '0.8')
        self.assertEqual(g['excluded'][0]['issues'][0]['start'], '1970-01-01T00:45:00Z')
        self.assertEqual(self.audit(self.rows + self.rows[:1])['excluded'][0]['issues'][0]['reason'], 'overlap')
        c = self.audit([(0, 2100, 400), (2100, 1500, 400)], status=3)
        self.assertEqual([r['issues'][0]['reason'] for r in c['excluded']], ['cross_boundary'] * 2)

    def test_empty_declared_window_and_ties(self):
        g = self.audit([], status=3)
        self.assertEqual(len(g['excluded']), 2)
        t = self.audit([(0, 1800, 0), (1800, 1800, 0)])
        self.assertEqual(len(t['peak_starts']), 2)
        self.assertEqual(t['ranking'][0]['kw'], '0')

    def test_failures(self):
        for flags in [dict(unit=38), dict(direction=19), dict(accumulation=3)]:
            self.assertIn('ReadingType', self.audit(self.rows, status=2, **flags))
        self.assertIn('duration', self.audit([(0, 0, 10)], status=2))

    def test_review_ambiguous_period_and_malformed_integer(self):
        args = ('audit', '--minutes', '120', '--origin', '2014-01-01T05:00:00Z')
        for change in ('period', 'underscore', 'valid_whitespace'):
            with self.subTest(change=change):
                tree = ET.parse(PUBLIC)
                first = tree.find('.//' + E + 'IntervalReading')
                if change == 'period':
                    replica = deepcopy(first.find(E + 'timePeriod'))
                    stamp = replica.find(E + 'start')
                    stamp.text = str(int(stamp.text) + 86400)
                    first.append(replica)
                else:
                    first.find(E + 'value').text = '9_999_999' if change == 'underscore' else '  +00273\n'
                tree.write(self.path, encoding='utf-8')
                if change == 'valid_whitespace':
                    self.assertEqual(cli(self.path, *args, status=0)['ranking'][0]['kw'], '1.365')
                else:
                    error = cli(self.path, *args, status=2)
                    self.assertIn('timePeriod' if change == 'period' else 'value', error)

    def test_statement_coverage_and_claim(self):
        fixture(self.path, self.rows)
        def check(begin, end, claim, status=0):
            return cli(self.path, 'statement', '--meter', '/shop', '--minutes', '30',
                       '--origin', '1970-01-01T00:00:00Z', '--from', begin, '--until', end,
                       '--billed-kw', claim, status=status)
        start = '1970-01-01T00:00:00Z'
        end = '1970-01-01T01:00:00Z'
        early = '1969-12-31T23:30:00Z'
        result = check(start, end, '1.60')
        self.assertEqual(result['verdict'], 'exact_match')
        self.assertEqual([r['raw'] for r in result['peaks'][0]['contributors']], [450, 350])
        self.assertEqual(check(start, end, '2')['verdict'], 'observed_below_statement')
        self.assertEqual(check(early, end, '1')['verdict'], 'observed_above_statement')
        gap = check(early, end, '1.6')
        self.assertEqual((gap['expected_blocks'], gap['complete_blocks'], gap['verdict']),
                         (3, 2, 'insufficient_coverage'))
        empty = check(early, start, '0', status=3)
        self.assertEqual((empty['verdict'], empty['observed_max_kw']), ('no_complete_blocks', None))
        self.assertIn('块界', check('1970-01-01T00:01:00Z', end, '1', 2))
        self.assertIn('billed-kw', check(start, end, 'nan', 2))

    def test_external_export_and_offset_equivalence(self):
        def report(origin):
            return cli(PUBLIC, 'audit', '--minutes', '120', '--origin', origin, status=0)
        a = report('2014-01-01T05:00:00Z')
        self.assertEqual(a, report('2014-01-01T00:00:00-05:00'))
        self.assertEqual((a['reading_count'], len(a['ranking']), len(a['peak_starts'])), (216, 108, 44))
        self.assertEqual(a['ranking'][0]['kw'], '1.365')
        self.assertTrue(any(r['start'][:10] != r['end'][:10] for r in a['ranking']))
        self.assertEqual(len(report('2014-01-01T06:00:00Z')['excluded']), 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
