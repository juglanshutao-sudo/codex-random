import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from replygrove import identifiers, inspect_box, render_tree

HERE = Path(__file__).parent
DEMO = HERE / "examples/field-notes.mbox"


def mailbox_bytes(rows):
    return b"".join(b"From anon@example.invalid Fri Jan  2 00:00:00 2026\n" +
                    headers.encode() + b"\n\nbody\n" for headers in rows)


class ThreadTests(unittest.TestCase):
    def analyze(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "letters.mbox"
            path.write_bytes(mailbox_bytes(rows))
            return inspect_box(path)

    def test_late_parent_and_placeholder(self):
        doc = self.analyze(["Message-ID: <C@x>\nReferences: <A@x>\n <B@x>", "Message-ID: <A@x>"])
        parents = {n["key"]: n["parent"] for n in doc["nodes"]}
        self.assertEqual(parents, {"<C@x>":"<B@x>", "<A@x>":None, "<B@x>":"<A@x>"})
        self.assertEqual(doc["summary"]["missing"], 1)
        self.assertEqual(doc["sources"][1]["ordinal"], 2)
        self.assertEqual(doc["nodes"][-1]["source"], None)

    def test_duplicate_cycle_fallback_and_conflict(self):
        doc = inspect_box(DEMO)
        self.assertEqual(doc["summary"]["messages"], 6)
        self.assertEqual(doc["summary"]["missing"], 1)
        by_source = {n["source"]: n for n in doc["nodes"]}
        self.assertEqual(by_source[6]["parent"], "<start@field.invalid>")
        self.assertNotEqual(by_source[4]["key"], by_source[3]["key"])
        self.assertEqual(by_source[1]["parent"], by_source[3]["key"])
        self.assertTrue({"cycle", "conflicting-parent", "duplicate-id", "missing-id"} <=
                        {i["kind"] for i in doc["issues"]})
        self.assertIn("[missing]", render_tree(doc))
        self.assertEqual(doc["sources"][0]["references"], ["<start@field.invalid>", "<gap@field.invalid>", "<branch@field.invalid>"])

    def test_non_ascii_quoted_id_is_retained_as_header_evidence(self):
        doc = self.analyze(['Message-ID: <"café"@x>'])
        self.assertEqual(doc["nodes"][0]["key"], "record:1")
        serialized = json.dumps(doc, ensure_ascii=False).encode("utf-8").decode()
        self.assertIn('café', serialized)
        self.assertTrue(any(i["kind"] == "missing-id" for i in doc["issues"]))

    def test_id_lexer(self):
        self.assertEqual(identifiers('(nested (skip <x@x>)) <"abc"@X> <A@x> <a@x> junk <bad..local@x>'),
                         ["<abc@X>", "<A@x>", "<a@x>"])
        self.assertEqual(identifiers('<q@[127.0.0.1]> <"a@b"@example.net>'), ['<q@[127.0.0.1]>', '<"a@b"@example.net>'])

    def test_in_reply_to_disagreement(self):
        doc = self.analyze(["Message-ID: <c@x>\nReferences: <p@x>\nIn-Reply-To: <q@x>"])
        self.assertEqual(doc["nodes"][0]["parent"], "<p@x>")
        self.assertIn("header-disagreement", [i["kind"] for i in doc["issues"]])

    def test_cli_reopens_export_and_protects_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "out.json"
            cmd = [sys.executable, str(HERE/"replygrove.py"), str(DEMO), "--format", "json", "-o"]
            subprocess.run(cmd+[str(target)], check=True)
            self.assertEqual(json.loads(target.read_text()), inspect_box(DEMO))
            result = subprocess.run(cmd+[str(DEMO)], capture_output=True)
            self.assertEqual(result.returncode, 2)

    def test_bad_empty_and_deep(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"input"
            path.write_bytes(b"Subject: stray email\n")
            with self.assertRaises(ValueError): inspect_box(path)
        self.assertEqual(self.analyze([])["summary"]["messages"], 0)
        doc = self.analyze([f"Message-ID: <{i}@x>\nIn-Reply-To: <{i-1}@x>" for i in range(1,1200)])
        self.assertIn("<1199@x>",render_tree(doc))

if __name__ == "__main__":
    unittest.main()
