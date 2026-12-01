import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from damage import Frame, intervals, parse_frames, union_area
from oracle import fill, partitions


RECTS = [(7, 7, 8, 8), (7, 1, 8, 2), (2, 0, 3, 1), (0, 7, 1, 8)]


class DamageTests(unittest.TestCase):
    def test_counterexample(self):
        frame = Frame(RECTS)
        result = frame.compare(24)
        self.assertEqual({k: r['cost'] for k, r in result.items()},
                         {'separate': 100, 'bounds': 88, 'greedy': 79, 'exact': 68})
        self.assertEqual(result['exact']['groups'], [[0, 3], [1, 2]])
        self.assertEqual(result['greedy']['groups'], [[0, 1], [2, 3]])

    def test_frontier_by_explicit_partition_enumeration(self):
        for seed in range(32):
            rng = random.Random(seed)
            rs = []
            for _ in range(seed % 7 + 1):
                x, y, w, h = rng.choices(range(1, 8), k=4)
                rs.append((x, y, x + w, y + h))
            frame = Frame(rs)
            best = {}
            for gs in partitions(len(rs)):
                k = len(gs)
                v = fill(rs, gs)
                best[k] = min(v, best.get(k, v))
            self.assertEqual({k: fill(rs, gs) for k, gs in frame.frontier().items()}, best)

    def test_coverage_and_cost(self):
        rs = [(0, 0, 4, 4), (2, 2, 6, 6), (3, 3, 4, 4), (-1, 2, 0, 3)]
        frame = Frame(rs)
        for report in frame.compare(3).values():
            self.assertEqual(report['dirty_pixels'], 29)
            self.assertEqual(report['fill_pixels'], 29 + report['clean_pixels'] + report['repeat_pixels'])
            self.assertEqual(report['cost'], report['fill_pixels'] + 3 * report['regions'])
            for box, group in zip(report['boxes'], report['groups'], strict=True):
                for i in group:
                    x, y, r, b = rs[i]
                    self.assertTrue(box[0] <= x < r <= box[2] and box[1] <= y < b <= box[3])
            self.assertEqual(sorted(i for g in report['groups'] for i in g), list(range(4)))

    def test_union_by_distinct_grid_pixels(self):
        rng = random.Random(124)
        for _ in range(40):
            rs = []
            pixels = set()
            for _ in range(8):
                x, y = rng.randrange(-3, 6), rng.randrange(-3, 6)
                r, b = x + rng.randrange(1, 5), y + rng.randrange(1, 5)
                rs.append((x, y, r, b))
                pixels.update((a, c) for a in range(x, r) for c in range(y, b))
            self.assertEqual(union_area(rs), len(pixels))

    def test_rational_intervals(self):
        from fractions import Fraction
        frame = Frame(RECTS)
        exposed = intervals(frame)
        samples = {Fraction(i, 3) for i in range(180)}
        for item in exposed:
            samples.add(Fraction(item['from']))
        for price in samples:
            chosen = [i for i in exposed if Fraction(i['from']) <= price and
                      (i['until'] is None or price < Fraction(i['until']))]
            self.assertEqual(len(chosen), 1)
            by_k = frame.frontier()
            expected = min((fill(RECTS, g) + price * k, k) for k, g in by_k.items())
            self.assertEqual(chosen[0]['regions'], expected[1])

    def test_frontier_can_skip_a_region_count_at_fractional_break(self):
        rs = [(4, 7, 5, 8), (1, 2, 2, 3), (2, 5, 3, 6),
              (1, 4, 2, 5), (5, 7, 6, 8), (6, 2, 7, 3)]
        steps = intervals(Frame(rs))
        self.assertEqual([(s['regions'], s['from']) for s in steps],
                         [(5, '0'), (4, '1'), (3, '4'), (1, '25/2')])

    def test_trajectory_and_stdin_error(self):
        project = Path(__file__).resolve().parent
        cmd = [sys.executable, '-B', 'damage.py', '-']
        data = {'frames': [{'id': 'idle', 'rects': []}, {'id': 'change', 'rects': RECTS}]}
        proc = subprocess.run(cmd, input=json.dumps(data), cwd=project, text=True,
                              capture_output=True, check=True)
        rows = json.loads(proc.stdout)['frames']
        self.assertEqual([f['methods']['exact']['cost'] for f in rows], [0, 68])
        data['frames'][1]['id'] = 'idle'
        bad = subprocess.run(cmd, input=json.dumps(data), cwd=project, text=True, capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn('duplicate id', bad.stderr)
        self.assertEqual(bad.stdout, '')

    def test_empty_duplicate_negative_and_big_coordinates(self):
        self.assertEqual(Frame([]).compare(10)['exact']['cost'], 0)
        self.assertEqual(intervals(Frame([])), [{'regions': 0, 'fill_pixels': 0, 'from': '0', 'until': None}])
        r = (-10**12, -2, 10**12, 6)
        self.assertEqual(Frame([r, r]).compare(0)['exact']['fill_pixels'], 16 * 10**12)

    def test_invalid_input(self):
        for row in [[0, 0, 0, 1], [False, 0, 3, 1], [0, 0, 2.5, 4], [0, 2, 1]]:
            with self.assertRaises(ValueError):
                parse_frames({'frames': [{'id': 'bad', 'rects': [row]}]})
        with self.assertRaises(ValueError):
            Frame([RECTS[0]] * 13)
        with self.assertRaises(ValueError):
            Frame([]).compare(-1)

    def test_cli(self):
        project = Path(__file__).resolve().parent
        proc = subprocess.run([sys.executable, '-B', 'damage.py', 'examples/four-pixels.json',
                               '--penalty', '24', '--frontier'], cwd=project,
                              capture_output=True, text=True, check=True)
        row = json.loads(proc.stdout)['frames'][0]
        self.assertEqual(row['methods']['exact']['cost'], 68)
        self.assertTrue(row['optimal_intervals'])

if __name__ == '__main__':
    unittest.main()
