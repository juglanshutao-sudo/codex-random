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

    def test_old_inventory_has_no_navigation_tree(self):
        del self.data["toc"]
        report = self.build()
        self.assertNotIn("toc", report)
        doc = json.loads((self.out / "manifest.json").read_text())
        self.assertNotIn("structures", doc)
        self.assertEqual(report, self.cli("check", self.out))

    def test_nested_mixed_members_and_reorder(self):
        old = self.data["toc"]["items"].pop(0)
        self.data["toc"]["items"].insert(
            0,
            {
                "key": "field-sequence",
                "label": {"en": ["Field sequence"]},
                "items": ["b-recto", old],
            },
        )
        before = self.build()
        first = json.loads((self.out / "manifest.json").read_text())
        self.out = self.root / "new-order"
        for page in self.data["pages"]:
            page["order"] = 4 - page["order"]
        after = self.build()
        second = json.loads((self.out / "manifest.json").read_text())
        self.assertEqual(first["structures"], second["structures"])
        self.assertEqual(first["items"], list(reversed(second["items"])))
        self.assertEqual(before["toc"], after["toc"])
        self.assertEqual(after["toc"], self.data["toc"])

    def test_dangling_page_ref_and_retry(self):
        section = self.data["toc"]["items"][0]
        section["items"].append("unknown-leaf")
        self.invalid("toc.items[0].items[2]: unknown page")
        section["items"].pop()
        self.assertEqual(self.build(), self.cli("check", self.out))

    def test_duplicate_section_key(self):
        self.data["toc"]["items"][1]["key"] = self.data["toc"]["items"][0]["key"]
        self.invalid("duplicate range key")

    def test_empty_section(self):
        self.data["toc"]["items"][1]["items"] = []
        self.invalid("expected chapter or page entries")

    def test_duplicate_ref_in_one_section(self):
        self.data["toc"]["items"][1]["items"] *= 2
        self.invalid("duplicate page in section")

    def test_malformed_generated_range_diagnostics(self):
        self.build()
        path = self.out / "manifest.json"
        original = path.read_text()
        for mutation, error in [
            ("external", "unexpected Canvas namespace"),
            ("local", "unknown page key"),
            ("stub", "missing label"),
            ("id", "duplicate range key"),
        ]:
            with self.subTest(mutation=mutation):
                doc = json.loads(original)
                sections = doc["structures"][0]["items"]
                ref = sections[0]["items"][0]
                if mutation == "external":
                    ref["id"] = "https://foreign.example/canvas/a-recto"
                elif mutation == "local":
                    ref["id"] = ref["id"].replace("a-recto", "missing")
                elif mutation == "stub":
                    del sections[0]["label"]
                else:
                    sections[0]["id"] = sections[1]["id"]
                path.write_text(json.dumps(doc))
                self.assertIn(error, self.cli("check", self.out, ok=False))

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
