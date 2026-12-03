import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

PROJECT = Path(__file__).resolve().parents[1]
REAL = PROJECT / "examples/chattooga.rdb"
EDGE = PROJECT / "examples/pairing.rdb"


class Flow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.archive = self.base / "archive.zip"

    def run_cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(PROJECT / "gage.py"), *map(str, args)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if ok else 2, result.stderr)
        if not ok:
            self.assertNotIn("Traceback", result.stderr)
        return result.stdout if ok else result.stderr

    def test_real_round_trip_and_source_coordinates(self):
        self.assertEqual(hashlib.sha256(REAL.read_bytes()).hexdigest(),
                         "c17d0dd5028ce167b7ce1c92ed8fdd4dd0a39816a577bbbd5546292b3596d30d")
        inspection = self.run_cli("inspect", REAL)
        self.assertIn("Discharge, cubic feet per second (Mean)", inspection)
        self.assertIn('"A": 30, "P": 1', inspection)
        self.run_cli("export", REAL, self.archive)
        with ZipFile(self.archive) as archive:
            long = list(csv.DictReader(io.StringIO(archive.read("observations.csv").decode())))
        self.assertEqual(len(long), 31)
        source = REAL.read_text().splitlines()
        for obs in long:
            cells = source[int(obs["source_line"]) - 1].split("\t")
            self.assertEqual(cells[:3], [obs[k] for k in ("agency_cd", "site_no", "datetime")])
            self.assertEqual(cells[int(obs["value_position"]) - 1], obs["value_raw"])
            self.assertEqual(cells[int(obs["qualifier_position"]) - 1], obs["qualifier_raw"])
        self.assertEqual(long[-1]["qualifier_raw"], "P")
        self.run_cli("verify", self.archive)
        output = self.base / "copy.rdb"
        self.run_cli("restore", self.archive, output)
        self.assertEqual(output.read_bytes(), REAL.read_bytes())

    def test_repeated_codes_and_nonadjacent_qualifiers(self):
        observed = list(csv.DictReader(io.StringIO(self.run_cli("csv", EDGE))))
        self.assertEqual(len(observed), 9)
        self.assertEqual([(r["descriptor"], r["value_raw"], r["qualifier_raw"], r["qualifier_position"])
                          for r in observed[:3]], [("03", "010.00", "A,e", "9"),
                                                   ("07", "9.8", "P", "7"), ("08", "2.440", "", "")])
        self.assertEqual(observed[2]["qualifier_status"], "no-column")
        self.assertEqual((observed[3]["value_raw"], observed[3]["qualifier_status"]), ("Ice", "blank"))
        self.assertEqual((observed[4]["value_status"], observed[4]["qualifier_raw"]), ("blank", "A"))
        self.run_cli("export", EDGE, self.archive)
        with ZipFile(self.archive) as arc:
            context = list(csv.DictReader(io.StringIO(arc.read("context.csv").decode())))
        self.assertEqual(context[0]["note"], '"A,B"')
        target = self.base / "restored.rdb"
        self.run_cli("restore", self.archive, target)
        self.assertEqual(target.read_bytes(), EDGE.read_bytes())

    def test_crlf_bom_and_missing_final_newline(self):
        raw = b"\xef\xbb\xbf" + REAL.read_bytes().replace(b"\n", b"\r\n").rstrip(b"\r\n")
        self.round_trip(raw)

    def round_trip(self, raw):
        source, restored = self.base / "in", self.base / "out"
        source.write_bytes(raw)
        self.run_cli("export", source, self.archive)
        self.run_cli("restore", self.archive, restored)
        self.assertEqual(raw, restored.read_bytes())

    def test_instantaneous_layout_retains_timezone_and_statistic_absence(self):
        raw = (b"site_no\tagency_cd\ttz_cd\tdatetime\t12_00060_cd\t12_00060\n"
               b"15s\t5s\t6s\t20d\t10s\t14n\n"
               b"001\tXX\tEDT\t2021-11-07 01:30\tP\t   \n"
               b"# after one observation\n"
               b"001\tXX\tEST\t2021-11-07 01:30\tA\t1.00\n")
        self.round_trip(raw)
        records = list(csv.DictReader(io.StringIO(self.run_cli("csv", self.base / "in"))))
        self.assertEqual([(r["tz_cd"], r["statistic"], r["value_raw"]) for r in records],
                         [("EDT", "", "   "), ("EST", "", "1.00")])

    def test_long_ordinary_value_and_qualifier_cells(self):
        columns = "agency_cd\tsite_no\tdatetime\t11_00060\t11_00060_cd\tnote\n"
        types = "5s\t15s\t20d\t200000s\t200000s\t200000s\n"
        for length in [131071, 131072, 131073, 140000]:
            with self.subTest(length=length):
                self.archive = self.base / f"archive-{length}.zip"
                long_value = "界" * length
                row = "\t".join(["USGS", "01", "2026-01-01", long_value, long_value, long_value])
                raw = (columns + types + row).encode()
                self.round_trip(raw)
                self.run_cli("verify", self.archive)
                self.archive.unlink()
                (self.base / "out").unlink()

    def test_empty_table(self):
        self.round_trip(REAL.read_bytes().split(b"USGS\t")[0])

    def test_malformed_input_leaves_no_output(self):
        data = REAL.read_bytes()
        header = next(line for line in data.splitlines() if line.startswith(b"agency_cd\t"))
        bad = [data.replace(b"14n\t10s", b"invalid\t10s"),
               data.replace(b"\t365\tP", b"\t365"),
               data.replace(b"_00003_cd\n", b"_00002_cd\n"),
               data.replace(b"site_no\t", b"agency_cd\t"),
               data + header + b"\n", data.replace(b"\t191\tA", b"\xff\t191\tA")]
        source = self.base / "bad"
        for case in bad:
            with self.subTest(case=case[-30:]):
                source.write_bytes(case)
                self.run_cli("export", source, self.archive, ok=False)
                self.assertFalse(self.archive.exists())

    def test_preserves_existing_destinations(self):
        self.archive.write_bytes(b"keep")
        self.run_cli("export", EDGE, self.archive, ok=False)
        self.assertEqual(self.archive.read_bytes(), b"keep")
        self.archive.unlink()
        self.run_cli("export", EDGE, self.archive)
        out = self.base / "keep.rdb"
        out.write_bytes(b"keep")
        self.run_cli("restore", self.archive, out, ok=False)
        self.assertEqual(out.read_bytes(), b"keep")
        self.assertFalse(list(self.base.glob(".gage-*")))

    def test_corrupt_archive_diagnostics(self):
        self.run_cli("export", EDGE, self.archive)
        with ZipFile(self.archive) as arc:
            originals = {name:arc.read(name) for name in arc.namelist()}
        changed = originals["observations.csv"].replace(b"010.00", b"010.01")
        bad = [("observations.csv", changed),
               ("observations.csv", originals["observations.csv"].replace(b"03,00060", b"99,00060")),
               ("observations.csv", b"broken"),
               ("context.csv", originals["context.csv"].replace(b"backup only", b"other")),
               ("manifest.json", b"{}"),
               ("manifest.json", json.dumps({"format": "gage-columns/1","bom": True, "layout":[{}]}).encode())]
        for member, payload in bad:
            with self.subTest(member=member, payload=payload[-20:]):
                path = self.base / "broken.zip"
                with ZipFile(path, "w") as arc:
                    for name, data in originals.items():
                        arc.writestr(name, payload if name == member else data)
                out = self.base / "out"
                self.run_cli("restore", path, out, ok=False)
                self.assertFalse(out.exists())
        self.archive.write_bytes(b"not a zip")
        self.run_cli("verify", self.archive, ok=False)


if __name__ == "__main__":
    unittest.main()
