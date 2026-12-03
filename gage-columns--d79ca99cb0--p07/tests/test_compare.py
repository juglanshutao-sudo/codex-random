import csv
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

PROJECT = Path(__file__).resolve().parents[1]
EXAMPLES = PROJECT / "examples"


class Comparison(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def cli(self, *args, expected=0):
        result = subprocess.run([sys.executable, str(PROJECT / "gage.py"), *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stderr)
        return result

    def archive(self, raw, name):
        rdb = self.folder / (name + ".rdb")
        rdb.write_bytes(raw)
        path = self.folder / (name + ".zip")
        self.cli("export", rdb, path)
        return path

    def compare(self, left, right):
        before = self.archive(left, "before")
        after = self.archive(right, "after")
        result = self.cli("compare", before, after)
        return list(csv.DictReader(StringIO(result.stdout))), result.stderr

    def test_demo_reordered_stations_sensors_and_dst(self):
        before = (EXAMPLES / "revision-before.rdb").read_bytes()
        after = (EXAMPLES / "revision-after.rdb").read_bytes()
        rows, summary = self.compare(before, after)
        self.assertIn('"unchanged": 3', summary)
        self.assertEqual([row["change"] for row in rows],
                         ["qualifier", "value", "value+qualifier", "removed", "removed", "added", "added"])
        for row in rows:
            self.assertEqual(row["site_no"], "00010001")
            for side, raw in [("before", before), ("after", after)]:
                line = row[side + "_source_line"]
                if line:
                    cells = raw.decode().splitlines()[int(line) - 1].split("\t")
                    for cell in ("value", "qualifier"):
                        position = int(row[side + "_" + cell + "_position"])
                        self.assertEqual(cells[position - 1], row[side + "_" + cell + "_raw"])
        self.assertEqual([(row["tz_cd"], row["descriptor"], row["before_value_raw"], row["after_value_raw"])
                          for row in rows[:3]], [("EDT","01","1.00","1.00"), ("EDT","04","9","9.0"),
                                                ("EST","01","1.40","1.45")])

    def test_duplicate_keys_and_blank_identity_return_every_candidate(self):
        schema = "agency_cd\tsite_no\tdatetime\t01_00060\n5s\t15s\t20d\t14n\n"
        before = (schema + "XX\t001\td\t1\nXX\t001\td\t2\nXX\t\td\t3\n").encode()
        after = (schema + "XX\t\td\t4\nXX\t001\td\t9\n").encode()
        rows, summary = self.compare(before, after)
        self.assertIn('2 observation keys | {"ambiguous": 1, "incomplete-key": 1}', summary)
        self.assertEqual([(r["change"], r["before_value_raw"], r["after_value_raw"]) for r in rows],
                         [("incomplete-key", "3", ""), ("incomplete-key", "", "4"),
                          ("ambiguous", "1", ""), ("ambiguous", "2", ""), ("ambiguous", "", "9")])
        self.assertTrue(all(bool(r["before_source_line"]) != bool(r["after_source_line"]) for r in rows))

    def test_code_column_added_empty_timezone_state_series_identity(self):
        base = b"agency_cd\tsite_no\tdatetime\t07_00060_00003\n5s\t15s\t20d\t14n\nX\t01\td\t10"
        with_code = base.replace(b"00003\n", b"00003\t07_00060_00003_cd\n")
        with_code = with_code.replace(b"14n\n", b"14n\t10s\n") + b"\t"
        rows, _ = self.compare(base, with_code)
        self.assertEqual([(r["change"], r["before_qualifier_status"], r["after_qualifier_status"]) for r in rows],
                         [("qualifier", "no-column", "blank")])
        for file in self.folder.glob("*"):
            file.unlink()
        with_zone = base.replace(b"datetime\t", b"datetime\ttz_cd\t").replace(b"20d\t", b"20d\t6s\t")
        rows, _ = self.compare(base, with_zone.replace(b"\td\t10", b"\td\t\t10"))
        self.assertEqual({(r["change"], r["tz_status"]) for r in rows}, {("removed","no-column"),("added","blank")})
        for file in self.folder.glob("*"):
            file.unlink()
        rows, _ = self.compare(base, base.replace(b"_00003", b"_00001"))
        self.assertEqual({(r["change"],r["statistic"]) for r in rows}, {("added","00001"),("removed","00003")})

    def test_real_reordering_only_and_empty_tables(self):
        source = (EXAMPLES / "chattooga.rdb").read_bytes().splitlines(keepends=True)
        first = next(i for i, line in enumerate(source) if line.startswith(b"USGS\t"))
        left = b"".join(source)
        right = b"".join(source[:first] + source[first:][::-1])
        rows, summary = self.compare(left, right)
        self.assertEqual(rows, [])
        self.assertIn('31 observation keys | {"unchanged": 31}', summary)
        for file in self.folder.glob("*"):
            file.unlink()
        schema = b"".join(source[:first])
        rows, summary = self.compare(schema, schema)
        self.assertEqual(rows, [])
        self.assertIn("0 observation keys | {}", summary)

    def test_validates_both_archives_before_emitting_report(self):
        src = (EXAMPLES / "chattooga.rdb").read_bytes()
        good = self.archive(src, "good")
        broken = self.folder / "broken.zip"
        with ZipFile(good) as original, ZipFile(broken, "w") as output:
            for name in original.namelist():
                data = original.read(name)
                if name == "observations.csv":
                    data = data.replace(b",191,A,", b",192,A,")
                output.writestr(name, data)
        for left, right in [(good, broken),(broken, good)]:
            result = self.cli("compare", left, right, expected=2)
            self.assertEqual(result.stdout, "")
            self.assertIn("SHA-256", result.stderr)


if __name__ == "__main__":
    unittest.main()
