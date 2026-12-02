"""Run from any directory using python3 -B tests/check.py."""
import difflib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
import hunk_lamp as lamp

SAMPLE = PROJECT / "sample"
ONE = "--- a/x\n+++ b/x\n@@ -1 +1 @@\n-old\n+new\n"


def run_cli(*args):
    return subprocess.run([sys.executable, "-B", str(PROJECT / "hunk_lamp.py"), *map(str, args)],
                          text=True, capture_output=True, check=False)


def inspect(patch, trace="", root=None, strip="auto"):
    files, skipped = lamp.parse_patch(patch.splitlines(), strip)
    return lamp.report(files, skipped, lamp.parse_lcov(trace.splitlines(), root))


def flattened(result):
    return [(f["new_path"], row["line"], row["state"], row["hits"])
            for f in result["files"] for h in f["hunks"] for row in h["lines"]]


class Evidence(unittest.TestCase):
    def test_reopen_cli_export_against_hand_read_sources(self):
        process = run_cli(SAMPLE / "change.patch", SAMPLE / "run.info", "--format", "json")
        self.assertEqual(process.returncode, 0, process.stderr)
        with tempfile.TemporaryDirectory() as temp:
            export = Path(temp) / "review.json"
            export.write_text(process.stdout)
            data = json.loads(export.read_text())
        expected = [
            ("severity.py", 5, "uninstrumented", None),
            ("severity.py", 6, "covered", 1),
            ("severity.py", 7, "uncovered", 0),
            ("severity.py", 8, "covered", 1),
            ("severity.py", 16, "covered", 1),
            ("retry_window.py", 1, "absent", None),
            ("retry_window.py", 2, "absent", None),
        ]
        self.assertEqual(flattened(data), expected)
        self.assertEqual(data["summary"]["coverage_percent"], 75.0)
        for file in data["files"]:
            source = (SAMPLE / "after" / file["new_path"]).read_text().splitlines()
            for hunk in file["hunks"]:
                for row in hunk["lines"]:
                    self.assertEqual(row["text"], source[row["line"] - 1])
        self.assertEqual(data, json.loads((PROJECT / "evidence/sample.json").read_text()))
        text = run_cli(SAMPLE / "change.patch", SAMPLE / "run.info")
        self.assertEqual(text.stdout, (PROJECT / "evidence/sample.txt").read_text())

    def test_policy_distinguishes_no_data_and_zero(self):
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            patch, trace = d / "change.patch", d / "run.info"
            patch.write_text(ONE)
            trace.touch()
            for state, code in [("uncovered", 0), ("absent", 1), ("uninstrumented", 0)]:
                out = run_cli(patch, trace, "--format", "json", "--fail-on", state)
                self.assertEqual(out.returncode, code)
                self.assertIsNone(json.loads(out.stdout)["summary"]["coverage_percent"])
            trace.write_text("SF:x\nDA:1,0\nend_of_record\n")
            out = run_cli(patch, trace, "--fail-on", "absent", "--fail-on", "uncovered")
            self.assertEqual(out.returncode, 1)
            self.assertIn("0/1 (0%)", out.stdout)
            trace.write_text("SF:x\nDA:1,-1\nend_of_record")
            out = run_cli(patch, trace)
            self.assertEqual(out.returncode, 2)
            self.assertEqual(out.stdout, "")
            self.assertIn("LCOV line 2", out.stderr)
            self.assertEqual(run_cli(patch, d / "missing").returncode, 2)

    def test_independent_edit_oracle(self):
        # Original and inserted tokens are disjoint and unique. Membership in
        # the final source gives an oracle independent of hunk syntax.
        for seed in range(100):
            rng = random.Random(seed)
            before = [f"original_{i}\n" for i in range(rng.randrange(1, 75))]
            after = []
            for i, line in enumerate(before):
                if rng.random() < .3:
                    after.append(f"inserted_{i}\n")
                if rng.random() > .3:
                    after.append(line)
            for context in (0, 1, 3):
                patch = "".join(difflib.unified_diff(before, after, "a/x", "b/x", n=context))
                want = [i for i, val in enumerate(after, 1) if val.startswith("inserted")]
                self.assertEqual([r[1] for r in flattened(inspect(patch))], want, (seed, context))

    def test_body_markers_and_unicode(self):
        patch = (r'--- "a/caf\303\251 bar"' + "\told\n" +
                 r'+++ "b/caf\303\251 bar"' + "\tnew\n" +
                 "@@ -2 +2,2 @@ fn\n--- a/looks-like-header\n" + lamp.NO_NEWLINE +
                 "\n+++ b/also-a-body-line\n+\n" + lamp.NO_NEWLINE)
        out = inspect(patch, "SF:café bar\nDA:2,0\nend_of_record")
        self.assertEqual(flattened(out), [("café bar", 2, "uncovered", 0),
                                         ("café bar", 3, "uninstrumented", None)])

    def test_no_basename_matching_and_repeat_runs(self):
        patch = ONE.replace("a/x", "a/old/x").replace("b/x", "b/new/x")
        trace = ("SF:build/new/x\nDA:1,0,id\nend_of_record\n"
                 "SF:build/new/x\nDA:1,3,id\nend_of_record\n"
                 "SF:build/new/x\nDA:1,4\nend_of_record\n"
                 "SF:build/old/x\nDA:1,600\nend_of_record\n"
                 "SF:build-other/new/x\nDA:1,700\nend_of_record")
        self.assertEqual(flattened(inspect(patch, trace)), [("new/x", 1, "absent", None)])
        self.assertEqual(flattened(inspect(patch, trace, "build")), [("new/x", 1, "covered", 7)])
        self.assertEqual(flattened(inspect(ONE, "SF:b/x\nend_of_record", strip="0")),
                         [("b/x", 1, "uninstrumented", None)])

    def test_deletion_empty_and_metadata(self):
        deleted = "--- a/file\n+++ /dev/null\n@@ -1,2 +0,0 @@\n-a\n-b\n"
        rename = "diff --git a/x b/y\nsimilarity index 100%\nrename from x\nrename to y\n"
        out = inspect(deleted + rename)
        self.assertEqual(out["summary"]["changed"], 0)
        self.assertIsNone(out["summary"]["coverage_percent"])
        self.assertEqual(out["metadata_only_sections"], 1)
        self.assertEqual(inspect("")["files"], [])

    def test_content_change_requires_payload(self):
        section = "diff --git a/x b/x\n"
        for meta in [
                "index 1111111..2222222 100644",
                "new file mode 100644\nindex 0000000..2222222",
                "deleted file mode 100644\nindex 1111111..0000000",
                "similarity index 72%\nrename from x\nrename to y"]:
            with self.subTest(meta=meta), self.assertRaises(lamp.InputError):
                inspect(section + meta + "\n")
        for meta in [
                "old mode 100644\nnew mode 100755",
                "new file mode 100644\nindex 0000000..e69de29",
                "deleted file mode 100644\nindex e69de29..0000000",
                "index 1111111..2222222 100644\nBinary files a/x and b/x differ"]:
            self.assertEqual(inspect(section + meta + "\n")["metadata_only_sections"], 1)

    def test_invalid_patch_rejected(self):
        for patch in ["nonsense", "--- a/x\n", "--- a/x\n+++ b/x\n",
                      ONE + "+extra\n", ONE + ONE, ONE.replace("-1 +1", "-0 +1"),
                      ONE.replace("-old\n", ""), ONE.replace("+1 @@", "+1,2 @@"),
                      ONE + "@@ -1 +1 @@\n-old\n+more\n",
                      ONE.replace("a/x", "/dev/null"), ONE.replace("b/x", "/dev/null"),
                      ONE.replace("@@ ", "@@@ ", 1), "diff --cc merge",
                      ONE.replace("a/x", r'"a/\z"')]:
            with self.subTest(patch=patch), self.assertRaises(lamp.InputError):
                inspect(patch)

    def test_invalid_records_rejected(self):
        for trace in ["end_of_record", "LH:4", "SF:x\n", "SF:\nend_of_record",
                      "DA:1,1", "SF:x\nSF:y\nend_of_record", "SF:x\nTN:t\nend_of_record",
                      "SF:x\nDA:0,3\nend_of_record", "SF:x\nDA:3,2,\nend_of_record",
                      "SF:x\nDA:1,3\nDA:1,4\nend_of_record",
                      "SF:x\nDA:1,1,a\nend_of_record\nSF:x\nDA:1,0,b\nend_of_record",
                      (PROJECT / "evidence/mixed-revisions.info").read_text()]:
            with self.subTest(trace=trace), self.assertRaises(lamp.InputError):
                inspect(ONE, trace)


if __name__ == "__main__":
    unittest.main(verbosity=2)
