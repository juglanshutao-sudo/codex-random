"""Public API, CLI and moving-boundary checks. Run with python3 -B -m unittest."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import corridor


class DistanceTests(unittest.TestCase):
    def test_known_distances(self):
        pairs = [
            ("", "", 0), ("", "café", 4), ("kitten", "sitting", 3),
            ("ab", "ba", 2), ("baaaa", "aaaab", 2), ("🙂b", "🙂", 1),
            ("é", "e\u0301", 2), ("aaaaa", "aaa", 2),
            ("prefixshift", "shift", 6), ("x", "y", 1)
        ]
        for left, right, d in pairs:
            for a, b in ((left, right), (right, left)):
                self.assertEqual(corridor.full(a, b).distance, d)
                for k in {0, max(0, d-1), d, d+1, 10**30}:
                    with self.subTest(a=a, b=b, k=k):
                        result = corridor.band(a, b, k)
                        self.assertEqual(result.distance, d if d <= k else None)

    def test_work_and_live_slots_by_hand(self):
        self.assertEqual(corridor.full("abc", "axc"), corridor.Run(1, 9, 8))
        # Widths including j=0: [2, 3, 3, 2]. Interior rows visit 2+3+2.
        self.assertEqual(corridor.band("abc", "axc", 1), corridor.Run(1, 7, 6))
        self.assertEqual(corridor.band("abc", "abc", 0), corridor.Run(0, 3, 2))
        self.assertEqual(corridor.band("abc", "x", 1), corridor.Run(None, 0, 0))
        self.assertEqual(corridor.band("x", "", 1), corridor.Run(1, 0, 0))
        self.assertEqual(corridor.band("abc", "axc", 3), corridor.full("abc", "axc"))

    def test_invalid_threshold(self):
        for k in (-1, True, 1.5, "2"):
            with self.assertRaises((ValueError, TypeError)):
                corridor.band("a", "b", k)

    def test_cli(self):
        script = str(Path(__file__).with_name("corridor.py"))
        result = subprocess.run([sys.executable, script, "", "🙂", "-k", "0", "--compare"],
                                check=True, text=True, capture_output=True)
        answer = json.loads(result.stdout)
        self.assertIsNone(answer["band"]["distance"])
        self.assertEqual(answer["full"]["distance"], 1)
        error = subprocess.run([sys.executable, script, "a", "b", "-k", "-1"],
                               text=True, capture_output=True)
        self.assertEqual(error.returncode, 2)
        self.assertIn("nonnegative", error.stderr)
