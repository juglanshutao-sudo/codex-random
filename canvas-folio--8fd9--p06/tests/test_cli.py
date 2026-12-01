"""End-to-end acceptance and publication integrity tests."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PublishTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / "inventory.json"
        self.out = self.root / "publish"
        shutil.copytree(ROOT / "example", self.root, dirs_exist_ok=True)
        self.data = json.loads(self.src.read_text())

    def cli(self, *args, ok=True):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "folio.py"), *map(str, args)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0 if ok else 1, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        return json.loads(proc.stdout) if ok else proc.stderr

    def build(self, **kw):
        self.src.write_text(json.dumps(self.data))
        return self.cli("build", self.src, self.out, **kw)

    def invalid(self, expected):
        self.assertIn(expected, self.build(ok=False))
        self.assertFalse(self.out.exists())
        self.assertFalse(list(self.root.glob(".canvas-folio-*")))

    def test_build_readback_and_order(self):
        first = self.build()
        self.assertEqual(first, self.cli("check", self.out))
        self.assertEqual(
            [p["key"] for p in first["pages"]], ["a-recto", "a-verso", "b-recto"]
        )
        self.assertEqual([p["transcriptions"] for p in first["pages"]], [1, 1, 1])
        self.assertEqual(
            (self.out / "images/a-verso.jpg").read_bytes(),
            (self.root / "scans/scan-4.jpg").read_bytes(),
        )

    def test_reorder_preserves_ids(self):
        self.build()
        first = json.loads((self.out / "manifest.json").read_text())["items"]
        self.out = self.root / "second"
        for p in self.data["pages"]:
            p["order"] = 4 - p["order"]
        self.build()
        second = json.loads((self.out / "manifest.json").read_text())["items"]
        self.assertEqual(second, list(reversed(first)))

    def test_duplicate_key(self):
        self.data["pages"][0]["key"] = self.data["pages"][1]["key"]
        self.invalid("duplicate key")

    def test_gap(self):
        self.data["pages"][0]["order"] = 9
        self.invalid("consecutive")

    def test_rights(self):
        self.data["rights"] = "http://creativecommons.org/licenses/invented/4.0/"
        self.invalid("rights")

    def test_repeated_language_variant_is_rejected(self):
        self.data["label"] = {"de-1901-1901": ["Titel"]}
        self.invalid("language")

    def test_language_and_region_can_resemble_each_other(self):
        self.data["label"] = {"de-DE-1901": ["Titel"]}
        self.build()
        self.cli("check", self.out)

    def test_language(self):
        self.data["label"] = {"en": []}
        self.invalid("nonempty list")

    def test_traversal(self):
        self.data["pages"][0]["asset"] = "../inventory.json"
        self.invalid("relative")

    def test_dimension_and_partial_failure(self):
        self.data["pages"][0]["width"] += 1
        self.invalid("declared")

    def test_corrupt_image(self):
        (self.root / "scans/scan-4.jpg").write_bytes(b"not a scan")
        self.invalid("unreadable image")

    def test_unsafe_alias(self):
        p = self.root / "scans/scan-4.jpg"
        p.unlink()
        p.symlink_to(self.src)
        self.invalid("symbolic link")

    def test_no_overwrite(self):
        self.out.mkdir()
        (self.out / "original").write_text("existing")
        self.assertIn("exists", self.build(ok=False))
        self.assertEqual((self.out / "original").read_text(), "existing")

    def test_duplicate_json_property(self):
        self.src.write_text('{"pages":[],"pages":[]}')
        self.assertIn("duplicate JSON", self.cli("build", self.src, self.out, ok=False))

    def test_target_mismatch(self):
        self.build()
        mp = self.out / "manifest.json"
        doc = json.loads(mp.read_text())
        doc["items"][1]["annotations"][0]["items"][0]["target"] = doc["items"][0]["id"]
        mp.write_text(json.dumps(doc))
        self.assertIn("target", self.cli("check", self.out, ok=False))

    def test_empty_transcription_and_multilingual(self):
        del self.data["pages"][1]["transcription"]
        self.data["pages"][2]["transcription"] = {
            "zh-Hans": ["墨色较淡"],
            "en": ["First", "Second"],
        }
        self.assertEqual(
            [p["transcriptions"] for p in self.build()["pages"]], [0, 3, 1]
        )

    def test_missing_scan(self):
        self.build()
        (self.out / "images/a-recto.png").unlink()
        self.assertIn("missing file", self.cli("check", self.out, ok=False))


if __name__ == "__main__":
    unittest.main()
