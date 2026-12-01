import csv
import io
import itertools
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from make_examples import row, statement


class Ledger(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.db = self.path / "ledger.db"
        self.files = sorted((ROOT / "examples").glob("*.ofx"))

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(ROOT / "relay.py"), "--db", str(self.db), *map(str, args)],
                                text=True, capture_output=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def report(self):
        return json.loads(self.cli("report", "--format", "json").stdout)

    def custom(self, rows, name="test.ofx", currency="USD"):
        file = self.path / name
        file.write_bytes(statement([("0001", currency, rows, "0.00")]))
        return file

    def test_v0_all_arrival_orders_converge(self):
        baseline = None
        for order in itertools.permutations(self.files[:3]):
            self.db.unlink(missing_ok=True)
            self.cli("import", *order)
            report = self.report()
            self.assertEqual([(r["acctid"],r["fitid"],r["amount"]) for r in report["active"]],
                             [("0001","C-9","-3.75"), ("0001","P-9","1000.1"), ("0002","C-7","20.2")])
            self.assertEqual([a["movement"] for a in report["totals"]], ["996.35", "20.2"])
            self.assertEqual(report["repeated_observations"], 2)
            self.assertEqual(report["holds"], [])
            if baseline is not None:
                self.assertEqual(baseline, report)
            baseline = report

    def test_late_target_releases_hold_and_archive_replay_is_idempotent(self):
        self.cli("import", self.files[2])
        self.assertEqual(self.report()["holds"][0]["issues"][0]["code"], "missing-target")
        self.cli("import", *self.files[:2])
        before = self.report()
        self.cli("import", *self.files[:3], self.files[0])
        self.assertEqual(self.report(), before)
        chains = {tuple(chain["ids"]): chain["state"] for chain in before["chains"]}
        self.assertEqual(chains[("F-2","F-3")], "deleted")
        self.assertEqual(chains[("C-7","C-8","C-9")], "active")

    def test_conflict_fork_and_orphan_only_withhold_connected_entries(self):
        self.cli("import", *self.files)
        r = self.report()
        self.assertEqual([x["fitid"] for x in r["active"]], ["C-9", "C-7"])
        self.assertEqual({x["code"] for c in r["holds"] for x in c["issues"]},
                         {"conflicting-fitid", "fork", "missing-target"})
        variants = next(x for x in r["events"] if x["fitid"] == "P-9")
        self.assertEqual(sorted(len(v["origins"]) for v in variants["variants"]), [1,2])

    def test_cycle_and_correction_of_delete_are_quarantined(self):
        self.cli("import", self.custom([
            row("a","10","A","b","REPLACE"),row("b","20","B","a","REPLACE"),
            row("c","2","C"),row("d","0","D","c","DELETE"),row("e","5","E","d","REPLACE")]))
        self.assertEqual(self.report()["active"], [])
        self.assertEqual({i["code"] for h in self.report()["holds"] for i in h["issues"]},
                         {"cycle", "corrects-delete"})

    def test_exact_decimal_and_duplicate_normalization(self):
        self.cli("import", self.custom([
            row("i","10000000000000000000000000000","I"),row("j","0.0001","J"),
            row("k","-0.01","K"),row("k","-0.0100","K")]))
        self.assertEqual(self.report()["totals"][0]["movement"], "9999999999999999999999999999.9901")
        self.assertEqual(self.report()["repeated_observations"],1)

    def test_csv_quotes_fields_and_leading_zero_ids(self):
        self.cli("import", self.custom([row("00009","10.00",'Corner, "Deli"')]))
        data = list(csv.DictReader(io.StringIO(self.cli("report","--format","csv").stdout)))
        self.assertEqual((data[0]["fitid"],data[0]["acctid"],data[0]["name"]), ("00009","0001",'Corner, "Deli"'))

    def test_invalid_batch_is_atomic(self):
        self.cli("import", self.files[0])
        before = self.report()
        bad = self.custom([row("bad","NaN","Bogus")])
        result = self.cli("import", self.files[1], bad, ok=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("TRNAMT", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.report(), before)

    def test_foreign_currency_and_malformed_correction_rejected(self):
        source = self.custom([row("key","9","K")])
        good = source.read_bytes()
        for tag in [b"<CORRECTFITID>target</CORRECTFITID>",b"<CURRENCY><CURSYM>EUR</CURSYM></CURRENCY>",
                    b"<FITID>other</FITID>"]:
            source.write_bytes(good.replace(b"</STMTTRN>",tag+b"</STMTTRN>"))
            self.assertNotEqual(self.cli("import",source,ok=False).returncode,0)

    def test_currency_change_within_chain_held(self):
        self.cli("import", self.custom([row("x","2","X")]),
                 self.custom([row("y","2","Y","x","REPLACE")],"eur.ofx","EUR"))
        self.assertEqual(self.report()["holds"][0]["issues"][0]["code"], "currency-change")

    def test_archive_hash_checked_before_reporting(self):
        self.cli("import", self.files[0])
        with sqlite3.connect(self.db) as conn:
            conn.execute("UPDATE documents SET body = body || ' '")
        result = self.cli("report", ok=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("digest", result.stderr.lower())

    def test_report_without_database_does_not_create_one(self):
        self.assertNotEqual(self.cli("report", ok=False).returncode,0)
        self.assertFalse(self.db.exists())


if __name__ == "__main__":
    unittest.main()
