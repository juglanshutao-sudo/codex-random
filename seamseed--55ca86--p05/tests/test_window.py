import csv
from fractions import Fraction
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from seamseed import audit
from window_report import parse_endpoint
from test_review import frame

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / 'data/ge-wlf.ms3'
START = '2024-04-30T23:59:30Z'
END = '2024-05-01T00:03:30Z'
WINDOW = parse_endpoint(START), parse_endpoint(END)


class WindowCases(unittest.TestCase):
    def test_crossing_midnight_witness_and_expected_channel(self):
        report = audit([SAMPLE], window=WINDOW, expected_sources=['FDSN:XX_ABSENT__H_H_Z'])
        daily = {(d['source'], d['utc_date']): d for d in report['window']['days']}
        self.assertEqual(len(daily), 8)
        z = 'FDSN:GE_WLF__B_H_Z'
        april, may = (daily[z, day] for day in ('2024-04-30', '2024-05-01'))
        self.assertEqual(april['covered_ns'], '19650000000')
        self.assertEqual(may['covered_ns'], '188950000000')
        self.assertEqual(april['covered_intervals'][-1]['end_record']['offset'], 0)
        self.assertEqual(may['covered_intervals'][0]['start_record']['offset'], 0)
        self.assertEqual([g['duration_ns'] for g in may['uncovered_intervals']], ['1000', '21049999000'])
        self.assertEqual(may['uncovered_intervals'][0]['right_record']['offset'], 539)
        absent = daily['FDSN:XX_ABSENT__H_H_Z', '2024-05-01']['uncovered_intervals'][0]
        self.assertEqual((absent['kind'], absent['left_record'], absent['right_record']),
                         ('whole_slice', None, None))
        for day in daily.values():
            self.assertEqual(Fraction(day['covered_ns']) + Fraction(day['uncovered_ns']), int(day['duration_ns']))

    def test_duplicate_reordering_and_crc_exclusion(self):
        base = audit([SAMPLE], window=WINDOW)['window']['days']
        for stem in ('duplicate', 'shuffled'):
            changed = audit([ROOT/'demo/scenarios'/f'{stem}.ms3'], window=WINDOW)['window']['days']
            self.assertEqual([s['covered_ns'] for s in changed], [s['covered_ns'] for s in base])
        rows = audit([ROOT/'demo/scenarios/bad-crc.ms3'], window=WINDOW)['window']['days']
        found = [g for d in rows for g in d['uncovered_intervals'] if g['duration_ns'] == '20550000000']
        self.assertEqual(len(found), 1)
        self.assertEqual((found[0]['left_record']['offset'], found[0]['right_record']['offset']), (539, 1617))

    def test_empty_whole_leap_day_and_touching_window_edges(self):
        leap = (parse_endpoint('2016-12-31'), parse_endpoint('2017-01-01'))
        rows = audit([SAMPLE], window=leap)['window']['days']
        self.assertTrue(all(d['uncovered_ns'] == '86401000000000' and d['intersecting_records'] == 0 for d in rows))
        window = (parse_endpoint('2024-05-01T00:00:01.150000000Z'), parse_endpoint('2024-05-01T00:00:01.150001000Z'))
        day = next(d for d in audit([SAMPLE], window=window)['window']['days'] if d['source'].endswith('_Z'))
        self.assertEqual((day['covered_ns'], day['intersecting_records']), ('0', 0))
        with self.assertRaises(ValueError):
            parse_endpoint('2024-02-30')
        with self.assertRaises(ValueError):
            parse_endpoint('2024-05-01T00:00:00.1234567891Z')

    def test_fractional_boundary_and_csv_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'one.ms3'
            p.write_bytes(frame(1, bytes(4), rate=3))
            window = (parse_endpoint('2024-05-01'), parse_endpoint('2024-05-01T00:00:01Z'))
            d = audit([p], window=window)['window']['days'][0]
            self.assertEqual(d['coverage_fraction'], '1/3')
            self.assertEqual(d['uncovered_intervals'][0]['start_offset_ns'], '1000000000/3')
        r = subprocess.run([sys.executable, str(ROOT/'seamseed.py'), '--window', START, END,
                            '--format', 'gap-csv', str(SAMPLE)], text=True, capture_output=True)
        self.assertEqual(r.returncode, 0)
        rows = list(csv.DictReader(io.StringIO(r.stdout)))
        self.assertEqual(len(rows), 9)
        self.assertEqual(rows[-3]['right_offset'], '0')
        for args in (['--format', 'daily-csv'], ['--window', END, START]):
            r = subprocess.run([sys.executable, str(ROOT/'seamseed.py'), *args, str(SAMPLE)], capture_output=True)
            self.assertEqual(r.returncode, 2)
