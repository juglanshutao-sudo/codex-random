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
from station_io import InputError, instant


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

    def test_invalid_rows_cannot_establish_classification_coverage(self):
        src = self.temp / "marsh"
        src.mkdir()
        shutil.copy(ROOT / "examples/wetland/settings.json", src)
        (src / "deployments.csv").write_text(
            "deploymentID,locationID,deploymentStart,deploymentEnd\n"
            "A,marsh,2025-03-01T00:00:00Z,2025-03-02T00:00:00Z\n")
        (src / "outages.csv").write_text(
            "deploymentID,start,end,reason\nA,2025-03-01T03:00:00Z,2025-03-01T04:00:00Z,battery\n")
        obs = src / "observations.csv"
        header = "observationID,deploymentID,eventStart,eventEnd,observationType,observationLevel,scientificName\n"
        def row(ident, time, level):
            return f"{ident},A,{time},{time},animal,{level},Vulpes vulpes\n"
        media = row("m", "2025-03-01T02:00:00Z", "media")
        after = row("end", "2025-03-02T05:00:00Z", "event")
        off = row("off", "2025-03-01T03:00:00Z", "event")
        valid = row("ok", "2025-03-01T05:00:00Z", "event")
        for i, (records, outcome, errors) in enumerate([
                ("", "0", []), (media, "NA", []),
                (media + after, "NA", ["outside_deployment"]),
                (media + off, "NA", ["during_outage"]),
                (off, "NA", ["during_outage"]), (media + valid, "1", [])]):
            with self.subTest(records=records):
                obs.write_text(header + records)
                target = self.temp / str(i)
                build(src, target)
                self.assertEqual(csv_rows(target/"history.csv")[0]["O1"], outcome)
                self.assertEqual([r["disposition"] for r in csv_rows(target/"exceptions.csv")], errors)
                if outcome == "NA":
                    self.assertEqual(float(csv_rows(target/"station_days.csv")[0]["O1"]), 0)

    def test_staggered_camtrapr_published_three_station_matrices(self):
        cells = self.run_example("camtrapr-staggered")
        for site, history, last, start in [
                ("StationA", "0100100", 0.5, "2009-04-01"),
                ("StationB", "0101000", 1.5, "2009-04-02"),
                ("StationC", "0010000", 1.5, "2009-04-03")]:
            station = [c for c in cells if c["locationID"] == site]
            self.assertEqual([c["detection"] for c in station], list(history))
            self.assertEqual([c["station_days"] for c in station], [6.5,7,7,7,7,7,last])
            self.assertEqual(station[0]["start_utc"], start + "T16:00:00Z")

    def test_anchor_map_rejects_missing_extra_or_ambiguous_stations(self):
        for change in [{"station_starts": {"bogus": "2009-04-01T00:00:00Z"}},
                       {"survey_start": "2009-04-01T00:00:00Z"}]:
            with self.subTest(change=change), self.assertRaises(InputError):
                self.run_example("camtrapr-staggered", **change)

    def test_offset_minutes_checked_in_both_anchor_modes(self):
        for example, key in [("camtrapr", "survey_start"), ("camtrapr-staggered", "station_starts")]:
            src = ROOT / "examples" / example
            cfg = json.loads((src / "settings.json").read_text())
            bad = "2009-04-02T00:00:00+07:60"
            if key == "station_starts":
                cfg[key]["StationA"] = bad
            else:
                cfg[key] = bad
            settings = self.temp / (example + ".json")
            settings.write_text(json.dumps(cfg))
            with self.subTest(key=key), self.assertRaisesRegex(InputError, "UTC offset"):
                build(src, self.temp / example, settings)

    def test_offset_minutes_checked_in_each_input_table(self):
        for table in ["deployments", "observations", "outages"]:
            src = self.temp / table
            shutil.copytree(ROOT / "examples/wetland", src)
            path = src / (table + ".csv")
            path.write_text(path.read_text().replace("Z,", "+00:60,", 1))
            with self.subTest(table=table):
                with self.assertRaisesRegex(InputError, table + r"\.csv:2.*UTC offset"):
                    build(src, src / "results")
                self.assertFalse((src / "results").exists())

    def test_valid_fractional_hour_offsets(self):
        utc = instant("2025-03-01T00:00:00Z", "UTC")
        for clock in ("05:30:00+05:30", "05:45:00+05:45"):
            self.assertEqual(instant("2025-03-01T" + clock, "offset"), utc)
        self.assertEqual(instant("2025-02-28T20:30:00-03:30", "offset"), utc)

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
