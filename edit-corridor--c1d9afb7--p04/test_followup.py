import unittest

from corridor import band, full


class WidthTests(unittest.TestCase):
    def test_full_cell_and_slot_boundaries(self):
        for n in range(1, 9):
            for m in range(n, 13):
                reference = full("a"*m, "b"*n)
                for k in range(m+2):
                    with self.subTest(m=m, n=n, k=k):
                        sample = band("a"*m, "b"*n, k)
                        self.assertEqual(sample.cells == reference.cells, k >= m-1)
                        slots_full = k >= max(m-n, (n+2)//2)
                        self.assertEqual(sample.peak_slots == reference.peak_slots, slots_full)
                        if n == m:
                            missing_side = max(0, n-k-1)
                            self.assertEqual(sample.cells, n*n - missing_side*(missing_side+1))

    def test_independent_sweep(self):
        from width_study import run
        result = run()
        self.assertTrue(result["pass"])
        targeted = [r for r in result["widths"] if (r["m"],r["n"],r["k"]) == (32,32,31)][0]
        self.assertEqual((targeted["cells"], targeted["slots"]), (1024,66))
        self.assertEqual(targeted["near"], 0)
        self.assertIsNone(targeted["far"])


class FrontierTests(unittest.TestCase):
    def test_frontier_counters_and_end_conditions(self):
        from corridor import frontier
        early = frontier("a"*32, "b"*32, 1)
        self.assertEqual((early.distance, early.rows, early.cells, early.scan_slots,
                          early.peak_slots, early.stop), (None, 2, 5, 3, 6, "frontier"))
        self.assertEqual(early.witness_checks, 2)
        complete = frontier("abc", "axc", 1)
        self.assertEqual((complete.distance, complete.rows, complete.cells,
                          complete.scan_slots, complete.stop), (1, 3, 7, 0, "end"))
        self.assertEqual(complete.witness_checks, 2)
        offset = frontier("XXabcdefgh", "abcdefgh", 2)
        self.assertEqual(offset.distance, 2)
        self.assertGreater(offset.scan_slots, 0)
        for a, b, k, reason in (("abc", "", 2, "gap"), ("", "", 0, "empty")):
            sample = frontier(a, b, k)
            self.assertEqual((sample.cells, sample.rows, sample.scan_slots, sample.stop),
                             (0, 0, 0, reason))
        self.assertEqual(frontier("xabc", "abcx", 2).distance, 2)
        self.assertEqual(frontier("abcx", "xabc", 2).distance, 2)

    def test_select_frontier_from_cli(self):
        import json
        from pathlib import Path
        import subprocess
        import sys
        run = subprocess.run([sys.executable, str(Path(__file__).with_name("corridor.py")),
                              "aaaaa", "bbbbb", "-k", "0", "--method", "frontier", "--compare"],
                             capture_output=True, text=True, check=True)
        result = json.loads(run.stdout)
        self.assertEqual(result["frontier"]["rows"], 1)
        self.assertEqual(result["full"]["distance"], 5)
