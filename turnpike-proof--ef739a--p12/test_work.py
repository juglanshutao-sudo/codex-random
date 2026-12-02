"""Check budget edges through the CLI and by varying the limit one state at a time."""
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from turnpike import solve, verify


HERE = Path(__file__).resolve().parent
BAG = json.loads((HERE / "examples/homometric.json").read_text())
TRUTH = {(0, 1, 4, 10, 12, 17), (0, 1, 8, 11, 13, 17)}


class BudgetTests(unittest.TestCase):
    def test_every_frontier_cut(self):
        report = solve(BAG, diagnostics=True)
        last = report["search"]["states"]
        seen = set()
        for k in range(last + 2):
            partial = solve(BAG, max_states=k)
            found = {tuple(s["points"]) for s in partial["solutions"]}
            self.assertTrue(seen <= found <= TRUTH)
            self.assertEqual(partial["search"]["states"], min(last, k))
            self.assertEqual(partial["status"], "incomplete" if k < last else "complete")
            self.assertEqual(bool(partial["search"]["pending"]), k < last)
            for points in found:
                self.assertEqual(sorted(b-a for a,b in combinations(points,2)), BAG)
            seen = found
        self.assertEqual(seen, TRUTH)
        length = verify(BAG, report, diagnostics=True)["search"]["states"]
        for k in range(length + 2):
            outcome = verify(BAG, report, max_states=k)
            self.assertEqual(outcome["verified"], k >= length)
            self.assertEqual(outcome["search"]["states"], min(k, length))

    def test_simple_proof_vs_unexplored(self):
        for bag in ([1,2], [3,3,3]):
            proof = solve(bag, max_states=0)
            self.assertEqual(proof["status"], "complete")
            self.assertEqual(proof["solutions"], [])
            self.assertTrue(verify(bag, proof, max_states=0)["verified"])
        for limit in (-1, True, 1.0):
            with self.assertRaises(ValueError):
                solve([], max_states=limit)
            with self.assertRaises(ValueError):
                verify([], solve([]), max_states=limit)

    def test_cli_exit_and_report(self):
        def cli(*args):
            result = subprocess.run([sys.executable, "-B", str(HERE / "turnpike.py"), *args],
                                    capture_output=True, text=True)
            return result.returncode, result.stdout
        bag = str(HERE / "examples/homometric.json")
        with TemporaryDirectory() as d:
            name = Path(d) / "report.json"
            code, raw = cli("solve", bag, "--max-states", "0")
            self.assertEqual((code,json.loads(raw)["status"]), (3,"incomplete"))
            name.write_text(raw)
            code, raw = cli("verify", bag, str(name))
            self.assertEqual((code,json.loads(raw)["status"]), (3,"partial_report"))
            code, raw = cli("solve", bag)
            self.assertEqual(code, 0)
            name.write_text(raw)
            code, raw = cli("verify", bag, str(name), "--max-states", "0")
            verdict = json.loads(raw)
            self.assertEqual((code,verdict["verified"],verdict["feasible_witnesses"]), (3,False,2))
            self.assertEqual(cli("solve", bag, "--max-states", "-1")[0], 2)
