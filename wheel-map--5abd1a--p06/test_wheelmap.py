import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from examples.make_wheels import examples, make
from wheelmap import audit, scheme_paths


class WheelMapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.layout = scheme_paths("3.12", False)

    def test_clean_collision_and_drift_cli(self):
        a, b, c = examples(self.directory)
        for inputs, expected in (([a], 0), ([a, b, c], 1)):
            proc = subprocess.run([sys.executable, "wheelmap.py", "--python", "3.12", "--format", "json",
                                   "--inventory", *inputs], capture_output=True, check=False)
            self.assertEqual(proc.returncode, expected, proc.stderr)
            report = json.loads(proc.stdout)
            if len(inputs) == 1:
                self.assertEqual(len(report["inventory"]), 5)
                self.assertEqual(report["wheels"][0]["verified"], 4)
            else:
                self.assertEqual([c["kind"] for c in report["conflicts"]], ["shared-identical", "different-content"])
                self.assertEqual(report["wheels"][-1]["issues"][0]["code"], "hash-mismatch")

    def test_corrupt_wheel_does_not_hide_valid_sibling(self):
        a, _, _ = examples(self.directory)
        broken = self.directory / "broken.whl"
        broken.write_text("invalid ZIP")
        report = audit([a, broken], self.layout)
        self.assertFalse(report["ok"])
        self.assertTrue(report["wheels"][0]["ok"])
        self.assertIn("zip", report["wheels"][1]["issues"][0]["detail"].lower())

    def test_root_and_spread_schemes_and_quoted_csv(self):
        a = make(self.directory, "maps", {"å,1.txt": b"x", "maps-1.0.data/scripts/ac": b"abc"}, pure=False)
        b = make(self.directory, "charts", {"å,1.txt": b"y", "charts-1.0.data/data/bin/ac": b"xyz"})
        report = audit([a, b], self.layout)
        self.assertTrue(all(w["ok"] for w in report["wheels"]))
        self.assertEqual([x["destination"] for x in report["conflicts"]], ["bin/ac", "lib/python3.12/site-packages/å,1.txt"])
        split = audit([a, b], scheme_paths("3.12", True))
        self.assertEqual([x["destination"] for x in split["conflicts"]], ["bin/ac"])

    def test_record_coverage_legacy_signature_and_self_row(self):
        def change(files, record):
            files[record] += b"missing.txt,sha256=AAAA,0\na.txt,sha256=BBBB,0\n"
            files["extra.txt"] = b"extra"
            files[record + ".jws"] = b"inert"
            files[record] = files[record].replace((record + ",,\n").encode(), b"")
        a = make(self.directory, "sample", {"a.txt": b"abc"}, alter=change)
        report = audit([a], self.layout)
        self.assertEqual({i["code"] for i in report["wheels"][0]["issues"]},
                         {"duplicate-record", "unlisted-member", "missing-member", "self-record"})

    def test_valid_sha512_and_invalid_spread(self):
        good = make(self.directory, "sample", {"a.txt": b"abc"}, algorithm="sha512")
        self.assertTrue(audit([good], self.layout)["ok"])
        bad = make(self.directory, "other", {"other-1.0.data/unmapped/a": b"x"})
        issue = audit([bad], self.layout)["wheels"][0]["issues"][0]
        self.assertEqual(issue["member"], "other-1.0.data/unmapped/a")

    def test_generated_launcher_names_and_raw_script_share_the_prefix(self):
        a = make(self.directory, "atlas", {"atlas-1.0.dist-info/entry_points.txt":
                 b"[console_scripts]\nPlot = atlas:run\n[plugins]\nignore = atlas:test\n"})
        b = make(self.directory, "beacon", {"beacon-1.0.dist-info/entry_points.txt":
                 b"[gui_scripts]\nPlot = beacon:draw\nplot = beacon:view\n"})
        c = make(self.directory, "cue", {"cue-1.0.data/scripts/Plot": b"sample text"})
        report = audit([a, b, c], self.layout, True)
        self.assertEqual(len(report["conflicts"]), 1)
        clash = report["conflicts"][0]
        self.assertEqual((clash["kind"], clash["destination"]), ("launcher-overlap", "bin/Plot"))
        self.assertEqual(len(clash["owners"]), 3)
        self.assertEqual({o.get("target") for o in clash["owners"]}, {"atlas:run", "beacon:draw", None})
        self.assertFalse(any(r["destination"] == "bin/ignore" for r in report["inventory"]))

    def test_broken_entry_points_preserve_payload_report(self):
        a = make(self.directory, "atlas", {"atlas-1.0.dist-info/entry_points.txt": b"junk", "info": b"abc"})
        report = audit([a], self.layout, True)
        self.assertEqual(report["wheels"][0]["issues"][0]["code"], "entry-points")
        self.assertTrue(any(row["member"] == "info" for row in report["inventory"]))

    def test_file_directory_conflict_across_schemes(self):
        station = make(self.directory, "station", {"survey": b"first", "survey2/leaf": b"ok"})
        helper = make(self.directory, "helper", {"helper-1.0.data/purelib/survey/convert.py": b"second",
                                               "survey2/other": b"ok"})
        report = audit([station, helper], self.layout)
        self.assertFalse(report["ok"])
        self.assertEqual(len(report["conflicts"]), 1)
        clash = report["conflicts"][0]
        self.assertEqual((clash["kind"], clash["destination"]), ("file-directory", "lib/python3.12/site-packages/survey"))
        self.assertEqual({o["wheel"] for o in clash["owners"]}, {str(station), str(helper)})
        both = make(self.directory, "both", {"x": b"file", "both-1.0.data/purelib/x/y": b"another"})
        self.assertEqual(audit([both], self.layout)["conflicts"][0]["kind"], "file-directory")

    def test_same_wheel_can_claim_one_target_twice(self):
        a = make(self.directory, "atlas", {"a": b"x", "atlas-1.0.data/platlib/a": b"y"})
        self.assertEqual(len(audit([a], self.layout)["conflicts"]), 1)


if __name__ == "__main__":
    unittest.main()
