import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from clock_axis import utc_start, utc_label
from seamseed import audit, crc32c, record_crc
from tools.scenarios import build, frames, with_rate

ROOT = Path(__file__).resolve().parents[1]


class Boundaries(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.parts = frames((ROOT / 'data/ge-wlf.ms3').read_bytes())

    def report(self, data, tol=1000):
        p = self.dir / 'case.ms3'
        p.write_bytes(data)
        return audit([p], tol)

    def test_observed_and_jitter(self):
        a = audit([ROOT / 'data/ge-wlf.ms3'])
        self.assertEqual([s['trusted_records'] for s in a['sources']], [9, 10, 10])
        self.assertEqual(sum(r['samples'] for r in a['records']), 12201)
        self.assertTrue(all(r['crc_stored'] == r['crc_computed'] for r in a['records']))
        self.assertEqual(a['event_counts'], {'within_tolerance': 3})
        self.assertTrue(all(s['uncovered_in_span_ns'] == '1000' for s in a['sources']))
        self.assertEqual(audit([ROOT / 'data/ge-wlf.ms3'], 0)['event_counts'], {'gap': 3})

    def test_removed_duplicate_shuffled_bad_crc_rate(self):
        build(self.dir)
        base = audit([ROOT / 'data/ge-wlf.ms3'])
        reports = {p.stem: audit([p]) for p in self.dir.glob('*.ms3')}
        def events(key, kind):
            return [e for e in reports[key]['events'] if e['kind'] == kind]
        self.assertEqual([e['duration_ns'] for e in events('removed', 'gap')], ['20550000000'])
        self.assertEqual([e['duration_ns'] for e in events('duplicate', 'duplicate')], ['20950000000'])
        self.assertEqual([s['covered_ns'] for s in reports['duplicate']['sources']],
                         [s['covered_ns'] for s in base['sources']])
        self.assertEqual(reports['shuffled']['sources'], base['sources'])
        self.assertEqual(len(events('shuffled', 'out_of_order')), 1)
        bad = [r for r in reports['bad-crc']['records'] if r['issues']]
        self.assertEqual([(r['offset'], r['issues']) for r in bad], [(1078, ['crc_mismatch'])])
        self.assertEqual([e['duration_ns'] for e in events('bad-crc', 'gap')], ['20550000000'])
        self.assertEqual(len(events('rate', 'rate_change')), 2)
        self.assertTrue(events('rate', 'overlap'))

    def test_nested_frontier_and_multiple_files(self):
        # Long A contains B, then exactly touches C. Previous-record-only gives a false gap.
        a = with_rate(self.parts[2], -1)
        b = self.parts[3]
        c = bytearray(self.parts[4])
        struct.pack_into('<I', c, 4, 800001000)
        c[12:15] = bytes((0, 7, 13))
        struct.pack_into('<I', c, 28, record_crc(c[:40], c[40:]))
        paths = [self.dir / 'a.ms3', self.dir / 'b.ms3']
        paths[0].write_bytes(a + b)
        paths[1].write_bytes(c)
        report = audit(paths, 0)
        self.assertNotIn('gap', report['event_counts'])
        self.assertEqual(report['event_counts']['overlap'], 1)
        self.assertEqual(report['events'][1]['duration_ns'], '20700000000')
        self.assertEqual(report['sources'][0]['uncovered_in_span_ns'], '0')

    def test_leap_day_leap_second(self):
        a = utc_start(2016, 366, 23, 59, 59, 1)
        b = utc_start(2016, 366, 23, 59, 60, 1)
        c = utc_start(2017, 1, 0, 0, 0, 1)
        self.assertEqual(c-a, 2_000_000_000)
        self.assertEqual(utc_label(b), '2016-12-31T23:59:60.000000001Z')
        self.assertEqual(utc_label(c), '2017-01-01T00:00:00.000000001Z')
        with self.assertRaises(ValueError):
            utc_start(2021, 366, 0, 0, 0, 0)
        with self.assertRaises(ValueError):
            utc_start(2024, 366, 23, 59, 60, 0)

    def test_invalid_framing_and_semantics(self):
        for data, reason in [(b'', 'empty_input'), (b'abc', 'truncated_header'),
                             (bytes(40), 'invalid_signature'), (self.parts[0][:-1], 'truncated_body')]:
            self.assertEqual(self.report(data)['file_problems'][0]['reason'], reason)
        self.assertEqual(self.report(with_rate(self.parts[0], 0.0))['records'][0]['issues'], ['invalid_rate'])
        excessive = bytearray(self.parts[0][:40])
        struct.pack_into('<I', excessive, 36, 2**32 - 1)
        self.assertEqual(self.report(excessive)['file_problems'][0]['reason'], 'record_size_limit')
        self.assertEqual(crc32c(b'123456789'), 0xe3069283)

    def test_header_only_fractional_period(self):
        only = bytearray(self.parts[0][:58])
        struct.pack_into('<dI', only, 16, 0, 0)
        only[15] = 0
        struct.pack_into('<HI', only, 34, 0, 0)
        struct.pack_into('<I', only, 28, record_crc(only[:40], only[40:]))
        report = self.report(only + with_rate(self.parts[0], 3.0))
        self.assertEqual(report['records'][0]['coverage_status'], 'no_samples')
        self.assertIsNone(report['records'][0]['timing_quality'])
        self.assertEqual(report['records'][1]['period_ns'], '1000000000/3')

    def test_cli_bad_input_still_returns_json(self):
        result = subprocess.run([sys.executable, str(ROOT/'seamseed.py'), '--format', 'json',
                                 str(self.dir/'missing')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)['file_problems'][0]['reason'], 'read_failure')


if __name__ == '__main__':
    unittest.main()
