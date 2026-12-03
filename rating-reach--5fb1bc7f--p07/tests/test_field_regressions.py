import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FieldRegressions(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.directory = Path(workspace.name)
        shutil.copytree(ROOT/"examples/bench", self.directory, dirs_exist_ok=True)
        self.output = self.directory / "ledger.json"
        self.manifest = self.directory / "periods.json"
        self.visits = self.directory / "visits.csv"

    def run_cli(self):
        return subprocess.run([sys.executable, "-B", ROOT/"rating_reach.py", "run",
                               self.manifest, self.visits, self.output], text=True, capture_output=True)

    def test_axis_declarations(self):
        f = self.directory / "base.rdb"
        source = f.read_text()
        hx = '# //RATING_INDEP PARAMETER="Gage height (ft)"'
        qy = '# //RATING_DEP PARAMETER="Discharge (ft^3/s)"'
        self.assertEqual(self.run_cli().returncode, 0)
        good = self.output.read_bytes()
        cases = {
            "swapped": source.replace(hx, hx.replace("Gage height (ft)", "Discharge (ft^3/s)"))
                             .replace(qy, qy.replace("Discharge (ft^3/s)", "Gage height (ft)")),
            "missing": source.replace(hx, '# //COMMENT PARAMETER="Gage height (ft)"'),
            "conflicting": source.replace(hx, hx+'\n# //RATING_INDEP PARAMETER="Velocity (ft/s)"'),
            "same_line_conflict": source.replace(qy, qy+' PARAMETER="Velocity (ft/s)"'),
        }
        for name, content in cases.items():
            with self.subTest(name=name):
                f.write_text(content)
                p = self.run_cli()
                self.assertEqual(p.returncode, 2, p.stdout)
                self.assertEqual(self.output.read_bytes(), good)

    def test_utc_overflow_is_row_failure(self):
        self.assertEqual(self.run_cli().returncode, 0)
        reference = json.loads(self.output.read_bytes())["rows"]
        with self.visits.open() as f:
            rows = list(csv.reader(f))
        for time in ["0001-01-01T00:00:00+01:00", "9999-12-31T23:59:59-01:00"]:
            with self.subTest(time=time):
                rows[1][2] = time
                with self.visits.open("w",newline="") as f:
                    csv.writer(f).writerows(rows)
                p = self.run_cli()
                self.assertEqual(p.returncode, 0, p.stderr)
                actual = json.loads(self.output.read_bytes())["rows"]
                self.assertEqual(actual[0]["reason"], "INVALID_TIME")
                self.assertEqual(actual[1:], reference[1:])

    def test_utc_overflow_in_manifest_is_batch_failure(self):
        self.assertEqual(self.run_cli().returncode, 0)
        reference = self.output.read_bytes()
        cfg = json.loads(self.manifest.read_bytes())
        cfg["periods"][0]["start"] = "0001-01-01T00:00:00+01:00"
        self.manifest.write_text(json.dumps(cfg))
        self.assertEqual(self.run_cli().returncode, 2)
        self.assertEqual(self.output.read_bytes(), reference)
