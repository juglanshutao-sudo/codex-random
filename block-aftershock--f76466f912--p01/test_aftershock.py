import json
import subprocess
import sys
from collections import Counter
from itertools import combinations, combinations_with_replacement
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from fractions import Fraction as F

from aftershock import audit, exchange, frontier, load_design, scenario
from blockcut import cut_report, minimum_cut
from verify_cut import reachable, check_certificate

ROOT = Path(__file__).resolve().parent


class BlockDesignTests(unittest.TestCase):
    def setUp(self):
        self.t, self.b = load_design(ROOT / "examples/bridge.json")

    def test_bridge_and_repair(self):
        first = audit(self.t, self.b, ("D", "A"))["cases"]
        self.assertEqual(first[0]["selected"], 2)
        self.assertEqual((first[-1]["estimable"], first[-1]["selected"]), (6, None))
        self.assertEqual(first[-1]["components"], [list("ABC"), list("DEF")])
        self.assertIsNone(first[-1]["worst_all_pairs"])
        changed = exchange(self.b, ["B2", "C", "B5", "E"])
        report = audit(self.t, changed, ("A", "D"))
        self.assertEqual(first[0]["pair_count"], 15)
        self.assertEqual([c["selected"] for c in report["cases"]], [F(6, 5)] + [F(3, 2)] * 6 + [3])
        self.assertTrue(all(c["estimable"] == 15 for c in report["cases"]))
        self.assertEqual(report["replications"], audit(self.t, self.b, ("A", "D"))["replications"])

    def test_exhaustive_neighborhood(self):
        result = frontier(self.t, self.b, ("A", "D"))
        self.assertEqual((result["legal_exchanges"], result["distinct_designs"], result["robust_designs"]), (54, 23, 18))
        self.assertTrue(result["original_reappears"])
        scores = [(r["intact_selected"], r["worst_after_loss"], r["design_count"]) for r in result["robust_groups"]]
        self.assertEqual(scores, [(F(10, 11), 9, 4), (F(8, 7), F(22, 3), 8), (F(6, 5), 6, 6)])
        self.assertTrue(all(r["pareto"] for r in result["robust_groups"]))

    def test_action_multiplicities_and_partial_rank(self):
        result = frontier(self.t, self.b, ("A", "D"))
        self.assertEqual(result["robust_actions"], 36)
        self.assertEqual(Counter(d["action_count"] for d in result["outcomes"]), {2: 22, 10: 1})
        self.assertEqual([r["action_count"] for r in result["robust_groups"]], [8, 16, 12])
        moves = [tuple(m) for d in result["outcomes"] for m in d["swaps"]]
        self.assertEqual(len(set(moves)), result["legal_exchanges"])
        t, b = load_design(ROOT / "examples/partial.json")
        rank = frontier(t, b, ("A", "D"))
        self.assertEqual(rank["robust_designs"], 0)
        self.assertEqual([(p["min_estimable"], p["design_count"], p["action_count"]) for p in rank["protection_levels"]],
                         [(4, 3, 8), (2, 2, 4)])
        for p in rank["protection_levels"]:
            cases = audit(t, exchange(b, p["example_swap"]), ("A", "D"))["cases"][1:]
            self.assertEqual(p["worst_loss_blocks"], [c["lost"] for c in cases if c["estimable"] == p["min_estimable"]])
        self.assertEqual(frontier(t, {"only": ("A", "B")}, ("A", "D"))["protection_levels"], [])

    def test_cut_witnesses_and_global_breakdown(self):
        base = cut_report(self.t, self.b, ("A", "D"), all_pairs=True)
        self.assertEqual(base["cut_certificate"]["cut_blocks"], ["B7"])
        changed = exchange(self.b, ["B2", "C", "B5", "E"])
        result = cut_report(self.t, changed, ("D", "A"), all_pairs=True)
        self.assertEqual(result["cut_certificate"]["minimum_lost_blocks"], 3)
        self.assertEqual(result["design_breakdown_number"], 2)
        self.assertEqual(len(result["most_vulnerable_pairs"]), 14)
        cert = result["cut_certificate"]
        check_certificate(self.t, changed, cert)
        for tamper in ("cut", "paths", "reachable"):
            wrong = deepcopy(cert)
            if tamper == "cut":
                wrong["cut_blocks"].pop()
            elif tamper == "paths":
                wrong["block_disjoint_paths"][0] = wrong["block_disjoint_paths"][1]
            else:
                wrong["reachable_after_cut"].append("other")
            with self.assertRaises(ValueError):
                check_certificate(self.t, changed, wrong)

    def test_external_global_report_must_be_complete(self):
        design = ROOT / "examples/bridge.json"
        full = json.loads((ROOT / "evidence/cut-baseline.json").read_text(encoding="utf-8"))
        fields = ("all_pair_certificates", "design_breakdown_number", "most_vulnerable_pairs")
        single = {key: value for key, value in full.items() if key not in fields}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"

            def readback(report):
                path.write_text(json.dumps(report), encoding="utf-8")
                return subprocess.run([sys.executable, "-B", str(ROOT / "verify_cut.py"), str(design), str(path)],
                                      capture_output=True, text=True)

            for report, count in ((full, 15), (single, 1)):
                checked = readback(report)
                self.assertEqual(checked.returncode, 0, checked.stderr)
                self.assertIn(f"Verified {count} treatment pair(s)", checked.stdout)

            for size in (1, 2):
                for subset in combinations(fields, size):
                    partial = dict(single, **{key: full[key] for key in subset})
                    with self.subTest(subset=subset):
                        self.assertNotEqual(readback(partial).returncode, 0)

            forged = dict(single, design_breakdown_number=777, most_vulnerable_pairs=[["not", "valid"]])
            self.assertNotEqual(readback(forged).returncode, 0)
            for field, value in ((fields[0], full[fields[0]][:-1]), (fields[1], 777),
                                 (fields[1], True), (fields[1], 1.0), (fields[2], [["not", "valid"]])):
                with self.subTest(field=field, value_type=type(value).__name__):
                    self.assertNotEqual(readback(dict(full, **{field: value})).returncode, 0)

    def test_all_three_treatment_design_cuts_by_brute_force(self):
        t = tuple("ABC")
        options = [g for length in range(1, 4) for g in combinations(t, length)]
        for groups in combinations_with_replacement(options, 3):
            b = dict(zip(t, groups))  # treatment labels intentionally equal block labels
            for pair in combinations(t, 2):
                cert = minimum_cut(t, b, pair)
                expected = next(k for k in range(4) if any(
                    pair[1] not in reachable(b, lost, pair[0]) for lost in combinations(b, k)))
                self.assertEqual(cert["minimum_lost_blocks"], expected)
                check_certificate(t, b, cert)

    def test_balanced_fano(self):
        t, b = load_design(ROOT / "examples/fano.json")
        case = scenario(t, b, None)
        self.assertEqual({r["variance_factor"] for r in case["pairs"]}, {F(6, 7)})
        self.assertEqual(len(case["pairs"]), 21)

    def test_variable_capacity_one_block_loss_and_isolation(self):
        t = ("A", "B", "C", "D")
        b = {"single": ("D",), "triple": ("A", "B", "C")}
        cases = audit(t, b, ("A", "C"))["cases"]
        self.assertEqual([c["estimable"] for c in cases], [3, 3, 0])
        self.assertEqual([c["selected"] for c in cases], [2, 2, None])
        self.assertEqual(cases[-1]["components"], [[x] for x in t])
        only = audit(t, {"one": ("A", "C")}, ("A", "C"))
        self.assertEqual(only["cases"][1]["estimable"], 0)

    def test_bad_swap(self):
        for args in [["B1","A","B1","B"], ["B1","A","B2","B"], ["B1","X","B2","C"]]:
            with self.assertRaises(ValueError):
                exchange(self.b, args)

    def test_malformed_input(self):
        texts = [json.dumps(d) for d in [
            None, {"treatments":["A","B"],"blocks":{"x":["C"]}},
            {"treatments":["A","B"],"blocks":{"x":["A","A"]}},
            {"treatments":["A","A"],"blocks":{"x":["A"]}},
            {"treatments":["A","B"],"blocks":{}},
        ]]
        texts.append('{"treatments":["A","B"],"blocks":{"x":["A"],"x":["B"]}}')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "design.json"
            for body in texts:
                path.write_text(body, encoding="utf-8")
                with self.subTest(body=body), self.assertRaises(ValueError):
                    load_design(path)


if __name__ == "__main__":
    unittest.main()
