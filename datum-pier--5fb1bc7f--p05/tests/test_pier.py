import copy
import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pier


class PierTest(unittest.TestCase):
    def payload(self, source="sheet"):
        return pier.read_case(ROOT / "examples" / (source + ".json"))

    def test_published_table_and_all_marks(self):
        report = pier.audit(self.payload())
        marks = report["marks"]
        self.assertEqual(len(marks), 11)
        self.assertEqual([m["inferred_rise_m"] for m in marks[:2]], ["1.594", "1.595"])
        self.assertEqual([m["residual_m"] for m in marks[:2]], ["-0.001", "0.000"])
        self.assertEqual(marks[0]["rounding_bound_m"], "0.0015")
        self.assertEqual(sum(m["status"] == "exact" for m in marks), 6)
        first, second = report["observations"]
        self.assertEqual(first["output_m"], "0.405")
        self.assertEqual(len(first["direct_checks"]), 11)
        self.assertEqual((second["output_m"], second["direct_checks"]), ("-0.082", []))

    def test_native_mdapi_excludes_ranges_and_time_intervals(self):
        result = pier.audit(self.payload("mdapi"))
        levels = result["reference"]["elevations_m"]
        self.assertTrue({"HWI", "GT", "LAT"}.isdisjoint(levels))
        self.assertEqual(result["observations"][0]["output_m"], "0.406")
        self.assertEqual(result["marks"][0]["rounding_bound_m"], "0.002")
        legs = result["observations"][0]["path"]
        self.assertEqual([(leg["start"], leg["end"], leg["add_m"]) for leg in legs],
                         [("MLLW", "STND", "1.822"), ("STND", "MHW", "-3.416")])

    def test_all_available_pairs_roundtrip_and_signed_path(self):
        for source in ("sheet", "mdapi"):
            payload = self.payload(source)
            base = payload["case"]["observations"][0]
            names = pier.audit(payload)["reference"]["elevations_m"]
            for a in names:
                for b in names:
                    row = dict(base, height="-0.12345678")
                    row.update({"from": a, "to": b})
                    payload["case"]["observations"] = [row]
                    forward = pier.audit(payload)["observations"][0]
                    computed = sum((Decimal(leg["add_m"]) for leg in forward["path"]), Decimal(row["height"]))
                    self.assertEqual(computed, Decimal(forward["output_m"]))
                    row.update({"from": b, "to": a, "height": forward["output_m"]})
                    back = pier.audit(payload)["observations"][0]
                    self.assertEqual(Decimal(back["output_m"]), Decimal("-0.12345678"))

    def test_observation_scope_and_values(self):
        payload = self.payload()
        base = payload["case"]["observations"][0]
        edits = [{"station": "9410230"}, {"epoch": "1960-1978"}, {"unit": "ft"},
                 {"height": "NaN"}, {"height": "10e4"}, {"to": "NGVD29"}, {"to": "GT"}]
        payload["case"]["observations"] = [dict(base, id=str(i), **edit) for i, edit in enumerate(edits)] + [base]
        result = pier.audit(payload)
        self.assertEqual(result["status"], "rejected")
        for row in result["observations"][:-1]:
            self.assertEqual(row["status"], "rejected")
            self.assertNotIn("output_m", row)
        self.assertEqual(result["observations"][-1]["status"], "converted")

    def mark_edit(self, payload, field, value):
        reader = csv.DictReader(io.StringIO(pier.unpack(payload, "marks").decode()))
        rows = list(reader)
        rows[0][field] = value
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=reader.fieldnames)
        writer.writeheader()
        writer.writerows(rows)
        payload["marks"] = pier.content(out.getvalue().encode())

    def test_bad_mark_blocks_entire_case(self):
        for field, value in [("station", "9410230"), ("epoch", "1960-1978"), ("unit", "ft"),
                             ("height_b", "2.398"), ("height_a", "3.9721"), ("height_a", "Infinity")]:
            payload = self.payload()
            self.mark_edit(payload, field, value)
            result = pier.audit(payload)
            self.assertEqual(result["marks"][0]["status"], "rejected")
            self.assertTrue(all("output_m" not in o for o in result["observations"]))
            if value == "2.398":
                self.assertEqual(result["marks"][0]["residual_m"], "-0.021")

    def test_inclusive_rounding_edge_then_first_grid_point_outside(self):
        for value, status in [("2.376", "within_rounding"), ("2.375", "rejected")]:
            payload = self.payload("mdapi")
            self.mark_edit(payload, "height_b", value)
            first = pier.audit(payload)["marks"][0]
            self.assertEqual(first["status"], status)

    def test_absent_navd88_and_no_silent_default_for_units_epoch_or_station(self):
        original = self.payload("mdapi")
        for change in ("navd", "units", "epoch", "self", "missing_units", "sentinel"):
            payload = copy.deepcopy(original)
            data = json.loads(pier.unpack(payload, "reference"))
            if change == "navd":
                data["datums"] = [d for d in data["datums"] if d["name"] != "NAVD88"]
            elif change == "sentinel":
                next(d for d in data["datums"] if d["name"] == "NAVD88")["value"] = -99999.0
            elif change == "units":
                data["units"] = "feet"
            elif change == "missing_units":
                del data["units"]
            elif change == "epoch":
                del data["epoch"]
            else:
                data["self"] = data["self"].replace("9414290", "9410230")
            payload["reference"] = pier.content(json.dumps(data).encode())
            if change in ("navd", "sentinel"):
                rows = pier.audit(payload)["observations"]
                self.assertEqual([r["status"] for r in rows], ["converted", "rejected"])
            else:
                with self.assertRaises(pier.Invalid):
                    pier.audit(payload)

    def test_saved_report_reopens_without_input_files_and_detects_changes(self):
        p = self.payload()
        report = pier.make_report(p)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "案件.json"
            pier.save_report(path, report)
            self.assertEqual(pier.reopen(path), report)
            with self.assertRaises(FileExistsError):
                pier.save_report(path, report)
            for area in ("payload", "result"):
                edited = copy.deepcopy(report)
                edited[area]["changed"] = True
                path.write_text(json.dumps(edited))
                with self.assertRaises(pier.Invalid):
                    pier.reopen(path)

    def test_same_station_source_links_and_real_hourly_observation(self):
        for kind, key in [("sheet", "reference"), ("sheet", "marks"), ("mdapi", "reference")]:
            payload = self.payload(kind)
            spec = payload["case"][key]
            spec["source"] = spec["source"].replace("9414290", "9410000")
            with self.assertRaises(pier.Invalid):
                pier.audit(payload)
        payload = self.payload("mdapi")
        spec = payload["case"]["reference"]
        spec["source"] = spec["source"].replace("metric", "english")
        with self.assertRaises(pier.Invalid):
            pier.audit(payload)
        payload = self.payload("observed")
        raw = json.loads((ROOT / "examples/sources/9414290-hourly-20000101.json").read_text())
        obs = payload["case"]["observations"][0]
        self.assertEqual((obs["station"], obs["height"]), (raw["metadata"]["id"], raw["data"][0]["v"]))
        self.assertIn(raw["data"][0]["t"], obs["id"])
        self.assertEqual(pier.audit(payload)["observations"][0]["output_m"], "-1.077")

    def test_cli_exit_codes_and_non_overwrite(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", str(ROOT / "pier.py"), *args],
                                  capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "report.json"
            case = ROOT / "examples/sheet.json"
            self.assertEqual(run("audit", case, "--save", dest).returncode, 0)
            self.assertEqual(run("reopen", dest).returncode, 0)
            before = dest.read_bytes()
            self.assertEqual(run("audit", case, "--save", dest).returncode, 1)
            self.assertEqual(dest.read_bytes(), before)
            bad = json.loads(case.read_text())
            for label in ("marks", "reference"):
                bad[label]["file"] = str(case.parent / bad[label]["file"])
            bad["observations"][0]["station"] = "9410000"
            rejected = Path(folder) / "rejected.json"
            Path(folder, "bad.json").write_text(json.dumps(bad))
            self.assertEqual(run("audit", Path(folder, "bad.json"), "--save", rejected).returncode, 2)
            self.assertEqual(run("reopen", rejected).returncode, 2)


if __name__ == "__main__":
    unittest.main()
