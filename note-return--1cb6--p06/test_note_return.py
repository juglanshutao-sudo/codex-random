import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from examples.make_books import CH1, CH2, NOTES, OPF, contents, write

ROOT = Path(__file__).parent


class CliTest(unittest.TestCase):
    def run_book(self, parts=None, *options, name="workshop"):
        with tempfile.TemporaryDirectory() as directory:
            book = ROOT / "examples" / (name + ".epub")
            if parts is not None:
                book = Path(directory) / "test.epub"
                write(book, parts)
            p = subprocess.run([sys.executable, ROOT / "note_return.py", book, "--json", *options],
                               capture_output=True, text=True)
            self.assertTrue(p.stdout.startswith("{"), p.stderr)
            return p.returncode, json.loads(p.stdout)

    def test_editors_workshop(self):
        code, report = self.run_book()
        self.assertEqual(code, 1)
        self.assertEqual(report["spine"], [CH1, CH2, NOTES])
        self.assertEqual([(r["source_id"], r["status"]) for r in report["references"]], [
            ("tide-a", "ok"), ("buoy", "wrong_return"), ("line", "missing_return"),
            ("tide-b", "shared_missing_return"), ("chart", "broken_forward"),
            ("local", "ok_unmarked_return")])
        self.assertEqual(report["summary"], {"references": 6, "ok": 2, "warnings": 2, "errors": 2})

    def test_repaired_book(self):
        self.assertEqual(self.run_book(None, name="corrected")[0], 0)

    def test_mutation_changes_only_buoy(self):
        parts = contents()
        parts[NOTES] = parts[NOTES].replace("harbour.xhtml#line", "harbour.xhtml#buoy")
        _, after = self.run_book(parts)
        _, before = self.run_book()
        changes = [b["source_id"] for a, b in zip(before["references"], after["references"])
                   if a != b]
        self.assertEqual(changes, ["buoy"])
        self.assertEqual(after["references"][1]["status"], "ok")

    def test_missing_return_only_fails_in_strict_mode(self):
        parts = contents(True)
        parts[NOTES] = parts[NOTES].replace(
            '<a role="doc-backlink" href="../text/harbour.xhtml#line">Return</a>', "")
        self.assertEqual(self.run_book(parts)[0], 0)
        self.assertEqual(self.run_book(parts, "--strict")[0], 1)

    def test_backward_missing_fragment(self):
        parts = contents(True)
        parts[NOTES] = parts[NOTES].replace("#buoy", "#gone")
        _, report = self.run_book(parts)
        self.assertEqual(report["references"][1]["status"], "broken_return")

    def test_wrong_explicit_beside_good_is_still_error(self):
        parts = contents(True)
        parts[NOTES] = parts[NOTES].replace("Return to buoy reference</a>",
            'Return to buoy reference</a><a role="doc-backlink" href="../text/harbour.xhtml#line">Wrong</a>')
        code, report = self.run_book(parts)
        self.assertEqual((code, report["references"][1]["status"]), (1, "wrong_return"))
        self.assertEqual([e["matches"] for e in report["references"][1]["returns"]], [True, False])

    def test_nested_individual_note_owns_its_links(self):
        parts = contents(True)
        old = '<a role="doc-backlink" href="../text/harbour.xhtml#buoy">Return to buoy reference</a>'
        parts[NOTES] = parts[NOTES].replace(old, '<aside role="doc-footnote">' + old + '</aside>')
        _, report = self.run_book(parts, "--strict")
        self.assertEqual(report["references"][1]["status"], "missing_return")

    def test_shared_note_with_two_distinct_target_ids(self):
        parts = contents(True)
        parts[NOTES] = parts[NOTES].replace("The table records", '<span id="other">Here.</span> The table records')
        parts[CH2] = parts[CH2].replace("#mar%C3%A9e", "#other")
        code, report = self.run_book(parts, "--strict")
        self.assertEqual(code, 0)
        self.assertTrue(all(row["level"] == "ok" for row in report["references"]))

    def test_resource_or_archive_failure(self):
        parts = contents()
        del parts[OPF]
        code, report = self.run_book(parts)
        self.assertEqual(code, 2)
        self.assertIn(OPF, report["error"])


if __name__ == "__main__":
    unittest.main()
