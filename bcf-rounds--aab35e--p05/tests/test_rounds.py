import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET

from bcf_rounds.diff import compare
from bcf_rounds.reader import PackageError, load_package
from bcf_rounds.report import markdown
from examples.make_demo import A, B, C, COMMENT, DETAIL, VIEW, camera, fixture, write_zip, xml


ROOT = Path(__file__).resolve().parents[1]
MARK = f"{A}/markup.bcf"


class RoundsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def read(self, entries, name="one.bcf"):
        path = self.root / name
        write_zip(path, entries)
        return load_package(path)

    def mutate(self, entries, change):
        root = ET.fromstring(entries[MARK])
        change(root.find("Topic"))
        entries[MARK] = xml(root)
        return entries

    def test_exact_demo(self):
        data = compare(self.read(fixture(False)), self.read(fixture(True)))
        rows = [(r["topic_guid"], r["kind"], r["entity_guid"], r["field"]) for r in data["changes"]]
        self.assertEqual(rows, [
            (A, "topic_field", None, "title"), (A, "topic_field", None, "owner"),
            (A, "topic_field", None, "status"), (A, "comment_revised", COMMENT, None),
            (A, "file_content_changed", VIEW, "viewpoint"), (A, "viewpoint_new_only", DETAIL, None),
            (B, "topic_old_only", None, None), (C, "topic_new_only", None, None),
        ])
        revision = data["changes"][3]
        self.assertEqual(revision["old"]["text"], "请核查管底标高。")
        self.assertEqual(revision["new"]["modified_author"], "lin@example.org")
        self.assertEqual(revision["old_markup"], MARK)
        self.assertEqual(data["changes"][4]["new"]["sha256"], hashlib.sha256(camera(8)).hexdigest())
        self.assertIsNone(data["changes"][-2]["new"])
        self.assertEqual([(r["side"], r["kind"], r["value"]) for r in data["findings"]],
                         [("new", "file_missing", f"{A}/detail.bcfv")])

    def test_owner_matches_either_round(self):
        old, new = self.read(fixture(False)), self.read(fixture(True))
        self.assertEqual(set(compare(old, new, owner="LIN@example.org")["topics"]), {A, B})
        self.assertEqual(set(compare(old, new, owner="xu@example.org")["topics"]), {A, C})
        self.assertEqual(compare(old, new, owner="someone")["selected_topic_count"], 0)

    def test_identical_duplicate_titles_and_different_zip_order(self):
        before = fixture(False)
        after = dict(reversed(list(before.items())))
        self.mutate(after, lambda t: t.set("ServerAssignedId", "999"))
        self.mutate(after, lambda t: t.set("Guid", A.upper()))
        report = compare(self.read(before), self.read(after))
        self.assertEqual(report["selected_topic_count"], 2)
        self.assertEqual((report["changes"], report["findings"]), ([], []))

    def test_topic_directory_rename_does_not_change_file_content(self):
        before = fixture(False)
        after = {k.replace(A + "/", "another-folder/"): v for k, v in before.items()}
        self.assertEqual(compare(self.read(before), self.read(after))["changes"], [])

    def test_duplicate_topic_points_at_both_markups(self):
        entries = fixture(False)
        entries["duplicate/markup.bcf"] = entries[MARK]
        with self.assertRaises(PackageError) as context:
            self.read(entries)
        message = str(context.exception)
        for part in ("duplicate topic GUID", A, MARK, "duplicate/markup.bcf"):
            self.assertIn(part, message)

    def test_duplicate_children_point_at_both_positions(self):
        for group, tag, label in (("Comments", "Comment", "comment"), ("Viewpoints", "ViewPoint", "viewpoint")):
            with self.subTest(group=group):
                def duplicate(topic):
                    container = topic.find(group)
                    container.append(deepcopy(container[0]))
                with self.assertRaises(PackageError) as context:
                    self.read(self.mutate(fixture(False), duplicate))
                self.assertIn(f"duplicate {label} GUID", str(context.exception))
                for pos in (1, 2):
                    self.assertIn(f"{MARK}#{group}/{tag}[{pos}]", str(context.exception))

    def test_comment_scope_and_dangling_ref(self):
        before = fixture(False)
        after = fixture(False)
        def change(topic):
            comment = topic.find("Comments/Comment")
            comment.set("Guid", DETAIL)
            comment.find("Viewpoint").set("Guid", C)
        self.mutate(after, change)
        report = compare(self.read(before), self.read(after))
        self.assertEqual([r["kind"] for r in report["changes"]], ["comment_old_only", "comment_new_only"])
        self.assertEqual([(r["kind"], r["entity_guid"], r["value"]) for r in report["findings"]],
                         [("comment_viewpoint_unresolved", DETAIL, C)])

    def test_missing_file_persisted_resolved_or_record_absent(self):
        full = fixture(False)
        missing = full.copy()
        del missing[f"{A}/shaft.bcfv"]
        one, two = self.read(missing), self.read(full)
        persistent = compare(one, one)
        self.assertEqual(persistent["changes"], [])
        self.assertEqual([r["side"] for r in persistent["findings"]], ["old", "new"])
        restored = compare(one, two)["changes"]
        self.assertEqual([(r["kind"], r["old"]["state"], r["new"]["state"]) for r in restored],
                         [("file_availability_changed", "missing", "present")])
        self.mutate(full, lambda t: t.remove(t.find("Viewpoints")))
        absent = compare(two, self.read(full))
        self.assertEqual([r["kind"] for r in absent["changes"]], ["viewpoint_old_only"])
        self.assertEqual(absent["findings"][0]["kind"], "comment_viewpoint_unresolved")

    def test_reference_rename_and_optional_snapshot(self):
        before = fixture(False)
        after = before.copy()
        after[f"{A}/alternative.bcfv"] = after.pop(f"{A}/shaft.bcfv")
        def rename(topic):
            viewpoint = topic.find("Viewpoints/ViewPoint")
            viewpoint.find("Viewpoint").text = "alternative.bcfv"
            ET.SubElement(viewpoint, "Snapshot").text = "floor.png"
        self.mutate(after, rename)
        report = compare(self.read(before), self.read(after))
        self.assertEqual([(r["kind"], r["field"]) for r in report["changes"]],
                         [("file_reference_changed", "viewpoint"), ("file_reference_changed", "snapshot")])
        self.assertEqual(report["changes"][0]["old"]["sha256"], report["changes"][0]["new"]["sha256"])
        self.assertIsNone(report["changes"][1]["old"])
        self.assertEqual(report["findings"][0]["value"], f"{A}/floor.png")

    def test_input_errors(self):
        for version in ("2.1", "9.0"):
            with self.subTest(version=version), self.assertRaisesRegex(PackageError, version):
                self.read({"bcf.version": f'<Version VersionId="{version}"/>'})
        with self.assertRaisesRegex(PackageError, "missing bcf.version"):
            self.read({})
        with self.assertRaisesRegex(PackageError, "invalid XML"):
            self.read({"bcf.version": "<Version"})
        broken = self.root / "broken.bcf"
        broken.write_bytes(b"not a zip")
        with self.assertRaisesRegex(PackageError, "broken.bcf"):
            load_package(broken)
        with self.assertRaisesRegex(PackageError, "invalid Guid"):
            self.read(self.mutate(fixture(False), lambda t: t.set("Guid", "")))

    def test_markup_namespace_and_display(self):
        entries = fixture(False)
        def add_text(topic):
            topic.find("Title").text = "钢梁 | <script> **\n下一行"
        self.mutate(entries, add_text)
        entries[MARK] = entries[MARK].replace(b"<Markup>", b'<Markup xmlns="urn:test">')
        report = compare({}, self.read(entries))
        doc = markdown(report)
        self.assertIn("下一行", doc)
        self.assertNotIn("<script>", doc)
        self.assertIn("&#124;", doc)
        self.assertEqual(report["topics"][A]["new"]["title"], "钢梁 | <script> **\n下一行")

    def test_empty_export_scope(self):
        empty = self.read({"bcf.version": '<Version VersionId="3.0"/>', "extensions.xml": "<Extensions/>"})
        self.assertEqual(compare(empty, empty)["selected_topic_count"], 0)
        report = compare(self.read(fixture(False)), empty)
        self.assertEqual([r["kind"] for r in report["changes"]], ["topic_old_only", "topic_old_only"])
        self.assertEqual(report["findings"], [])

    def test_misplaced_markup_cli_preserves_previous_agenda(self):
        before = self.root / "before.bcf"
        after = self.root / "bad-location.bcf"
        output = self.root / "report"
        write_zip(before, fixture(False))
        write_zip(after, fixture(True))
        def run():
            return subprocess.run([sys.executable, "-m", "bcf_rounds", str(before), str(after),
                                   "--out", str(output)], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(run().returncode, 0)
        saved = {p.name: p.read_bytes() for p in output.iterdir()}
        for location in ("markup.bcf", "outer/inner/markup.bcf", r"folder\markup.bcf",
                         "./markup.bcf", "../markup.bcf", "/markup.bcf", "topic/Markup.BCF",
                         "folder/markup.bcf/"):
            with self.subTest(location=location):
                entries = {"bcf.version": '<Version VersionId="3.0"/>', location: fixture(True)[MARK]}
                write_zip(after, entries)
                result = run()
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn(str(after), result.stderr)
                self.assertIn(repr(location), result.stderr)
                self.assertIn("topic-folder/markup.bcf", result.stderr)
                self.assertEqual({p.name: p.read_bytes() for p in output.iterdir()}, saved)

    def test_invalid_file_reference(self):
        def escape_folder(topic):
            topic.find("Viewpoints/ViewPoint/Viewpoint").text = "../another/view.bcfv"
        with self.assertRaisesRegex(PackageError, "invalid relative file reference"):
            self.read(self.mutate(fixture(False), escape_folder))

    def test_cli_roundtrip_repeated_and_conflicting_outputs(self):
        demo = self.root / "export"
        output = self.root / "agenda"
        generated = subprocess.run([sys.executable, str(ROOT / "examples/make_demo.py"), str(demo)],
                                   capture_output=True, text=True)
        self.assertEqual(generated.returncode, 0, generated.stderr)
        paths = [demo / f"round-{n}.bcf" for n in (1, 2)]
        originals = [path.read_bytes() for path in paths]
        command = [sys.executable, "-m", "bcf_rounds", *map(str, paths), "--out", str(output)]
        def run(*extra):
            return subprocess.run(command + list(extra), cwd=ROOT, capture_output=True, text=True)
        first = run()
        self.assertEqual(first.returncode, 0, first.stderr)
        data = json.loads((output / "changes.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["changes"]), 8)
        self.assertIn("已有评论修订", (output / "agenda.md").read_text(encoding="utf-8"))
        self.assertEqual(run().returncode, 0)
        self.assertEqual(run("--owner", "unknown").returncode, 2)
        self.assertEqual([path.read_bytes() for path in paths], originals)
        self.assertEqual(json.loads((output / "changes.json").read_text(encoding="utf-8")), data)
