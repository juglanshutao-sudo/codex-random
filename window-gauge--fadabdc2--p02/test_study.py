from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import io
import unittest
from study import paired_interval, run_trial, replay, parse_measurements


class StudyChecks(unittest.TestCase):
    def test_resample_entire_pairs(self):
        self.assertEqual(paired_interval([(1, 2), (2, 4), (5, 10)], 100), (0.5, 0.5, 0.5))

    def test_raw_trace_oracle(self):
        data = [float(i % 3) for i in range(40)]
        raw = io.StringIO()
        from study import trace_writer
        writer = trace_writer(raw)
        run_trial(data, 'test', 4, 4, writer=writer, widths=(9, 7), stride=3,
                  pane=8, percents=(50,))
        rows = list(csv.DictReader(io.StringIO(raw.getvalue())))
        self.assertEqual(len(rows), 11 * 3)
        for row in rows:
            n = int(row['end'])
            width = int(row['width'])
            truth = sorted(data[n-width:n])
            self.assertEqual(float(row['exact']), truth[(width-1)//2])
            self.assertEqual(int(row['cutoff']), n - width)
            if row['estimate']:
                self.assertIn(float(row['estimate']), truth)

    def test_pooled_fractional_mass_at_exact_percentile(self):
        reviews = Path(__file__).resolve().parent / 'docs' / 'reviews'
        cases = [('P02-beta/edge.csv', 16, 20, 760),
                 ('P02-alpha/rounding.csv', 15, 32, 739426)]
        for file, width, end, expected in cases:
            output = io.StringIO()
            with (reviews / file).open() as source:
                replay(source, output, 0, 3, [width], 1, 12, [75])
            row = next(r for r in csv.DictReader(io.StringIO(output.getvalue()))
                       if int(r['end']) == end and r['method'] == 'pooled')
            self.assertEqual(float(row['estimate']), expected, file)

    def test_bad_input(self):
        for txt in ('value\n1\nNaN\n', 'other\n1\n', 'value\n', 'value\n1,2\n'):
            with self.assertRaises(ValueError):
                list(parse_measurements(io.StringIO(txt)))
