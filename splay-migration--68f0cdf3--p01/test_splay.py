from collections import Counter
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from experiment import permutations, workloads
from splay import Tree, replay
from three_keys import oracle


class TreeTests(unittest.TestCase):
    def test_zig_and_double_rotations(self):
        # These are full trees, specified as left/right children in key order.
        cases = {
            0: ([ -1, -1, -1, 2, -1, 4, -1], [1, 3, -1, 5, -1, 6, -1]),
            2: ([-1, 0, 1, -1, -1, 4, -1], [-1, -1, 3, 5, -1, 6, -1]),
            1: ([-1, 0, -1, 2, -1, 4, -1], [-1, 3, -1, 5, -1, 6, -1]),
        }
        for key, (left, right) in cases.items():
            for reverse in (False, True):
                x = 6-key if reverse else key
                _, tree, _ = replay(7, [x], audit=True)
                mirror = lambda nodes: [6-k if k >= 0 else -1 for k in nodes[::-1]]
                expected = (mirror(right), mirror(left)) if reverse else (left, right)
                self.assertEqual((tree.left, tree.right), expected)

    def test_all_three_key_short_words(self):
        for trace in product(range(3), repeat=6):
            counts, _, _ = replay(3, trace, audit=True)
            self.assertEqual((counts.fixed, counts.comparisons, counts.rotations), oracle(trace))

    def test_closed_family(self):
        for r in range(1, 41):
            for trace, rotations in [([0]*r+[1]*r+[2]*r, 3), ([0, 1, 2]*r, 4*r-1)]:
                counts, _, _ = replay(3, trace, audit=True)
                self.assertEqual((counts.fixed, counts.comparisons, counts.rotations),
                                 (5*r, 3*r+rotations, rotations))

    def test_single_and_empty(self):
        self.assertEqual(replay(1, [0]*30, audit=True)[0].rotations, 0)
        self.assertEqual(replay(4, [])[1].root, 2)
        for size, trace in [(0, []), (True, []), (2, [2]), (2, [False])]:
            with self.assertRaises(ValueError):
                replay(size, trace)

    def test_invariant_rejects_lost_subtree(self):
        tree = Tree(7)
        tree.left[tree.root] = -1
        with self.assertRaises(AssertionError):
            tree.check()

    def test_trace_design(self):
        words = list(permutations([2, 2, 1], []))
        self.assertEqual(len(set(words)), 30)
        for mode, seed, trace in workloads(31, 8):
            self.assertEqual(Counter(trace), {key: 8 for key in range(31)})

    def test_prefix_validates_unexecuted_suffix(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "trace.json"
            path.write_text(json.dumps({"size": 3, "trace": [0, 9]}))
            proc = subprocess.run([sys.executable, "splay.py", str(path), "--through", "0"],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("第 2 个键", proc.stderr)

    def test_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "input.json"
            p.write_text('{"size":4,"trace":[2,0,3,1]}')
            cmd = [sys.executable, str(Path(__file__).with_name("splay.py")), str(p)]
            out = json.loads(subprocess.check_output(cmd + ["--steps", "--audit", "--through", "2",
                                                           "--rotation-price", "1/2"]))
            self.assertEqual((out["root"], out["splay_cost"], len(out["steps"])), (0, "5", 2))
            for args in (["--rotation-price", "-1"], ["--through", "5"]):
                self.assertEqual(subprocess.run(cmd + args, capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
