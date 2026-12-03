import contextlib
import csv
import io
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

from sheet import epoch, handoff, main, parse_eop, parse_leaps

SAMPLES = Path(__file__).resolve().parent / "samples"
RAW = (SAMPLES / "finals2000A.daily").read_bytes()
LEAP = (SAMPLES / "leap-seconds.list").read_bytes()
TABLE = parse_eop(RAW)
LEAPS = parse_leaps(LEAP)


def get(mjd, policy="observed", table=TABLE, leaps=LEAPS):
    return epoch(table, leaps, policy, D(str(mjd)))


class HandoffTests(unittest.TestCase):
    def test_historical_leading_decimal(self):
        days = parse_eop((SAMPLES / "finals1973.txt").read_bytes())
        self.assertEqual(get(41684, table=days)["ut1_utc_s"], "0.8075000")

    def test_final_source_values(self):
        result = get(61287)
        self.assertEqual([result[k] for k in ("ut1_utc_s", "pm_x_arcsec", "pm_y_arcsec")],
                         ["0.0010332", "0.207145", "0.338025"])
        self.assertEqual((result["left_line"], result["right_line"]), (1, 1))

    def test_midpoint_a_b_provenance(self):
        item = get("61314.5")
        self.assertEqual(D(item["ut1_utc_s"]), D("-0.02279365"))
        self.assertEqual((item["ut1_left_grade"], item["ut1_right_grade"]), ("B", "I"))
        self.assertEqual((item["left_line"], item["right_line"]), (28, 29))
        self.assertEqual(get("61314.5", "final")["pm_reason"], "grade_excluded")

    def test_prediction_gate_and_exact_end(self):
        item = get("61376.5")
        self.assertEqual(item["ut1_reason"], "grade_excluded")
        self.assertEqual((item["pm_left_grade"], item["pm_right_grade"]), ("I", "P"))
        self.assertEqual(get("61376.5", "all")["status"], "ok")
        self.assertEqual(get(61376)["status"], "ok")
        self.assertEqual(get(61467, "all")["status"], "ok")
        self.assertEqual(get("61467.0001", "all")["pm_reason"], "outside_eop")
        self.assertEqual(get("61286.9", "all")["ut1_reason"], "outside_eop")

    def test_separate_flags_and_partial_b_pair(self):
        line = bytearray(RAW.splitlines()[0])
        line[16:17] = b"P"
        line[144:154] = b" " * 10
        mixed = parse_eop(bytes(line))
        item = get(61287, table=mixed)
        self.assertEqual(item["status"], "partial")
        self.assertEqual(item["ut1_left_grade"], "B")
        self.assertEqual(item["pm_reason"], "grade_excluded")
        self.assertEqual(get(61287, "all", mixed)["pm_x_arcsec"], "0.207112")
        line[154:165] = b" " * 11
        line[144:154] = RAW.splitlines()[0][144:154]
        line[57:58] = b"P"
        item = get(61287, table=parse_eop(bytes(line)))
        self.assertEqual((item["status"], item["pm_left_grade"], item["ut1_reason"]),
                         ("partial", "B", "grade_excluded"))

    def test_tail_placeholder_and_missing_day(self):
        lines = RAW.splitlines()
        clipped = parse_eop(b"\n".join([lines[0], lines[2][:15], lines[3][:68]]))
        self.assertEqual(get("61287.5", table=clipped)["ut1_reason"], "missing_day")
        self.assertEqual(get(61289, table=clipped)["pm_reason"], "missing_value")
        self.assertEqual(get(61290, table=clipped)["ut1_left_grade"], "I")

    def test_duplicate_malformed_dates_and_nonfinite(self):
        first = RAW.splitlines()[0]
        for blob in [first + b"\n" + first, b"xx" + first[2:],
                     first[:154] + b"        NaN" + first[165:], first[:161]]:
            with self.subTest(blob=blob), self.assertRaises(ValueError):
                parse_eop(blob)

    def test_actual_leap_second(self):
        days = parse_eop((SAMPLES / "finals2016.txt").read_bytes())
        for t, want in [("57753.5", "-0.40823125"), ("57753.99999", "-0.408702490575"),
                        ("57754", "0.5912975")]:
            self.assertEqual(D(get(t, table=days)["ut1_utc_s"]), D(want))

    def test_uncovered_leap_table(self):
        # Snapshot expires just after the left midnight.
        until = (61288 - 15020) * 86400
        table = parse_leaps(f"2272060800 10\n#@ {until}\n".encode())
        item = get("61287.5", leaps=table)
        self.assertEqual((item["status"], item["ut1_reason"]), ("partial", "leap_coverage"))
        self.assertEqual(get(61288, leaps=table)["status"], "ok")
        for raw in [b"0 10", b"1 10\n#@ 86400", b"0 10\n86400 12\n#@ 172800"]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_leaps(raw)

    def test_invalid_mjd_preserves_input_rows_and_identity(self):
        out = io.StringIO()
        handoff(RAW, LEAP, b"id,mjd_utc\nrepeat,NaN\nrepeat,61287\n", "all", out)
        rows = list(csv.DictReader(io.StringIO(out.getvalue())))
        self.assertEqual([row["input_row"] for row in rows], ["2", "3"])
        self.assertEqual(rows[0]["ut1_reason"], "invalid_mjd")
        self.assertEqual(len(rows[0]["eop_sha256"]), 64)
        self.assertEqual(rows[1]["status"], "ok")

    def test_output_atomic_and_input_protection(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
            target = Path(tmp) / "sheet.csv"
            bad = Path(tmp) / "observations.csv"
            target.write_text("original")
            bad.write_text("id,mjd_utc\na,61287\nb\n")
            args = [str(SAMPLES / "finals2000A.daily"), str(SAMPLES / "leap-seconds.list"), str(bad)]
            self.assertEqual(main(args + ["-o", str(target)]), 2)
            self.assertEqual(target.read_text(), "original")
            self.assertEqual(main(args + ["-o", str(bad)]), 2)
            self.assertTrue(bad.read_text().startswith("id,mjd_utc"))

if __name__ == "__main__":
    unittest.main()
