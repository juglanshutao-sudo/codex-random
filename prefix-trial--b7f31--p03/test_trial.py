import csv
import gzip
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from random import Random

from indexes import build, compress, lookup, node_count
from trial import dictionary, inspect, run_grid

ROOT = Path(__file__).parent.resolve()


class IndexTests(unittest.TestCase):
    def test_exhaustive_small_dictionaries(self):
        small = ['', 'a', 'b', 'aa', 'ab', 'ba', 'bb']
        queries = small + [''.join(p) for p in itertools.product('ab', repeat=3)] + ['?', 'a?']
        for mask in range(1 << len(small)):
            words = {word for i, word in enumerate(small) if mask & (1 << i)}
            prefixes = {''} | {word[:i] for word in words for i in range(1, len(word) + 1)}
            skeleton = {p for p in prefixes if p == '' or p in words or
                        sum(p + c in prefixes for c in 'ab') > 1}
            plain = build(words)
            radix = compress(plain)
            self.assertEqual((node_count(plain), node_count(radix)), (len(prefixes), len(skeleton)))
            for q in queries:
                matched = max(i for i in range(len(q) + 1) if q[:i] in prefixes)
                inspected = min(len(q), matched + 1)
                for tree in (plain, radix):
                    result = lookup(tree, q)
                    self.assertEqual((result.found, result.inspections), (q in words, inspected))

    def test_long_terminal_chain_and_unicode(self):
        words = ['咖', '咖啡', 'é', 'e\u0301', '🍵' * 2400, '']
        plain = build(words)
        radix = compress(plain)
        for word in words + ['🍵', '咖啡。', 'E', '🍵' * 2399]:
            self.assertEqual(lookup(radix, word).found, word in words)
            self.assertEqual(lookup(plain, word).found, word in words)

    def test_design_and_negative_control(self):
        for s in (0, 4, 8, 12, 16):
            words = dictionary(13, s)
            self.assertEqual(len(set(words)), 128)
            self.assertEqual({len(w) for w in words}, {24})
        plain = build(['a' * i for i in range(1, 25)])
        self.assertEqual((node_count(plain), node_count(compress(plain))), (25, 25))

    def test_directional_counter(self):
        root = compress(build(['carbon']))
        result = lookup(root, 'carb')
        self.assertEqual((result.found, result.dispatches, result.label_comparisons), (False, 1, 3))
        result = lookup(root, 'carx')
        self.assertEqual((result.dispatches, result.label_comparisons), (1, 3))


class WorkflowTests(unittest.TestCase):
    def test_reproduce_published_data(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            run_grid(folder)
            saved = ROOT / 'evidence/main'
            for name in ('results.json', 'summary.csv'):
                self.assertEqual((folder / name).read_bytes(), (saved / name).read_bytes())
            with gzip.open(folder / 'pairs.csv.gz') as new, gzip.open(saved / 'pairs.csv.gz') as old:
                self.assertEqual(new.read(), old.read())
            with gzip.open(saved / 'pairs.csv.gz', 'rt') as data:
                self.assertEqual(sum(1 for _ in csv.DictReader(data)), 10240)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            script = [sys.executable, '-B', str(ROOT / 'trial.py')]
            bad = folder / 'bad.json'
            bad.write_text('{"words":["ok"],"queries":[1]}')
            failure = subprocess.run([*script, 'inspect', bad], capture_output=True)
            self.assertEqual(failure.returncode, 2)
            self.assertIn(b'queries', failure.stderr)
            existing = subprocess.run([*script, 'run', folder], capture_output=True)
            self.assertEqual(existing.returncode, 2)
            self.assertTrue(bad.exists())
            sample = subprocess.check_output([*script, 'inspect', ROOT / 'examples/lexicon.json'])
            self.assertEqual(json.loads(sample), json.loads((ROOT / 'evidence/custom.json').read_text()))


if __name__ == '__main__':
    unittest.main()
