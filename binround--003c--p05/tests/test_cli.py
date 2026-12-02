import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
CMD = [sys.executable, "-B", str(ROOT / "binround.py")]


def run(*args):
    return subprocess.run([*CMD, *map(str, args)], capture_output=True, text=True)


class BuyerWorkflow(unittest.TestCase):
    def plan(self, *args, policies=EX / "bins.csv", movements=EX / "movements.csv"):
        return run(policies, movements, "--through", "2026-12-07", *args)

    def test_audit_reconciles_to_csv(self):
        process = self.plan("--format", "json")
        self.assertEqual(process.returncode, 0, process.stderr)
        audit = json.loads(process.stdout)
        rows = {r["bin"]: r for r in audit["lines"]}
        pump = rows["PUMP-1"]
        self.assertEqual((pump["inbound"], pump["reserved"], pump["available"]), ("5", "6", "3.5"))
        self.assertEqual((pump["order_packs"], pump["order_issue_units"], pump["after_receipt"]), (4, "10", "13.5"))
        self.assertEqual(rows["LATHE"]["available"], "-9")
        self.assertEqual(rows["LATHE"]["order_packs"], 2)
        self.assertEqual(rows["PUMP-2"]["order_packs"], 0)
        reasons = {m["ref"]: m["disposition"] for m in audit["movements"]}
        self.assertEqual(reasons["RQ-806/1"], "pending")
        self.assertEqual(reasons["WO-661/1"], "after_horizon")
        self.assertEqual(reasons["PO-117/1"], "cancelled")
        self.assertEqual(reasons["WO-458/1"], "included")
        csv_run = self.plan()
        self.assertEqual(csv_run.returncode, 0, csv_run.stderr)
        sheet = list(csv.DictReader(io.StringIO(csv_run.stdout)))
        self.assertEqual(len(sheet), 3)
        self.assertEqual({r["bin"]: r["available"] for r in sheet}, {k: v["available"] for k, v in rows.items()})
        self.assertEqual(pump["supplier"], "Garland, Parts")

    def test_invalid_movement_keeps_previous_output(self):
        original = (EX / "movements.csv").read_text()
        for old, new, message in [
            ("2,roll", "2,piece", "unit"), ("2,roll", "2.5,roll", "whole"),
            ("6,m", "6e4,m", "decimal"), ("WO-458/1", "PO-120/1", "duplicate"),
            ("PUMP-1", "PUMP-9", "unknown"), ("2026-12-07", "2026-02-30", "date"),
        ]:
            with self.subTest(new=new), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "movements.csv"
                path.write_text(original.replace(old, new, 1))
                output = Path(temp) / "prior.csv"
                output.write_text("previous report")
                result = self.plan("-o", output, movements=path)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(message, result.stderr)
                self.assertIn("movements.csv", result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertEqual(output.read_text(), "previous report")

    def test_invalid_policy_rejected(self):
        original = (EX / "bins.csv").read_text()
        for old, new in [("m,roll,2.5", "m,m,2.5"), ("roll,2.5", "roll,0"), ("4.5,5,10", "4.5,15,10")]:
            with self.subTest(new=new), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "bins.csv"
                path.write_text(original.replace(old, new))
                result = self.plan(policies=path)
                self.assertEqual(result.returncode, 2)
                self.assertIn("bins.csv", result.stderr)

    def test_output_alias_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            bins = Path(temp) / "bins.csv"
            bins.write_bytes((EX / "bins.csv").read_bytes())
            link = Path(temp) / "report.csv"
            link.symlink_to(bins)
            result = self.plan("-o", link, policies=bins)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(bins.read_bytes(), (EX / "bins.csv").read_bytes())
            self.assertTrue(link.is_symlink())
