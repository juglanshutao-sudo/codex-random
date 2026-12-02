import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JOB = ROOT / "examples/rear.json"
STOCK = ROOT / "examples/stock.csv"


class Workflow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.job = json.loads(JOB.read_text())
        self.path = Path(self.tmp.name) / "轮组.json"
        self.stock = STOCK
        self.ticket = Path(self.tmp.name) / "ticket.json"

    def run_cli(self, *args, code=0):
        p = subprocess.run([sys.executable, "-B", str(ROOT / "spoke_order.py"), *map(str, args)],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, code, p.stderr)
        if code:
            self.assertNotIn("Traceback", p.stderr)
            self.assertEqual(p.stdout, "")
            return p.stderr
        return p.stdout

    def save_job(self):
        self.path.write_text(json.dumps(self.job), encoding="utf-8")
        return self.path

    def plan(self):
        return json.loads(self.run_cli("plan", self.save_job(), self.stock, "--format", "json"))

    def confirm(self):
        data = self.run_cli("confirm", self.save_job(), self.stock, "--left", "A14-294", "--by", "林")
        self.ticket.write_text(data)
        return json.loads(data)

    def test_manufacturer_observed_centerline_values(self):
        observation = json.loads((ROOT / "evidence/son-observed.json").read_text())
        self.job["bore_correction"] = "centerline"
        results = self.plan()["sides"]
        for side, key in [("left", "calculated_length_left"), ("right", "calculated_length")]:
            display = float(observation["vendor_display"][key].replace(",", "."))
            self.assertEqual(round(results[side]["length_mm"], 1), display)

    def test_interval_changes_the_nearest_offered_sku(self):
        result = self.plan()
        self.assertEqual(result["sides"]["left"]["status"], "review")
        self.assertEqual(result["sides"]["left"]["nearest_skus"], ["A14-292", "A14-294"])
        self.assertEqual(result["sides"]["right"]["suggested_sku"], "A14-292")

    def test_swapping_sides_swaps_geometry_and_demand(self):
        left = self.plan()["sides"]["left"]
        self.job["left"], self.job["right"] = self.job["right"], self.job["left"]
        self.assertEqual(self.plan()["sides"]["right"], left)

    def test_manual_decision_required(self):
        self.assertIn("left", self.run_cli("confirm", self.save_job(), STOCK, "--by", "林", code=2))

    def test_confirm_order_and_changed_measurement(self):
        self.confirm()
        rows = list(csv.DictReader(io.StringIO(self.run_cli("order", self.path, STOCK, self.ticket,
                                                          "--format", "csv"))))
        self.assertEqual({r["sku"]: int(r["qty"]) for r in rows}, {"A14-294": 18, "A14-292": 17})
        self.assertTrue(all(r["approved_by"] == "林" for r in rows))
        self.job["erd_mm"]["value"] += 1
        self.assertIn("重新确认", self.run_cli("order", self.save_job(), STOCK, self.ticket, code=2))

    def test_matching_sku_merges_sides_and_spares(self):
        self.job["right"] = dict(self.job["left"], spares=3)
        self.ticket.write_text(self.run_cli("confirm", self.save_job(), STOCK, "--left", "A14-294",
                                            "--right", "A14-294", "--by", "李"))
        order = json.loads(self.run_cli("order", self.path, STOCK, self.ticket, "--format", "json"))
        self.assertEqual(len(order["lines"]), 1)
        self.assertEqual(order["lines"][0]["qty"], 37)

    def test_missing_length_and_unknown_geometry(self):
        self.job["erd_mm"] = 550
        self.assertEqual(self.plan()["sides"]["right"]["status"], "unavailable")
        self.assertIn("right", self.run_cli("confirm", self.path, STOCK, "--by", "林", code=2))
        self.job["layout"] = "straight-pull"
        self.assertIn("layout", self.run_cli("plan", self.save_job(), STOCK, code=2))

    def test_mixed_series_half_mm_stock_and_asymmetric_crosses(self):
        self.job["left"].update(series="Silver")
        self.job["right"].update(crosses=1)
        plan = self.plan()
        self.assertIn("B-2935", plan["sides"]["left"]["eligible_skus"])
        self.assertEqual(plan["sides"]["right"]["status"], "unavailable")

    def test_compare_new_rim_after_remeasurement(self):
        self.job["erd_mm"]["value"] += 4
        changes = json.loads(self.run_cli("compare", JOB, self.save_job(), STOCK, "--format", "json"))
        self.assertGreater(changes["sides"]["left"]["delta_mm"], 1.9)
        self.assertNotEqual(changes["sides"]["right"]["before"], changes["sides"]["right"]["after"])

    def test_bad_measurements_are_actionable(self):
        for updates, field in [({"rim_holes": 28}, "holes"), ({"erd_mm": True}, "erd_mm"),
                               ({"erd_mm": {"value": 600, "plus_minus": -1}}, "plus_minus"),
                               ({"erd_mm": 40}, "pcd_mm"), ({"erd_reference": "bead-seat"}, "erd_reference")]:
            with self.subTest(field=field):
                self.job = dict(json.loads(JOB.read_text()), **updates)
                self.assertIn(field, self.run_cli("plan", self.save_job(), STOCK, code=2))

    def test_choice_must_cover_the_whole_interval(self):
        self.assertIn("A14-288", self.run_cli("confirm", self.save_job(), STOCK, "--by", "林",
                                            "--left", "A14-288", code=2))

    def test_catalog_conflict(self):
        catalog = Path(self.tmp.name) / "catalog.csv"
        catalog.write_text(STOCK.read_text() + "Silver,演示厂 B,2 mm 银色 J-bend,A14-288,299\n")
        self.assertIn("A14-288", self.run_cli("plan", JOB, catalog, code=2))

    def test_revised_ticket_revalidated(self):
        ticket = self.confirm()
        ticket["choices"]["right"] = "A14-288"
        self.ticket.write_text(json.dumps(ticket))
        self.assertIn("A14-288", self.run_cli("order", self.path, STOCK, self.ticket, code=2))
