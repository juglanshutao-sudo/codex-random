import contextlib
import csv
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from station import build, explain
from station_io import InputError


def csv_rows(path):
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


class SurveyChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.result = self.temp / "results"

    def run_example(self, name, **overrides):
        source = ROOT / "examples" / name
        settings = json.loads((source / "settings.json").read_text())
        cfg = self.temp / "config.json"
        cfg.write_text(json.dumps(settings | overrides))
        build(source, self.result, cfg)
        return [json.loads(line) for line in (self.result / "cells.jsonl").read_text().splitlines()]

    def test_overlap_fault_clock_and_day_boundary(self):
        cells = self.run_example("wetland")
        reed = [c for c in cells if c["locationID"] == "reed"]
        self.assertEqual([c["detection"] for c in reed], ["1", "1", "NA"])
        self.assertEqual([c["station_microseconds"] // 3_600_000_000 for c in reed], [22, 24, 0])
        self.assertEqual([c["device_microseconds"] // 3_600_000_000 for c in reed], [30, 24, 0])
        self.assertEqual({r["observationID"]: r["disposition"] for r in csv_rows(self.result/"exceptions.csv")},
                         {"offline":"during_outage","end":"outside_deployment","clock":"timestamp_issue","orphan":"unknown_deployment"})
        self.assertEqual([r["observationID"] for r in reed[1]["observations"]], ["midnight"])

    def test_full_policy_keeps_auditable_detection(self):
        cells = self.run_example("wetland", partial="full")
        first = next(c for c in cells if c["locationID"]=="reed" and c["occasion"]==1)
        self.assertEqual((first["detection"], first["reason"]), ("NA", "partial_excluded"))
        self.assertIn("pair", [r["observationID"] for r in first["observations"] if r["disposition"] == "detected"])
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            explain(self.result, "reed", 1)
        self.assertEqual(json.loads(stdout.getvalue()), first)

    def test_published_camtrapr_matrix(self):
        cells = self.run_example("camtrapr")
        self.assertEqual([c["detection"] for c in cells], list("0100100"))
        self.assertEqual([c["station_days"] for c in cells], [6.5, 7, 7, 7, 7, 7, 0.5])

    def test_mica_raw_standard_example(self):
        cells = self.run_example("mica")
        rows = csv_rows(self.result/"observations-audit.csv")
        self.assertEqual((len(rows), len(cells)), (549, 12))
        location = [c for c in cells if c["locationID"] == "e254a13c"]
        self.assertEqual([c["detection"] for c in location], list("110"))
        self.assertEqual(location[0]["station_microseconds"], 68_543_000_000)
        self.assertEqual([r["observationID"] for r in location[0]["observations"] if r["disposition"]=="detected"], ["705e6036"])
        self.assertEqual(set(c["detection"] for c in cells if c["locationID"]!="e254a13c"), {"NA"})

    def test_bad_input_preserves_existing_publication(self):
        self.run_example("wetland")
        original = {p.name:p.read_bytes() for p in self.result.iterdir()}
        source = self.temp / "input"
        shutil.copytree(ROOT/"examples"/"wetland", source)
        with (source/"outages.csv").open("a") as handle:
            handle.write("X,2025-03-01T08:00:00Z,2025-03-01T14:00:00Z,test\n")
        with self.assertRaisesRegex(InputError, "outages.csv:4"):
            build(source, self.result)
        self.assertEqual(original, {p.name:p.read_bytes() for p in self.result.iterdir()})

    def test_unusable_level_is_missing_effort(self):
        cells = self.run_example("wetland", level="media")
        self.assertTrue(all(c["detection"]=="NA" and c["station_microseconds"]==0 for c in cells))

    def test_cross_window_event_uses_start_once(self):
        source = self.temp/"src"
        shutil.copytree(ROOT/"examples"/"wetland", source)
        with (source/"observations.csv").open("a") as f:
            f.write("cross,A,e08,2025-03-01T23:59:59Z,2025-03-02T00:00:01Z,animal,event,Vulpes vulpes\n")
        build(source,self.result)
        row, = [r for r in csv_rows(self.result/"observations-audit.csv") if r["observationID"]=="cross"]
        self.assertEqual((row["occasion"],row["disposition"]),("1","detected"))


if __name__ == "__main__":
    unittest.main()
