import json
from pathlib import Path
import tempfile
import unittest

import gallery


class GalleryTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.out = self.root / gallery.RELATIVE_DIR
        self.out.mkdir(parents=True)

    def project(self, name, **overrides):
        folder = self.root / name
        folder.mkdir(parents=True)
        data = dict(batch_id=gallery.BATCH, slot="P01", name="测试",
                    summary="双行\n摘要 | 边界", category="F", status="review",
                    version="1.2", run="python analysis.py", entry="analysis.py")
        data.update(overrides)
        (folder / "project.json").write_text(json.dumps(data), encoding="utf-8")
        (folder / "analysis.py").touch()
        return folder

    def test_own_project_in_nested_folder_status_links_and_hash(self):
        folder = self.project("projects/one")
        (folder / "README.md").touch()
        (folder / "evidence").mkdir()
        (folder / "evidence/desktop.png").touch()
        (self.out / "reviews").mkdir()
        (self.out / "reviews/P01-reader.md").touch()
        self.project("projects/two", batch_id="other", category="B")
        first, missing = gallery.render(self.root)
        self.assertEqual(len(missing), 15)
        self.assertIn("工程与科研", first)
        self.assertIn("review", first)
        self.assertIn("python analysis.py", first)
        self.assertIn("desktop.png", first)
        self.assertIn("reviews/P01-reader.md", first)
        self.assertNotIn("projects/two", first)
        self.assertEqual(first, gallery.render(self.root)[0])
        with (folder / "project.json").open("a") as stream:
            stream.write(" ")
        self.assertNotEqual(first, gallery.render(self.root)[0])

    def test_broken_declared_entry_and_duplicate_slot_are_reported(self):
        self.project("one--55f5--p01", entry="../outside.py")
        with self.assertRaisesRegex(ValueError, "entry"):
            gallery.render(self.root)
        self.project("two--55f5--p01")
        with self.assertRaisesRegex(ValueError, "P01"):
            gallery.render(self.root)

    def test_all_slots_and_check(self):
        for number in range(1, 17):
            slot = f"P{number:02}"
            self.project("case--55f5--" + slot.lower(), slot=slot)
        self.assertEqual(gallery.main(["--root", str(self.root), "--require-all"]), 0)
        self.assertEqual(gallery.main(["--root", str(self.root), "--check", "--require-all"]), 0)
        (self.out / "README.md").write_text("stale")
        self.assertEqual(gallery.main(["--root", str(self.root), "--check"]), 1)


if __name__ == "__main__":
    unittest.main()
