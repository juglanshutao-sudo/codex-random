"""Independent expected outcomes and CLI replay; run from any directory."""
import csv
import io
import json
import subprocess
import sys
import unittest
from scoring import score, as_csv, as_text
from yardstick import ROOT, DEMO, sources


class ScoreTest(unittest.TestCase):
    def setUp(self):
        self.data = sources(DEMO)

    def test_midnight_tie_and_out_of_order_sheet(self):
        r = score(self.data)
        self.assertEqual((r["scored"], r["held"], r["common"]), (4, 4, 3))
        self.assertEqual([b["place"] for b in r["rows"][:4]], [1, 1, 3, 4])
        a, b, _, flint = r["rows"][:4]
        self.assertEqual((a["line"], a["elapsed"], b["line"], b["elapsed"]), ("4", "1800", "2", "1320"))
        self.assertEqual((b["factor"], b["normalized"], b["corrected"]), ("3/2", "1980", "1800"))
        self.assertEqual((flint["exact"], flint["corrected"]), ("44750/23", "1946"))

    def test_held_sheets_retain_records(self):
        r = score(self.data)
        missing, retired, dup, absent = r["rows"][4:]
        self.assertEqual((missing["reason"], retired["reason"], absent["reason"]),
                         ("missing local PN", "RET", "no observation"))
        self.assertEqual([o["record"] for o in dup["observations"]], [7, 8])
        self.assertEqual([o["line"] for o in dup["observations"]], [6, 7])
        exported = list(csv.DictReader(io.StringIO(as_csv(r))))
        self.assertEqual(json.loads(exported[6]["observations"]), dup["observations"])
        self.assertIn("PROVISIONAL", as_text(r))

    def test_ordinary_same_course(self):
        r = score(self.data, "ordinary", "1", 3)
        self.assertEqual((r["scored"], r["held"], r["common"]), (3, 5, None))
        self.assertTrue(all(b["factor"] == "1" for b in r["rows"][:3]))
        self.assertIn("course requires", next(b for b in r["rows"] if b["sail"] == "GBR 82")["reason"])

    def test_precision_and_half_up(self):
        self.data["entries"] = "sail,boat,group,pn\nA,Alpha,Blue,1000\nB,Beta,Blue,1000\n"
        self.data["finishes"] = ("sail,finish,laps,status\nA,2026-07-11T23:45:01.500Z,1,FIN\n"
                                 "B,2026-07-11T23:45:01.510Z,1,FIN\n")
        whole = score(self.data)["rows"]
        fine = score(self.data, precision="0.01")["rows"]
        self.assertEqual([(b["place"], b["corrected"]) for b in whole], [(1, "2"), (1, "2")])
        self.assertEqual([(b["place"], b["corrected"]) for b in fine], [(1, "1.50"), (2, "1.51")])

    def test_dates_errors_and_unknown_boat(self):
        self.data["finishes"] = ("sail,finish,laps,status\nGBR 17,00:15:00,3,FIN\n"
                                 "GBR 82,2026-07-11T23:40:00Z,3,FIN\nX,2026-07-11T23:59:59Z,1,FIN\n")
        r = score(self.data)
        self.assertEqual((r["common"], r["scored"], r["held"]), (None, 0, 9))
        by = {b["sail"]: b for b in r["rows"]}
        self.assertEqual(by["GBR 17"]["reason"], "invalid finish UTC")
        self.assertEqual(by["GBR 82"]["reason"], "finish must follow start")
        self.assertEqual(by["X"]["reason"], "unregistered sail")

    def test_unique_keys_and_csv(self):
        for key, change in (("starts", "Blue,2026-01-01T12:00:00Z\n"),
                            ("entries", "GBR 17,X,Y,1000\n"), ("finishes", "too,few,fields\n")):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                score({**self.data, key: self.data[key] + change})

    def test_cli_from_another_directory(self):
        command = [sys.executable, "-B", str(ROOT / "yardstick.py"), "score", str(DEMO), "--mode",
                   "average", "--precision", "1", "--format", "json"]
        result = json.loads(subprocess.check_output(command, cwd=DEMO))
        self.assertEqual(result, score(self.data))


if __name__ == "__main__":
    unittest.main(verbosity=2)
