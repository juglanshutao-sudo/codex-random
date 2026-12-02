import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest
from collections import defaultdict

from necklace import MultisetIndex, decimal_text, parse_index


ROOT = Path(__file__).resolve().parents[1]


class IndexTests(unittest.TestCase):
    def test_reference_enumeration_and_all_prefixes(self):
        for length in range(7):
            for bag in itertools.combinations_with_replacement("abc", length):
                index = MultisetIndex(reversed(bag))
                rows = sorted(set(itertools.permutations(bag)))
                self.assertEqual(index.total, len(rows))
                spans = defaultdict(list)
                for k, row in enumerate(rows):
                    self.assertEqual(index.rank(row), k)
                    self.assertEqual(index.unrank(k), row)
                    for size in range(len(row) + 1):
                        spans[row[:size]].append(k)
                for prefix, hits in spans.items():
                    self.assertEqual(index.prefix(prefix), (hits[0], hits[-1] + 1))

    def test_codewars_and_euler(self):
        for word, ordinal in [("ABAB", 2), ("AAAB", 1), ("BAAA", 4),
                              ("QUESTION", 24572), ("BOOKKEEPER", 10743)]:
            index = MultisetIndex(word)
            self.assertEqual(index.rank(word) + 1, ordinal)
            self.assertEqual("".join(index.unrank(ordinal - 1)), word)
        self.assertEqual("".join(MultisetIndex("0123456789").unrank(999999)), "2783915460")

    def test_big_exact_endpoints(self):
        index = MultisetIndex("A" * 60 + "B" * 60)
        self.assertEqual(index.total, math.comb(120, 60))
        for k in [0, 2**64 + 1, index.total // 2 - 1, index.total // 2, index.total - 1]:
            self.assertEqual(index.rank(index.unrank(k)), k)
        self.assertEqual(index.prefix("B"), (index.total // 2, index.total))
        huge = "9" * 5000
        self.assertEqual(decimal_text(parse_index(huge)), huge)

    def test_tokens_and_errors(self):
        index = MultisetIndex(["A", "A", "AA", "👩‍💻"])
        self.assertEqual(index.unrank(0), ("A", "A", "AA", "👩‍💻"))
        for bad in (-1, index.total, True, 1.5):
            with self.assertRaises(ValueError):
                index.unrank(bad)
        for bad in [["A"] * 3, ["x"], [0], [""]]:
            with self.assertRaises(ValueError):
                index.prefix(bad)
        with self.assertRaises(ValueError):
            index.rank(["A"])
        for bad in ("1.0", "-1", "+2", "3e8", "１２"):
            with self.assertRaises(ValueError):
                parse_index(bad)

    def test_cli(self):
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT / "necklace.py"), *args],
                                  capture_output=True, text=True)

        bag = '["red","blue","red"]'
        result = run("--tokens", "unrank", bag, "2")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {"sequence": ["red", "red", "blue"]})
        for args in [("unrank", "", "1"), ("rank", "A", ""), ("prefix", "A", "AA"),
                     ("--tokens", "count", "1"), ("--tokens", "count", '["x", 2]')]:
            result = run(*args)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
