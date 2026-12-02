import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "examples/i09n-start.csv"
HEADER = "EXPOCODE,STNNBR,CASTNO,SAMPNO,BTLNBR,CTDPRS,CTDPRS_FLAG_W,OXYGEN_FLAG_W,OXYGEN,BTLNBR_FLAG_W"
UNITS = ",,,,,DBAR,,,UMOL/KG,"
ROW = "CR,01,2,001,A12,15.0,6,6,0.000,3"


class LedgerTests(unittest.TestCase):
    def run_file(self, content, *args, action="cells"):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "file.csv"
            path.write_text(content)
            return self.cli(path, *args, action=action)

    def cli(self, path, *args, action):
        return subprocess.run([sys.executable, str(ROOT / "bottle_flags.py"), action,
                               str(path), *args], text=True, capture_output=True)

    def fixture(self, rows=(ROW,), header=HEADER, units=UNITS):
        return "\n".join(["BOTTLE,t", "# 一次航次", header, units, *rows, "END_DATA", "# trailer", ""])

    def cells(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        return list(csv.DictReader(io.StringIO(result.stdout)))

    def test_roles_and_source_columns(self):
        result = self.cells(self.run_file(self.fixture()))
        by_name = {x["parameter"]: x for x in result}
        self.assertEqual(by_name["CTDPRS"]["meaning"], "interpolated_over_2_dbar")
        self.assertEqual(by_name["BTLNBR"]["meaning"], "leaking")
        oxygen = by_name["OXYGEN"]
        self.assertEqual((oxygen["meaning"], oxygen["line"], oxygen["value_column"], oxygen["flag_column"]),
                         ("replicate_mean", "5", "9", "8"))
        self.assertEqual((oxygen["raw"], oxygen["unit"], oxygen["sample"], oxygen["bottle"]),
                         ("0.000", "UMOL/KG", "001", "A12"))

    def test_real_summary_and_filter(self):
        proc = self.cli(SAMPLE, "--parameter", "SALNTY", "--json", action="summary")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        groups = {x["station"]: x for x in json.loads(proc.stdout)["groups"]}
        self.assertEqual(groups["901"]["missing"], 36)
        self.assertEqual(groups["2"]["flags"], {"2": 35, "3": 1})
        flagged = self.cells(self.cli(SAMPLE, "--station", "2", "--parameter", "SALNTY", "--flag", "3", action="cells"))
        self.assertEqual(len(flagged), 1)
        record = SAMPLE.read_text().splitlines()[int(flagged[0]["line"]) - 1]
        self.assertEqual(record.split(",")[int(flagged[0]["value_column"]) - 1].strip(), flagged[0]["raw"])

    def test_flag_and_fill_are_independent(self):
        row = ROW.replace("6,0.000", "2,-999")
        out = self.cells(self.run_file(self.fixture([row]), "--parameter", "OXYGEN"))[0]
        self.assertEqual((out["state"], out["raw"], out["flag"], out["meaning"]),
                         ("missing", "-999", "2", "acceptable"))
        legacy = self.fixture([ROW.replace("0.000", "-999.00")])
        self.assertEqual(self.cells(self.run_file(legacy, "--parameter", "OXYGEN"))[0]["state"], "present")
        self.assertEqual(self.cells(self.run_file(legacy, "--legacy-fill", "--parameter", "OXYGEN"))[0]["state"], "legacy_missing")

    def test_structure_errors_do_not_emit_partial_data(self):
        for broken in (self.fixture([ROW, ROW]), self.fixture([ROW, "CR,2"]), self.fixture().replace("END_DATA", ""),
                       self.fixture(header=HEADER.replace("OXYGEN_FLAG_W","SA_FLAG_W")),
                       self.fixture(units=UNITS[:-1])):
            with self.subTest(broken=broken[-65:]):
                out = self.run_file(broken)
                self.assertEqual(out.returncode, 2)
                self.assertFalse(out.stdout)
                self.assertNotIn("Traceback", out.stderr)

    def test_integer_cast_and_character_identifiers(self):
        collision = self.fixture([ROW, ROW.replace(",2,001,", ",02,001,")])
        out = self.run_file(collision)
        self.assertEqual(out.returncode, 2)
        self.assertIn("duplicate closure", out.stderr)
        good = self.fixture([ROW, ROW.replace(",2,001,", ",02,1,")])
        self.assertEqual(len(self.cells(self.run_file(good, "--parameter", "OXYGEN"))), 2)

    def test_joint_flag_and_missing_states(self):
        rows = [ROW, ROW.replace(",001,", ",002,").replace("0.000", "-999")]
        result = self.cells(self.run_file(self.fixture(rows), "--parameter", "OXYGEN", action="cross"))
        self.assertEqual({(r["state"], r["flag"], r["count"], r["first_line"]) for r in result},
                         {("missing", "6", "1", "6"), ("present", "6", "1", "5")})

    def test_no_selection(self):
        out = self.cli(SAMPLE, "--station", "999", action="cells")
        self.assertEqual(out.returncode, 3)
        self.assertFalse(out.stdout)


if __name__ == "__main__":
    unittest.main()
