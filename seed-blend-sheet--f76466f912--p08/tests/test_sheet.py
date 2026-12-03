import json
import subprocess
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path

from seed_sheet import plan, SheetError

ROOT = Path(__file__).resolve().parents[1]


def fixture(name="paddock"):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text())


class SheetTests(unittest.TestCase):
    def test_complete_job_conserves_lots_and_species(self):
        report = plan(fixture())
        self.assertEqual(report["status"], "covered")
        self.assertEqual([lot["planned_bulk"] for lot in report["lots"]], [10, 5])
        self.assertEqual([s["extra_pls"] for s in report["species"]], [D(".052"), D(".3")])
        for lot in report["lots"]:
            self.assertEqual(lot["left_bulk"] + lot["planned_bulk"], lot["stock_bulk"])
        for s in report["species"]:
            self.assertEqual(s["supplied_pls"], sum(p["contribution_pls"] for lot in report["lots"]
                             for p in lot["components"] if p["species"] == s["species"]))

    def test_zero_and_short(self):
        report = plan(fixture("short"))
        self.assertEqual(report["status"], "short")
        self.assertEqual(report["species"][0]["short_pls"], D("1.25"))
        self.assertEqual([row["left_bulk"] for row in report["lots"]], [3, D(".12")])

    def test_review_scale_only(self):
        d = fixture("scale-check")
        report = plan(d)
        lot, row = report["lots"][0], report["species"][0]
        self.assertEqual(lot["reason"], "scale_limited")
        self.assertEqual(lot["substep_tail_bulk"], D(".12"))
        self.assertEqual(lot["components"][0]["substep_tail_pls"], D(".09"))
        self.assertEqual((row["stock_short_pls"], row["scale_short_pls"]), (0, D(".02")))
        d["scale_step"] = "0.01"
        fine = plan(d)
        self.assertEqual(fine["lots"][0]["planned_bulk"], D("1.03"))
        self.assertEqual(fine["status"], "covered")
        self.assertEqual(fine["species"][0]["extra_pls"], D(".0025"))

    def test_combined_shortage_and_fixed_eligibility(self):
        d = fixture("short")
        fixed = dict(d["lots"][-1], id="Reserved", mode="fixed", stock_bulk="9.20", draw_bulk=0)
        d["lots"].append(fixed)
        report = plan(d)
        row = report["species"][0]
        self.assertEqual(report["lots"][-1]["reason"], "stock_and_scale_limited")
        self.assertEqual((row["short_pls"], row["stock_short_pls"], row["scale_short_pls"]),
                         (D("1.25"), D("1.16"), D(".09")))
        d["lots"][1]["stock_bulk"] = 1
        self.assertEqual(plan(d)["lots"][-1]["reason"], "stock_limited")

    def test_public_colorado(self):
        d = fixture()
        lot = d["lots"].pop()
        d["lots"] = [lot]
        d["targets"] = [{"species": "Western wheatgrass", "pls_total": 350}]
        lot.update(stock_bulk=900, draw_bulk="816.5")
        lot["components"] = [dict(species=name, purity_pct=purity, germ_pct=germ, hard_pct=0, dormant_pct=0)
             for name, purity, germ in [("Western wheatgrass", "47.67", 90), ("Sideoats grama", "14.25", 86),
                                      ("Green needlegrass", "8.28", 74), ("Blue grama", "7.66", 80)]]
        results = plan(d)["species"]
        self.assertEqual([r["supplied_pls"] for r in results],
                         list(map(D, ("350.302995", "100.062075", "50.028588", "50.03512"))))
        self.assertEqual([r["requested"] for r in results], [True, False, False, False])

    def test_public_radish(self):
        d = fixture()
        d["lots"] = d["lots"][:1]
        d["lots"][0]["stock_bulk"] = 2000
        d["scale_step"] = 1
        d["targets"] = [{"species": "Radish", "pls_total": 1000}]
        lot = plan(d)["lots"][0]
        self.assertEqual(lot["components"][0]["pls_fraction"], D(".7104"))
        self.assertEqual(lot["planned_bulk"], 1408)

    def test_coated_alfalfa_and_credit(self):
        d = fixture()
        lot = d["lots"].pop()
        d["lots"] = [lot]
        lot["components"] = [dict(species="Alfalfa", purity_pct="65.8", germ_pct=80, hard_pct=10, dormant_pct=0)]
        self.assertEqual(plan(d)["lots"][0]["components"][0]["pls_fraction"], D(".5922"))
        d["credit"]["hard"] = False
        self.assertEqual(plan(d)["lots"][0]["components"][0]["pls_fraction"], D(".5264"))
        lot["components"][0]["dormant_pct"] = 5
        d["credit"]["dormant"] = True
        self.assertEqual(plan(d)["lots"][0]["components"][0]["pls_fraction"], D(".5593"))

    def test_invalid_inputs(self):
        changes = [("stock_bulk", "-1"), ("purity_basis", "excluding_coating"), ("draw_bulk", 14),
                   ("draw_bulk", "1.01"), ("drwa_bulk", 0)]
        for key, value in changes:
            d = fixture()
            d["lots"][1][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(SheetError):
                plan(d)
        for key, value in [("purity_pct", 80), ("germ_pct", 110), ("hard_pct", 30)]:
            d = fixture()
            d["lots"][1]["components"][0][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(SheetError):
                plan(d)

    def test_policy_comparison_cli(self):
        import hashlib
        import tempfile
        d = fixture("policy-trial")
        d["credit"] = {"hard": False, "dormant": False}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "job.json"
            path.write_text(json.dumps(d))
            before = path.read_bytes()
            command = [sys.executable, str(ROOT / "seed_sheet.py"), str(path), "--json"]
            run = subprocess.run(command + ["--compare-policies"], capture_output=True, text=True)
            self.assertEqual(run.returncode, 3)
            self.assertEqual(before, path.read_bytes())
            comparison = json.loads(run.stdout)
            scenarios = comparison["scenarios"]
            self.assertEqual(comparison["input_sha256"], hashlib.sha256(before).hexdigest())
            self.assertEqual([r["selected"] for r in scenarios], [True, False, False, False])
            self.assertEqual([r["lots"][1]["planned_bulk"] for r in scenarios], ["12", "10.85", "12", "10.5"])
            self.assertEqual([r["species"][0]["short_pls"] for r in scenarios], ["0.1832", "0", "0", "0"])
            self.assertEqual([r["species"][0]["extra_pls"] for r in scenarios], ["0", "0.02537", "0.0168", "0.0181"])
            for scenario in scenarios:
                self.assertEqual([lot["stock_bulk"] for lot in scenario["lots"]], ["5", "12", "2"])
                d["credit"] = scenario["credit"]
                path.write_text(json.dumps(d))
                single = subprocess.run(command, capture_output=True, text=True)
                self.assertIn(single.returncode, [0, 3])
                original = json.loads(single.stdout)
                self.assertEqual(scenario["species"], original["species"])
                self.assertEqual(scenario["lots"], original["lots"])

    def test_cli(self):
        for name, code in [("paddock", 0), ("short", 3)]:
            run = subprocess.run([sys.executable, str(ROOT / "seed_sheet.py"), str(ROOT / "examples" / (name + ".json")), "--json"],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, code)
            self.assertEqual(len(json.loads(run.stdout)["input_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
