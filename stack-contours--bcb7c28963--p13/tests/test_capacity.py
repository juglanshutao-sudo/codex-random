"""Capacity report invariants and process-level budget outcomes."""
from pathlib import Path
import json
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from capacity import assess, node_evidence
from certificate import check_package
from compiler import compile_source


class CapacityTests(unittest.TestCase):
    def test_legal_global_optimum_with_locally_expensive_order(self):
        p = compile_source("(((a+b)*(c+d))+((e+f)*(g+h)))-(x-(y-z))")
        p["optimal"] = p["left"]
        nodes, witnesses = check_package(p)
        i = nodes[-1].children[1]
        detail = node_evidence(nodes, p["proof"], witnesses["optimal"], i)
        self.assertEqual(detail["first"], "left")
        self.assertEqual(detail["proof"]["min"], 2)
        self.assertEqual(detail["entry_slots"], 1)
        self.assertEqual(detail["local_peak"], 3)
        self.assertEqual(detail["pc_end"] - detail["pc_start"], 4)

    def test_budget_zero_and_equal_rank_obstruction(self):
        p = compile_source("((a+b)*(c+d))-(e/(f-g))")
        nodes, witnesses = check_package(p)
        for budget in range(6):
            for mode in ("optimal", "left"):
                w = witnesses[mode]
                rep = assess(nodes, p["proof"], w, mode, budget)
                self.assertEqual(rep["fits"], budget >= max(w.heights))
                self.assertEqual(rep["feasible"], budget >= 3)
                if budget >= max(w.heights):
                    self.assertIsNone(rep["first_excess"])
                else:
                    excess = rep["first_excess"]
                    pc = excess["pc"]
                    self.assertEqual(w.heights[pc], budget+1)
                    self.assertTrue(all(h <= budget for h in w.heights[:pc]))
                    live = excess["live_bottom_to_top"]
                    self.assertEqual(len(live), budget+1)
                    self.assertEqual([v["pc"] for v in live], sorted(v["pc"] for v in live))
                    self.assertEqual(live[-1]["node"], excess["node"])
                block = rep["obstruction"]
                if budget == 0:
                    self.assertEqual(block["kind"], "leaf-needs-one")
                elif budget < 3:
                    self.assertEqual(block["child_minima"], [budget, budget])
                    self.assertEqual(block["left_first"], budget+1)
                    self.assertEqual(block["right_first"], budget+1)
                else:
                    self.assertIsNone(block)

    def test_process_reports_and_exit_codes(self):
        def cli(*args):
            return subprocess.run([sys.executable, "-B", str(ROOT/"contours.py"), "capacity",
                                   str(ROOT/"examples/ledger.json"), *args], capture_output=True, text=True)
        for mode, budget, status in [("optimal", 2, 0), ("left", 3, 1), ("optimal", 1, 1),
                                     ("optimal", 0, 1), ("optimal", -1, 2)]:
            proc = cli("--plan", mode, "--budget", str(budget), "--json")
            self.assertEqual(proc.returncode, status, proc.stderr)
            if status < 2:
                report = json.loads(proc.stdout)
                self.assertEqual(report["fits"], status == 0)
                self.assertEqual(report["feasible"], budget >= 2)
        self.assertIn("nonnegative", cli("--budget", "-1").stderr)
        proc = cli("--plan","left","--budget","3")
        self.assertIn("optimal witness fits", proc.stdout)
