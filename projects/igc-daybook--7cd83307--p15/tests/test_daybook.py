import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from daybook import read_flight


def fix(clock, flag="A", pa="00100", gnss="00120", suffix=""):
    return f"B{clock}4500000N00700000E{flag}{pa}{gnss}{suffix}"


class DaybookTest(unittest.TestCase):
    def audit(self, lines, gap=30, difference=100):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "local.igc"
            log.write_bytes(("\r\n".join(lines)+"\r\n").encode("latin1"))
            return read_flight(log, gap, difference)

    def test_clock_and_fraction(self):
        audit, rows = read_flight(ROOT / "samples/midnight.igc", 30, 100)
        self.assertEqual((audit["summary"]["record_span_s"], rows[3].utc), (52, "2026-01-01T00:00:01.5Z"))
        self.assertEqual(audit["summary"]["covered_A_span_s"], 6.5)
        self.assertIsNone(rows[4].utc)
        self.assertIsNone(rows[4].gnss_minus_pressure_m)

    def test_invalid_does_not_bridge(self):
        audit, rows = self.audit([fix("100000"),fix("100001", "V", gnss="08999"),fix("100002")])
        self.assertEqual([r.segment for r in rows], [1, None, 2])
        self.assertEqual(audit["summary"]["covered_A_span_s"], 0)
        self.assertEqual(audit["summary"]["max_abs_difference_m"], 20)

    def test_reorder_duplicate_and_gap(self):
        audit, rows = self.audit(list(map(fix, ["120000","120030","115959","120030","120031","120102"])))
        self.assertEqual([r.order for r in rows][2:4], ["out_of_order","duplicate"])
        self.assertEqual(audit["summary"]["gaps"], 1)
        self.assertEqual(audit["summary"]["record_span_s"], 62)
        self.assertEqual(audit["summary"]["covered_A_span_s"], 30)

    def test_negative_zero_and_threshold(self):
        audit, rows = self.audit([fix("090000", pa="-0005", gnss="00095"),fix("090001", gnss="00000")])
        self.assertEqual(audit["flagged_lines"], [1])
        self.assertIsNone(rows[1].gnss_minus_pressure_m)
        audit, _ = self.audit([fix("090000", pa="00000")])
        self.assertEqual(audit["summary"]["comparable_fixes"], 0)
        self.assertIn("zero_pressure_series", [e["code"] for e in audit["events"]])

    def test_late_previous_day(self):
        audit, rows = self.audit(list(map(fix, ["235959","000002","235958","000003"])))
        self.assertEqual(rows[2].order, "ambiguous_late")
        self.assertEqual(audit["summary"]["record_span_s"], 4)
        self.assertIsNone(rows[0].utc)

    def test_explicit_day_and_dates(self):
        audit, rows = self.audit(["HFDTE280224",fix("215959"),"HFDTEDATE:290224,01",fix("030000")])
        self.assertEqual(rows[-1].utc, "2024-02-29T03:00:00Z")
        self.assertEqual(audit["summary"]["gaps"], 1)

    def test_bad_fields_stay_visible(self):
        audit, rows = self.audit(["HFDTE320124",fix("236060"),fix("120000").replace("4500000","9000001"),
                                  fix("120001").replace("00700000","00760000"),fix("120002")])
        self.assertEqual(audit["summary"]["malformed"], 3)
        self.assertIsNone(rows[0].utc)

    def test_bad_declaration_and_short_field(self):
        with self.assertRaisesRegex(ValueError,"positions"):
            self.audit(["I013535TDS",fix("120000")])
        audit, _ = self.audit(["I013637TDS",fix("120000",suffix="9"),fix("120000",suffix="01")])
        self.assertEqual(audit["summary"]["malformed"], 1)

    def test_declaration_fixed_before_any_B_record(self):
        with self.assertRaisesRegex(ValueError, r"line 4: .*I record"):
            self.audit(["HFDTE010125","I013636TDS",fix("120000",suffix="1"),
                        "I013737TDS",fix("120000",suffix="29")])
        for lines in (["Btruncated","I00"], ["I00","I00"]):
            with self.assertRaisesRegex(ValueError, r"line 2: .*I record"):
                self.audit(lines+[fix("120001")])

    def test_pending_date_conflict_or_corroboration(self):
        with self.assertRaisesRegex(ValueError, r"line 2: .*date header"):
            self.audit(["HFDTE010125","HFDTEDATE:020125,01",fix("120000")])
        with self.assertRaisesRegex(ValueError, r"line 5: .*date header"):
            self.audit(["HFDTE010125",fix("120000"),"HFDTE020125","Btruncated",
                        "HFDTE030125",fix("120100")])
        _, rows = self.audit(["HFDTE010125","HFDTEDATE:010125,01",fix("235959"),
                              "HFDTE020125","HFDTE020125",fix("000001")])
        self.assertEqual([r.utc for r in rows], ["2025-01-01T23:59:59Z","2025-01-02T00:00:01Z"])

    def test_common_step_and_dropout(self):
        audit, rows = read_flight(ROOT / "samples/rate-step.igc", 30, 100)
        self.assertEqual([(f["first_line"],f["last_line"],f["rate_mps"]) for f in audit["rate_flags"]],
                         [(4,5,80),(4,5,80)])
        self.assertNotIn(5, audit["flagged_lines"])
        self.assertEqual(audit["summary"]["rates"]["gnss"]["intervals"], 2)
        self.assertEqual(audit["summary"]["rates"]["pressure"]["intervals"], 4)
        self.assertEqual(rows[2].pressure_rate_mps, 50)
        self.assertIsNone(rows[4].gnss_rate_mps)
        self.assertEqual(rows[4].pressure_rate_mps, 0)
        self.assertIsNone(rows[-1].interval_s)

    def test_rates_respect_every_break(self):
        lines=[fix("000001"),fix("000001"),fix("000002"),fix("000001"),fix("000003"),
               "Bbad",fix("000004"),fix("000010","V"),fix("000011"),fix("000100")]
        audit, rows = self.audit(lines)
        self.assertTrue(all(row.interval_s is None for row in rows))
        self.assertEqual(audit["summary"]["rates"]["pressure"]["intervals"], 0)
        self.assertEqual(audit["rate_flags"], [])

    def test_exact_fractional_rate_threshold(self):
        audit, rows = self.audit(["I013637TDS",fix("000001",gnss="01029",suffix="00"),
                                  fix("000001",gnss="01000",suffix="58")])
        self.assertAlmostEqual(rows[-1].gnss_rate_mps, -50)
        self.assertEqual(audit["rate_flags"], [])
        audit, _ = self.audit(["I013637TDS",fix("000001",gnss="01030",suffix="00"),
                               fix("000001",gnss="01000",suffix="58")])
        self.assertLess(audit["rate_flags"][0]["rate_mps"], -50)

    def test_export_readback_and_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "published"
            cmd = [sys.executable,str(ROOT/"daybook.py"),str(ROOT/"samples/midnight.igc"),"--out",str(out),"--json"]
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            document = json.loads(result.stdout)
            self.assertEqual(document, json.loads((out/"audit.json").read_text()))
            with (out/"fixes.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows)+document["summary"]["malformed"], document["summary"]["b_records"])
            self.assertEqual(rows[3]["gnss_minus_pressure_m"], "120")
            result = subprocess.run(cmd, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"already exists", result.stderr)

    def test_no_parseable_fix(self):
        with self.assertRaisesRegex(ValueError, "no parseable B"):
            self.audit(["AXXX", "Btruncated"])


if __name__ == "__main__":
    unittest.main()
