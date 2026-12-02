import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "leafdelta.py"


class Workflow(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.tree = self.work / "tree"
        self.tree.mkdir()

    def cli(self, *args, success=True):
        result = subprocess.run([sys.executable, "-B", str(CLI), *map(str,args)],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result

    def snap(self, name):
        dest = self.work / name
        self.cli("scan", self.tree, dest)
        return dest

    def compare(self, old, new):
        return json.loads(self.cli("diff", old, new, "--json").stdout)

    def test_same_files_reordered_and_retimestamped(self):
        locations = [self.tree / name for name in ["乙", "a", "空目录"]]
        for path in locations[:2]:
            path.write_bytes(b"same")
        locations[2].mkdir()
        first = self.snap("a.json")
        for path in locations[:2]:
            path.unlink()
        for path in reversed(locations[:2]):
            path.write_bytes(b"same")
        second = self.snap("b.json")
        self.assertEqual(first.read_bytes(), second.read_bytes())
        result = self.compare(first, second)
        self.assertEqual(result["changes"], [])
        self.assertEqual(result["stats"]["paired_nodes"], 1)
        self.assertEqual(result["stats"]["skipped_subtrees"], 1)

    def test_retained_duplicate_changes_move_evidence(self):
        stable = self.tree / "stable"
        stable.mkdir()
        (stable / "witness").write_text("shared")
        (self.tree / "old").write_text("shared")
        (self.tree / "photo").write_text("unique")
        before = self.snap("before")
        (self.tree / "old").rename(self.tree / "new")
        (self.tree / "photo").rename(self.tree / "照片")
        (self.tree / "copy").write_text("unique")
        after = self.snap("after")
        rows = self.compare(before, after)["changes"]
        self.assertEqual(len(rows), 2)
        self.assertEqual({(r["change"],tuple(r["old_paths"]),tuple(r["new_paths"]))
                          for r in rows},
                         {("ambiguous", ("old",), ("new",)),
                          ("ambiguous", ("photo",), ("copy","照片"))})

    def test_directory_move_compact_nested_and_symlink(self):
        box = self.tree / "box"
        box.mkdir()
        (box / "note").write_text("keep")
        (self.tree / "link").symlink_to("missing")
        before = self.snap("before")
        box.rename(self.tree / "new")
        (self.tree / "link").unlink()
        (self.tree / "link").symlink_to("new/note")
        after = self.snap("after")
        changes = self.compare(before, after)["changes"]
        self.assertEqual(len(changes), 2)
        self.assertEqual({(r["change"],r["old_kind"]) for r in changes},
                         {("move", "dir"),("modified","link")})

    def test_bad_input_preserves_prior_manifest(self):
        dest = self.snap("prior")
        known = dest.read_bytes()
        os.mkfifo(self.tree / "special")
        error = self.cli("scan", self.tree, dest, success=False)
        self.assertIn("special", error.stderr)
        self.assertEqual(dest.read_bytes(), known)
        self.assertFalse((self.tree / "out").exists())
        self.cli("scan", self.tree, self.tree / "out", success=False)
        self.assertFalse((self.tree / "out").exists())

    def test_modified_manifest_rejected(self):
        first = self.snap("good")
        malformed = self.work / "bad"
        obj = json.loads(first.read_text())
        obj["objects"][obj["root"]]["entries"].append(["broken","0"*64])
        malformed.write_text(json.dumps(obj))
        result = self.cli("diff", first, malformed, success=False)
        self.assertFalse(result.stdout.strip())
        self.assertNotIn("Traceback", result.stderr)

    def test_move_overwritten_source_is_not_a_duplicate(self):
        (self.tree / "a").write_text("old")
        before = self.snap("one")
        (self.tree / "a").rename(self.tree / "b")
        (self.tree / "a").write_text("replacement")
        after = self.snap("two")
        rows = self.compare(before, after)["changes"]
        self.assertEqual([(r["change"], r["new_paths"]) for r in rows],
                         [("modified", ["a"]), ("matching_added", ["b"])])
