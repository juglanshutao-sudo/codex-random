import csv
from io import StringIO
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from experiments import compare
from joins import Row, read_rows

ROOT = Path(__file__).resolve().parents[1]


def command(*args):
    return subprocess.run([sys.executable, str(ROOT / "forge.py"), *args],
                          capture_output=True, text=True, cwd=ROOT)


class IntervalTests(unittest.TestCase):
    def test_generated_bags_against_oracle(self):
        for seed in range(75):
            rng = random.Random(seed)
            tables = []
            for side in range(2):
                rows = []
                for i in range(rng.randrange(14)):
                    a, b = sorted((rng.randint(-3, 3), rng.randint(-3, 3)))
                    rows.append(Row(str(i), a, b))
                tables.append(rows)
            with self.subTest(seed=seed):
                results = compare(*tables)
                self.assertEqual(results["matches"], results["plans"]["sweep"]["candidate_pairs"])

    def test_same_output_size_different_histories(self):
        left = [Row(str(i), i, i + 1) for i in range(20)]
        right = [Row(str(i), 100 + i, 101 + i) for i in range(20)]
        before = compare(left, right)
        after = compare(right, left)
        self.assertEqual((before["matches"], after["matches"]), (0, 0))
        self.assertEqual(before["plans"]["index"]["candidate_pairs"], 0)
        self.assertEqual(after["plans"]["index"]["candidate_pairs"], 400)

    def test_forward_ties_and_empty_intervals(self):
        from collections import Counter
        from joins import Metrics, forward_join
        far = 2 ** 100
        a = [Row("a", -far, 0), Row("b", 0, 2), Row("c", 0, 2), Row("z", 1, 1)]
        b = [Row("p", 0, far), Row("q", 2, 3), Row("r", 0, 1)]
        m = Metrics()
        got = Counter(forward_join(a, b, m))
        expected = Counter((i, j, 0, k) for i in ("b", "c") for j, k in (("p", 2), ("r", 1)))
        self.assertEqual(got, expected)
        self.assertEqual(m.candidate_pairs, 4)
        self.assertGreaterEqual(m.forward_bounds, m.candidate_pairs)
        self.assertGreater(m.start_order_comparisons, 0)

    def test_pairwise_summary_uses_within_block_ratio(self):
        from timing import summarize
        blocks = [[{"plan": k, "total_ns": n} for k, n in
                   zip(("forward", "sweep", "index"), times)] for times in
                  ((1, 1, 4), (100, 95, 4), (101, 1000, 4), (102, 1001, 4))]
        summary = summarize(blocks)
        self.assertAlmostEqual(summary["paired_forward_over_sweep"]["median"], (1 + 102/1001) / 2)

    def test_v0_fixture_replayed_through_all_cli_plans(self):
        with (ROOT / "evidence/v0-pairs.csv").open(newline="") as expected:
            fixture = list(csv.reader(expected))
        for plan in ("index", "sweep", "forward"):
            out = command("join", "--plan", plan, "examples/alerts.csv", "examples/releases.csv")
            self.assertEqual(out.returncode, 0, out.stderr)
            rows = list(csv.reader(StringIO(out.stdout)))
            self.assertEqual(rows[0], fixture[0])
            self.assertCountEqual(rows[1:], fixture[1:])
            self.assertEqual(json.loads(out.stderr)["emitted_pairs"], 3)

    def test_csv_quoted_ids_and_invalid_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rows.csv'
            path.write_text('id,start,end\n"row,1",-4,2\n', encoding="utf-8")
            self.assertEqual(read_rows(path), [Row("row,1", -4, 2)])
            for bad in ("a,1,0", "a,0,0\na,1,5", ",1,2", "a,;,3", "a,1", '"unclosed,1,2'):
                path.write_text('id,start,end\n' + bad + '\n', encoding="utf-8")
                process = command("join", path, "examples/alerts.csv")
                self.assertNotEqual(process.returncode, 0)
                self.assertIn(str(path) + ":", process.stderr)
                self.assertEqual(process.stdout, "")

    def test_generate_csv_and_compare(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for side in ('left', 'right'):
                output = command('generate', 'sparse', side, '--size', '12', '--seed', '19')
                self.assertEqual(output.returncode, 0, output.stderr)
                path = Path(directory) / (side + '.csv')
                path.write_text(output.stdout, encoding="utf-8")
                paths.append(path)
            result = command('compare', *paths)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["matches"], 12)
