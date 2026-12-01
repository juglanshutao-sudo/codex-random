import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures"
HEAD = b"--- a/example\n+++ b/example\n"
SMALL = HEAD + b"@@ -2,3 +2,3 @@ worker\n before\n-old\n+new\n after\n"


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "current.txt"
        self.patch = self.root / "update.diff"
        self.output = self.root / "result.txt"

    def run_cli(self, source, patch, *options, expect=0):
        self.source.write_bytes(source)
        self.patch.write_bytes(patch)
        proc = subprocess.run([sys.executable, "-B", str(ROOT / "compass.py"),
                               str(self.source), str(self.patch), *map(str, options)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, expect, proc.stdout + proc.stderr)
        self.assertEqual(self.source.read_bytes(), source)
        self.assertEqual(self.patch.read_bytes(), patch)
        return json.loads(proc.stdout)

    def test_inspect_then_reconstruct_multi_hunk(self):
        source = (FIXTURES / "current.ini").read_bytes()
        patch = (FIXTURES / "tune.patch").read_bytes()
        expected = (FIXTURES / "expected.ini").read_bytes()
        plan = self.run_cli(source, patch)
        self.assertFalse(self.output.exists())
        self.assertEqual(plan["status"], "ready")
        self.assertEqual([h["offset"] for h in plan["hunks"]], [2, 3])
        self.assertEqual([h["candidates"] for h in plan["hunks"]], [[4], [13]])
        self.assertEqual(plan["source_sha256"], hashlib.sha256(source).hexdigest())
        applied = self.run_cli(source, patch, "--output", self.output)
        self.assertEqual(applied["result_sha256"], hashlib.sha256(expected).hexdigest())
        self.assertEqual(self.output.read_bytes(), expected)

    def test_shift_by_two_in_four_line_file(self):
        plan = self.run_cli(b"p\nq\nheader\nbefore\nold\nafter\n", SMALL)
        self.assertEqual(plan["hunks"][0]["candidates"], [4])
        self.assertEqual(plan["hunks"][0]["offset"], 2)

    def test_competing_candidates_even_at_declared_position(self):
        source = b"x\nbefore\nold\nafter\nbefore\nold\nafter\n"
        plan = self.run_cli(source, SMALL, "--output", self.output, expect=1)
        self.assertEqual(plan["hunks"][0]["status"], "ambiguous")
        self.assertEqual(plan["hunks"][0]["candidates"], [2, 5])
        self.assertFalse(self.output.exists())

    def test_late_context_mismatch_blocks_entire_file(self):
        source = (FIXTURES / "current.ini").read_bytes().replace(b"delay_ms = 250", b"delay_ms = 90")
        plan = self.run_cli(source, (FIXTURES / "tune.patch").read_bytes(), "--output", self.output, expect=1)
        self.assertEqual([h["status"] for h in plan["hunks"]], ["unique", "missing"])
        self.assertFalse(self.output.exists())

    def test_context_free_insertion_is_unanchored(self):
        plan = self.run_cli(b"a\n", HEAD + b"@@ -0,0 +1 @@\n+b\n", expect=1)
        self.assertEqual(plan["hunks"][0]["status"], "unanchored")

    def test_out_of_order_uniques_and_overlap_block(self):
        two = HEAD + b"@@ -1 +1 @@\n-a\n+A\n@@ -3 +3 @@\n-b\n+B\n"
        overlap = HEAD + b"@@ -1,2 +1,2 @@\n-a\n+A\n b\n@@ -4,2 +4,2 @@\n b\n-c\n+C\n"
        for source, patch in [(b"b\na\n", two), (b"a\nb\nc\n", overlap)]:
            with self.subTest(patch=patch):
                plan = self.run_cli(source, patch, "--output", self.output, expect=1)
                self.assertEqual(plan["status"], "blocked")
                self.assertTrue(plan["problems"])
                self.assertFalse(self.output.exists())

    def test_reject_existing_destinations_and_input_aliases(self):
        self.output.write_bytes(b"prior\n")
        alias = self.root / "alias"
        alias.symlink_to(self.source)
        for path in [self.source, self.patch, self.output, alias]:
            with self.subTest(path=path):
                self.assertEqual(self.run_cli(b"x\nbefore\nold\nafter\n", SMALL, "--output", path, expect=2)["status"], "error")
        self.assertEqual(self.output.read_bytes(), b"prior\n")
        self.assertTrue(alias.is_symlink())

    def test_reject_malformed_counts_multiple_files_and_binary(self):
        patches = [SMALL.replace(b"-2,3", b"-2,5"), SMALL + SMALL, HEAD + b"GIT binary patch\n",
                   SMALL.replace(b"@@ -2", b"@@ -0"), SMALL.replace(b"+2,3", b"+1,3"),
                   SMALL.replace(b"--- a/example", b"--- /dev/null"), SMALL[:-1], SMALL + b"junk\n"]
        for patch in patches:
            with self.subTest(patch=patch):
                self.assertEqual(self.run_cli(b"x\n", patch, "--output", self.output, expect=2)["status"], "error")
                self.assertFalse(self.output.exists())
        self.assertEqual(self.run_cli(b"x\0z", SMALL, expect=2)["status"], "error")

    def test_missing_final_newlines_and_crlf(self):
        patch = HEAD + b"@@ -1,2 +1,2 @@\n start\r\n-old\n\\ No newline at end of file\n+new\n\\ No newline at end of file\n"
        self.run_cli(b"prefix\r\nstart\r\nold", patch, "--output", self.output)
        self.assertEqual(self.output.read_bytes(), b"prefix\r\nstart\r\nnew")

    def test_new_side_eof_marker_cannot_join_unrelated_suffix(self):
        patch = HEAD + b"@@ -1 +1 @@\n-a\n+A\n\\ No newline at end of file\n"
        self.assertEqual(self.run_cli(b"a\nb\n", patch, "--output", self.output, expect=1)["status"], "blocked")
        self.assertFalse(self.output.exists())

    def test_basic_git_diff_headers(self):
        patch = b"diff --git a/example b/example\nindex 001abc0..a9d4efd 100644\n" + SMALL
        self.assertEqual(self.run_cli(b"x\nbefore\nold\nafter\n", patch)["status"], "ready")
