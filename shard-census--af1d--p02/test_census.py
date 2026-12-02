import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from census import compare, eager, estimate, evaluate, local_sketch, paged, rank, validate
from lab import experiment, summarize, workload


class SketchTests(unittest.TestCase):
    def test_shard_reduction_and_permutation(self):
        rng = random.Random(83)
        for k in (2, 3, 8, 65):
            inputs = [rng.randint(-90, 90) for _ in range(2000)]
            expected = sorted({rank(x, 3) for x in inputs})[:k + 1]
            self.assertEqual(local_sketch(inputs, k, 3), expected)
            self.assertEqual(local_sketch(reversed(inputs * 2), k, 3), expected)

    def test_permutation_and_repeated_ids(self):
        shards = [[], [1, 2, 1, 3], [3, 4, 5], [5, 3]]
        permuted = [s[::-1] * 3 for s in shards[::-1]]
        self.assertEqual(evaluate(shards, 2, 1)[1], evaluate(permuted, 2, 1)[1])

    def test_exhaustive_partition_pairs(self):
        subsets = [list(x) for i in range(6) for x in itertools.combinations(range(5), i)]
        for left, right in itertools.product(subsets, repeat=2):
            oracle = tuple(sorted(set(left + right))[:3])
            stores = [left[:3], right[:3]]
            for page in (1, 2, 3, 12):
                sig, meter = paged(stores, 2, page, True)
                self.assertEqual(sig, oracle)
                self.assertEqual(sum(x['count'] for x in meter.trace), meter.words)
                self.assertEqual(len(meter.trace), meter.requests)

    def test_exact_boundary_and_multiple_id_types(self):
        for n in (0, 1, 4, 5, 19):
            shards = [list(range(n))]
            result = compare(evaluate(shards, 4, 0), 4, 2)
            self.assertEqual(result['exact_mode'], n <= 4)
            if n <= 4:
                self.assertEqual(result['estimate'], n)
        self.assertEqual(compare(evaluate([['1', 1, '', -2], ['1']], 5, 4), 5, 2)['truth'], 4)
        self.assertEqual(estimate((2, 5, 2**63 - 1), 2), 4)

    def test_zero_shards_empty_shards(self):
        for shards in ([], [[], []]):
            r = compare(evaluate(shards, 2, 0), 2, 2)
            self.assertEqual(r['truth'], 0)
            self.assertEqual(r['paged_bytes'], 0)
            self.assertEqual(r['paged_requests'], len(shards))

    def test_overlap_and_uneven_tail(self):
        sketches = [list(range(65))] * 8
        result, meter = paged(sketches, 64, 8, True)
        self.assertEqual(result, tuple(range(65)))
        self.assertEqual(meter.requests, 72)
        self.assertEqual(meter.words, eager(sketches, 64)[1].words)
        self.assertEqual(sum(p['count'] == 1 for p in meter.trace), 8)

    def test_incomplete_or_duplicate_grid_has_no_verdict(self):
        rows = experiment()
        for invalid in (rows[:-1], [rows[1], *rows[1:]], rows + rows[:1]):
            with self.assertRaisesRegex(ValueError, 'grid'):
                summarize(invalid)

    def test_generators(self):
        for p in (0, 50, 95, 100):
            groups = workload(8, p)
            common = 256 * p // 100
            self.assertTrue(all(len(set(g)) == 256 for g in groups))
            self.assertEqual(len(set.intersection(*map(set, groups))), common)
            self.assertEqual(len(set.union(*map(set, groups))), common + 8 * (256 - common))

    def test_bad_arguments(self):
        for params in ((1, 8, 0), (2, 0, 0), (2, 1, -1), (2, 3, 2**64)):
            with self.assertRaises(ValueError):
                validate(*params)

    def test_cli(self):
        cli = [sys.executable, str(Path(__file__).with_name('lab.py')), 'compare']
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp, 'data.json')
            for bad in ('{}', '[[true]]', '[[{}]]', '['):
                source.write_text(bad)
                run = subprocess.run(cli + [str(source)], text=True, capture_output=True)
                self.assertEqual(run.returncode, 2)
                self.assertNotIn('Traceback', run.stderr)
            source.write_text('[["a","b"],["b","c"]]')
            run = subprocess.check_output(cli + [str(source), '--trace'], text=True)
            result = json.loads(run)
            self.assertEqual(result['estimate'], 3)
            self.assertEqual(result['paged_requests'], len(result['page_trace']))


if __name__ == '__main__':
    unittest.main()
