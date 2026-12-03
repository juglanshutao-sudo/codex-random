import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import frechet
from check_integers import probe
from check_greedy import run as check_unique_trap
from leash import analyze, validate
from validate import replay


HERE = Path(__file__).parent


def example(name):
    return json.loads((HERE / "examples" / f"{name}.json").read_text())


class FrechetTests(unittest.TestCase):
    def test_reference_example(self):
        a, b = [[1, 1], [2, 1], [2, 2]], [[2, 2], [0, 1], [2, 4]]
        self.assertEqual(frechet.exact(a, b), 4)
        self.assertTrue(frechet.decide(a, b, 4)[0])
        self.assertFalse(frechet.decide(a, b, 3)[0])

    def test_reverse_and_gate(self):
        for name, expected, dead in (("reverse", 9, 0), ("gates", 4, 1)):
            result = analyze(example(name), "compare", True)
            self.assertEqual(result["exact_sq"], expected)
            self.assertFalse(result["reachable"])
            self.assertEqual(result["first_dead_row"], dead)
            self.assertEqual(result["certificate"]["maximum_sq"], expected)

    def test_huge_singleton_and_unequal_lengths(self):
        k = 10 ** 30
        a = [(-k, 5)]
        b = [(-k, 5), (k, 5), (-k, 5)]
        self.assertEqual(frechet.exact(a, b), 4 * k * k)
        self.assertEqual(frechet.exact(b, a), 4 * k * k)
        self.assertEqual(frechet.decide(a, b, k), (False, 3, None))

    def test_long_integer_output_and_boundary_threshold(self):
        for power, equal, mode in ((2150, False, "compare"), (2200, True, "compare"),
                                   (2200, True, "decide"), (5000, False, "compare")):
            with self.subTest(power=power, equal=equal, mode=mode):
                self.assertEqual(probe(power, equal, mode)["exit_code"], 0)

    def test_greedy_trap_and_certificate(self):
        a, b, threshold = validate(example("trap"))
        self.assertEqual(replay(a, b, frechet.certificate(a, b, threshold)), 1)
        self.assertEqual(replay(a, b, frechet.greedy(a, b)), 36)
        with self.assertRaises(ValueError):
            frechet.certificate(a, b, 0)

    def test_unique_greedy_trap(self):
        result = check_unique_trap()
        self.assertEqual((result["optimal_sq"], result["greedy_sq"]), (4, 49))
        self.assertEqual(len(result["local_moves"]), len(result["greedy_path"]) - 1)

    def test_full_scan_and_transposed_obstacle(self):
        a = [(0, 0), (0, 2), (0, 0), (0, 0)]
        b = [(0, 0)] * 7
        for left, right, dead, prefix in ((a, b, 1, 14), (b, a, None, 28)):
            for early, cells in ((True, prefix), (False, 28)):
                with patch.object(frechet, "squared", wraps=frechet.squared) as distance:
                    self.assertEqual(frechet.decide(left, right, 0, early_stop=early), (False, cells, dead))
                    self.assertEqual(distance.call_count, cells)

    def test_observed_calls_match_reported_cells(self):
        a = [(0, 0), (4, 0), (0, 0)]
        b = [(0, 0)] * 5
        with patch.object(frechet, "squared", wraps=frechet.squared) as distance:
            self.assertEqual(frechet.exact(a, b), 16)
            self.assertEqual(distance.call_count, 15)
            distance.reset_mock()
            result = frechet.decide(a, b, 1)
            self.assertEqual(result, (False, 10, 1))
            self.assertEqual(distance.call_count, result[1])

    def test_bad_input(self):
        good = example("trap")
        for invalid in ([], {}, {**good, "a": None}, {**good, "b": []}, {**good, "a": [[1]]},
                        {**good, "a": [[1.5, 0]]}, {**good, "a": [[False, 0]]},
                        {**good, "threshold_sq": -1}, {**good, "threshold_sq": True}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate(invalid)

    def test_cli(self):
        cmd = [sys.executable, "-B", str(HERE / "leash.py")]
        proc = subprocess.run(cmd + ["--mode", "decide"], input=json.dumps(example("trap")),
                              capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(proc.stdout), dict(threshold_sq=1, reachable=True,
                         first_dead_row=None, visited_cells=20, total_cells=20))
        complete = subprocess.run(cmd + ["--mode", "decide", "--full-scan", str(HERE / "examples/gates.json")],
                                  capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(complete.stdout), dict(threshold_sq=1, reachable=False,
                         first_dead_row=1, visited_cells=25, total_cells=25))
        for args, data in (([], "{bad json"), ([str(HERE / "examples/invalid.json")], ""),
                           (["--certificate", "--mode", "decide"], ""),
                           ([str(HERE / "missing-file.json")], "")):
            proc = subprocess.run(cmd + args, input=data, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(proc.stdout, "")
            self.assertTrue(proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()
