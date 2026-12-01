import json
import subprocess
import sys
import unittest
from pathlib import Path

from observatory import estimates, population, trial


class StudyTests(unittest.TestCase):
    def test_singletons_and_repeats(self):
        self.assertEqual(estimates([2, 1, 0, 0]), (1/3, 0, 1/2))
        self.assertEqual(estimates([1, 1, 1]), (1, 0, 0))
        self.assertEqual(estimates([4]), (0, 0, 0))

    def test_same_counts_can_hide_different_mass(self):
        estimated = estimates([4, 0])
        self.assertEqual(estimated, (0, 0, .5))
        for hidden in [.01, .99]:
            self.assertNotEqual(estimated[2], hidden)

    def test_seeded_trials(self):
        args = (423832, 'head80', 64, 32, 7)
        record = trial(*args)
        self.assertEqual(record, trial(*args))
        self.assertEqual(record['singleton'], record['f1']/32)
        self.assertLessEqual(record['distinct'], 32)
        self.assertNotEqual(record['stream_seed'], trial(*args[:-1], 8)['stream_seed'])

    def test_detail_reconstructs_zipf_truth(self):
        args = (423832, 'zipf11', 22, 31, 8)
        detail = trial(*args, include_symbols=True)
        symbols = detail.pop('symbols')
        self.assertEqual(detail, trial(*args))
        self.assertEqual([s['id'] for s in symbols], list(range(22)))
        self.assertEqual(sum(s['count'] for s in symbols), 31)
        self.assertAlmostEqual(sum(s['probability'] for s in symbols if s['count'] == 0),
                               detail['truth'])
        self.assertEqual(sum(s['count'] == 1 for s in symbols), detail['f1'])

    def test_population(self):
        for name in ('uniform', 'head80', 'zipf11'):
            self.assertAlmostEqual(sum(population(name, 64)), 1)
            self.assertEqual(population(name, 1), (1.0,))
        self.assertAlmostEqual(population('head80', 64)[0], .8)

    def test_invalid_counts(self):
        for counts in ([], [0], [-1, 2], [1.2], [True]):
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                estimates(counts)

    def test_cli(self):
        script = Path(__file__).with_name('observatory.py')
        result = subprocess.run([sys.executable, script, 'estimate', '2', '1', '0', '0'],
                                capture_output=True, text=True, check=True)
        self.assertAlmostEqual(json.loads(result.stdout)['singleton'], 1/3)
        bad = subprocess.run([sys.executable, script, 'estimate', '0'], capture_output=True)
        self.assertEqual(bad.returncode, 2)


if __name__ == '__main__':
    unittest.main()
