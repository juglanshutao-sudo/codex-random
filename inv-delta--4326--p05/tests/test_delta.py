import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from examples.make_fixtures import encode
from inventory import InputError, read_inventory
from inv_delta import compare


class DeltaTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)

    def inv(self, name, rows, project="Demo"):
        path = self.directory / name
        path.write_bytes(encode(project, "1.0", rows))
        return path

    def cli(self, *args):
        result = subprocess.run([sys.executable, str(ROOT / "inv_delta.py"),
                                 *map(str, args), "--format", "json"],
                                capture_output=True, text=True)
        return result.returncode, json.loads(result.stdout)

    def test_release_flow_and_saved_json(self):
        old, new = ROOT / "examples/old.inv", ROOT / "examples/new.inv"
        exit_code, report = self.cli(old, new, "--watch", ROOT / "examples/watch.tsv")
        self.assertEqual(exit_code, 1)
        self.assertEqual(report["counts"], dict(removed=1, moved=1, added=0,
                                                absent=0, unchanged=2))
        removed = next(x for x in report["results"] if x["status"] == "removed")
        self.assertEqual(removed["same_uri_additions"], ["harbor.read"])
        self.assertEqual([w["line"] for w in removed["watches"]], [2, 3])
        self.assertEqual(self.cli(old, new, "--watch", ROOT / "examples/watch-repaired.tsv")[0], 0)
        self.assertEqual(self.cli(old, new, "--watch", ROOT / "examples/watch-repaired.tsv",
                                  "--fail-on", "loss-or-move")[0], 1)

    def test_complete_diff_and_stable_order(self):
        old, new = ROOT / "examples/old.inv", ROOT / "examples/new.inv"
        code, report = self.cli(old, new)
        self.assertEqual((code, report["counts"]), (1, {"removed": 2, "moved": 1,
                         "added": 2, "unchanged": 3, "absent": 0}))
        self.assertEqual(len(report["results"]), 5)
        self.assertEqual(self.cli(old, new, "--fail-on", "never")[0], 0)
        self.assertEqual(self.cli(old, old)[1]["results"], [])

    def test_empty_uri_is_an_existing_target(self):
        old = self.inv("old", ["root std:doc -1  Front Page"])
        self.assertEqual(read_inventory(old).entries[("std:doc", "root")], "")
        self.assertEqual(self.cli(old, old)[1]["counts"]["unchanged"], 1)

    def test_names_types_and_shorthands(self):
        path = self.inv("old", ["a b rst:directive:option -1 options.html#$ A B"])
        self.assertEqual(read_inventory(path).entries,
                         {("rst:directive:option", "a b"): "options.html#a b"})

    def test_numeric_words_in_a_valid_label(self):
        row = "calibration phase 2 notes std:label -1 calibration.html#phase-2 Calibration notes"
        path = self.inv("phase", [row])
        code, report = self.cli(path, path)
        self.assertEqual((code, report["counts"]["unchanged"]), (0, 1))
        self.assertIn(("std:label", "calibration phase 2 notes"), read_inventory(path).entries)

    def test_only_same_type_additions_are_rename_hints(self):
        old = read_inventory(self.inv("old", ["one py:class 1 ref#same -"]))
        new = read_inventory(self.inv("new", ["two py:function 1 ref#same -",
                                               "three py:class 1 ref#same -",
                                               "four py:class 1 ref#same -"]))
        loss = next(r for r in compare(old, new)["results"] if r["status"] == "removed")
        self.assertEqual(loss["same_uri_additions"], ["four", "three"])
        self.assertTrue(loss["blocking"])

    def test_sarif_links_to_watch_and_consumers(self):
        result = subprocess.run([sys.executable, str(ROOT / "inv_delta.py"), "examples/old.inv",
                                 "examples/new.inv", "--watch", "examples/watch.tsv",
                                 "--format", "sarif"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        run = json.loads(result.stdout)["runs"][0]
        self.assertEqual(run["properties"]["blockers"], 1)
        loss = next(row for row in run["results"] if row["level"] == "error")
        self.assertEqual(loss["ruleId"], "inventory/removed")
        self.assertEqual([loc["physicalLocation"]["region"]["startLine"]
                          for loc in loss["locations"]], [2, 3])
        self.assertEqual(loss["relatedLocations"][0]["physicalLocation"],
                         {"artifactLocation": {"uri": "docs/quickstart.rst"},
                          "region": {"startLine": 24}})

    def test_missing_in_both_and_empty_watch(self):
        path = self.inv("i", [])
        watch = self.directory / "watch"
        watch.write_text("std:label\tnever seen\n")
        code, report = self.cli(path, path, "--watch", watch)
        self.assertEqual((code, report["counts"]["absent"]), (1, 1))
        for content in ("", "  # only a comment\n", "std:label missing-tab\n"):
            watch.write_text(content)
            self.assertEqual(self.cli(path, path, "--watch", watch)[0], 2)

    def test_corrupt_inputs_produce_no_partial_diff(self):
        path = self.inv("old", [])
        data = path.read_bytes()
        for corrupt in [b"", data.replace(b"version 2", b"version 1"),
                        data[:-1], data + b"extra", b"bad\n" * 4 + b"\xff"]:
            with self.subTest(data=corrupt):
                path.write_bytes(corrupt)
                code, report = self.cli(path, path)
                self.assertEqual(code, 2)
                self.assertIn("error", report)

    def test_reject_malformed_row_and_conflicting_duplicate(self):
        for rows in [["garbled"], ["x noType 1 uri -"],
                     ["x py:class 1 a -", "x py:class 1 b -"]]:
            path = self.inv("inv", rows)
            with self.assertRaisesRegex(InputError, "row"):
                read_inventory(path)

    def test_project_confirmation_and_missing_file(self):
        old = self.inv("old", [])
        new = self.inv("new", [], "Other")
        self.assertEqual(self.cli(old, new)[0], 2)
        self.assertEqual(self.cli(old, new, "--allow-project-change")[0], 0)
        self.assertEqual(self.cli(self.directory / "absent", old)[0], 2)


if __name__ == "__main__":
    unittest.main()
