import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from bcf_rounds.diff import compare
from bcf_rounds.reader import load_package
from bcf_rounds.report import markdown
from bcf_rounds.trace import verify_entry
from examples.make_demo import A, B, C, COMMENT, DETAIL, fixture, write_zip, xml


ROOT = Path(__file__).resolve().parents[1]
OFFICIAL = ROOT / "examples" / "buildingSMART"
TOPIC = "7ad1a717-bf20-4c12-b511-cbd90370ddba"
VIEW = "f6a0cc29-056c-4d4f-95fa-41aa9cc14416"
ADDED = "fd2538ab-fecf-407b-94c5-62dbcdd66e2e"


def run(module, *args):
    return subprocess.run([sys.executable, "-m", module, *map(str, args)], cwd=ROOT,
                          capture_output=True, text=True)


class SourceReview(unittest.TestCase):
    def test_two_official_revisions_through_cli(self):
        old = OFFICIAL / "assignment-before.bcf"
        new = OFFICIAL / "assignment-after.bcf"
        for path, expected in ((old, "b7475a4aced0d9ea263ce32bbb6b49eb2f68e399"),
                               (new, "f9a6b33d53f73fffeb29a8d73756a63e29db471d")):
            data = path.read_bytes()
            self.assertEqual(hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest(), expected)
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "agenda"
            generated = run("bcf_rounds", old, new, "--out", out)
            self.assertEqual(generated.returncode, 0, generated.stderr)
            report = json.loads((out / "changes.json").read_text(encoding="utf-8"))
            doc = (out / "agenda.md").read_text(encoding="utf-8")
            self.assertEqual(set(report["topics"]), {TOPIC})
            self.assertEqual(report["findings"], [])
            self.assertEqual([(r["kind"], r["entity_guid"], r["field"]) for r in report["changes"]],
                             [("file_content_changed", VIEW, "viewpoint"), ("file_content_changed", VIEW, "snapshot")])
            for i, row in enumerate(report["changes"], 1):
                self.assertIn(f"C{i} · ", doc)
                replay = run("bcf_rounds.trace", out / "changes.json", f"C{i}")
                self.assertEqual(replay.returncode, 0, replay.stderr)
                self.assertEqual(json.loads(replay.stdout)["evidence"], row)
                for side, path in (("old", old), ("new", new)):
                    with ZipFile(path) as archive:
                        raw = archive.read(row[side]["path"])
                        self.assertEqual(hashlib.sha256(raw).hexdigest(), row[side]["sha256"])
                        markup = ET.fromstring(archive.read(row[f"{side}_markup"]))
                        self.assertEqual(markup.find("Topic").get("Guid"), TOPIC)
                        ref = markup.find("Topic/Viewpoints/ViewPoint")
                        self.assertEqual(ref.get("Guid"), VIEW)
                        self.assertEqual(ref.find("Snapshot" if i == 2 else "Viewpoint").text, row[side]["name"])
            failed = run("bcf_rounds.trace", out / "changes.json", "C2", "--new", old)
            self.assertEqual(failed.returncode, 2)
            self.assertIn("evidence differs", failed.stderr)
            repaired = run("bcf_rounds.trace", out / "changes.json", "C2", "--new", new)
            self.assertEqual(repaired.returncode, 0, repaired.stderr)

    def test_scope_withdrawal_addition_and_relocated_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old = root / "architect.bcf"
            new = root / "structure.bcf"
            write_zip(old, fixture(False))
            entries = fixture(True)
            markup = ET.fromstring(entries[f"{A}/markup.bcf"])
            markup.find("Topic/Comments/Comment").set("Guid", ADDED)
            entries[f"{A}/markup.bcf"] = xml(markup)
            entries = {k.replace(A + "/", "vendor-folder/"): v for k, v in entries.items()}
            write_zip(new, entries)
            report = compare(load_package(old), load_package(new), old_label=str(old), new_label=str(new))
            doc = markdown(report)
            old_copy = old.rename(root / "archive-old.bcf")
            new_copy = new.rename(root / "archive-new.bcf")
            observed = set()
            for i, row in enumerate(report["changes"], 1):
                entry = f"C{i}"
                self.assertIn(entry + " · ", doc)
                proof = verify_entry(report, entry, old=old_copy, new=new_copy)
                self.assertEqual(proof["evidence"], row)
                if row["topic_guid"] == A:
                    self.assertEqual(row["old_markup"], f"{A}/markup.bcf")
                    self.assertEqual(row["new_markup"], "vendor-folder/markup.bcf")
                if row["kind"] == "topic_old_only":
                    self.assertEqual((row["topic_guid"], proof["new_topic_present"], row["new"]), (B, False, None))
                if row["kind"] == "topic_new_only":
                    self.assertEqual((row["topic_guid"], proof["old_topic_present"], row["old"]), (C, False, None))
                if row["kind"] == "comment_old_only":
                    self.assertEqual((row["entity_guid"], row["new"]), (COMMENT, None))
                if row["kind"] == "comment_new_only":
                    self.assertEqual((row["entity_guid"], row["old"]), (ADDED, None))
                observed.add(row["kind"])
            self.assertTrue({"topic_old_only", "topic_new_only", "comment_old_only", "comment_new_only"} <= observed)
            self.assertIn("F1 · ", doc)
            issue = verify_entry(report, "F1", old=old_copy, new=new_copy)["evidence"]
            self.assertEqual((issue["entity_guid"], issue["value"]), (DETAIL, "vendor-folder/detail.bcfv"))
            for entry in ("C0", "C9999"):
                with self.assertRaises(ValueError):
                    verify_entry(report, entry, old=old_copy, new=new_copy)

