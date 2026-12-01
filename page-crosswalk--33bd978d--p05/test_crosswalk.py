import contextlib
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest

from cli import cli
from crosswalk import InputError, load, resolve
from examples.make_book import files, write


class CrosswalkTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.book = Path(tmp.name) / "field.epub"

    def build(self, faults=False, changes=None):
        members = files(faults)
        for name, before, after in changes or []:
            self.assertIn(before, members[name])
            members[name] = members[name].replace(before, after)
        write(self.book, members)
        return load(str(self.book))

    def command(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = cli([args[0], str(self.book), *args[1:]])
        return code, output.getvalue()

    def test_roman_labels_and_encoded_paths_in_both_directions(self):
        cw = self.build()
        self.assertEqual(cw.report()["counts"], {"matched": 3})
        self.assertEqual(cw.lookup("iv")["pages"][0]["reference"], "Book/text/Opening.xhtml#iv")
        self.assertEqual(cw.lookup("IV")["state"], "not-found")
        ref = cw.lookup("2")["pages"][0]["reference"]
        self.assertEqual(ref, "Book/text/Bay%20%231.xhtml#p2")
        self.assertEqual(cw.locate(ref)["basis"], "exact")
        read = cw.locate("Book/text/Bay%20%231.xhtml#gauge")
        self.assertEqual((read["basis"], read["pages"][0]["label"]), ("preceding-in-document", "1"))
        self.assertEqual(cw.locate("Book/text/Bay%20%231.xhtml")["state"], "not-found")
        self.assertEqual(cw.page_sources, ["Field Notes, handout edition A"])

    def test_proof_reports_distinct_conflicts_and_retains_uncertain_answers(self):
        cw = self.build(True)
        self.assertEqual({f["code"] for f in cw.issues},
                         {"ambiguous-label", "label-conflict", "unresolved-link", "list-only", "marker-only"})
        self.assertEqual(len(cw.lookup("1")["pages"]), 2)
        self.assertEqual(cw.lookup("2")["state"], "ambiguous")
        self.assertEqual(cw.lookup("3")["pages"][0]["status"], "marker-only")
        self.assertEqual(cw.lookup("4")["state"], "unresolved")
        self.assertEqual(cw.lookup("plate")["pages"][0]["status"], "list-only")
        self.assertEqual(cw.locate("Book/text/Bay%20%231.xhtml#p3")["pages"][0]["label"], "3")

    def test_missing_list_and_unaddressable_marker(self):
        cw = self.build(changes=[("Book/nav/pages.xhtml", 'epub:type="page-list"', 'epub:type="lot"'),
                                 ("Book/text/Opening.xhtml", 'id="iv"', "")])
        self.assertEqual(cw.lookup("iv")["state"], "unresolved")
        self.assertIsNone(cw.lookup("iv")["pages"][0]["reference"])
        self.assertEqual(cw.locate("Book/text/Opening.xhtml#preface")["pages"][0]["label"], "iv")
        self.assertIn("no-page-list", {f["code"] for f in cw.issues})

    def test_duplicate_id_destinations_do_not_pretend_to_resolve(self):
        cw = self.build(changes=[("Book/text/Opening.xhtml", 'id="preface"', 'id="iv"')])
        self.assertEqual(cw.locate("Book/text/Opening.xhtml#iv")["state"], "ambiguous")
        self.assertIn("unresolved-link", {f["code"] for f in cw.issues})
        self.assertFalse(any(p.reference for p in cw.pages if p.status == "marker-only"))

    def test_nav_order_is_independent_of_print_label_magnitude(self):
        cw = self.build(changes=[("Book/nav/pages.xhtml", '<li><a href="../text/Opening.xhtml#iv">iv</a></li>', ""),
                                 ("Book/nav/pages.xhtml", "#p2\">2</a></li>", '#p2">2</a></li><li><a href="../text/Opening.xhtml#iv">iv</a></li>')])
        self.assertEqual([p.label for p in cw.pages], ["1", "2", "iv"])
        self.assertEqual(cw.issues, [])

    def test_cfi_is_unchecked_and_unsafe_paths_are_presented_as_findings(self):
        cw = self.build(changes=[("Book/nav/pages.xhtml", "#p2\">2", "#epubcfi(/4/6)\">2"),
                                 ("Book/nav/pages.xhtml", "Opening.xhtml#iv", "Opening.xhtml%2Ffake#iv")])
        self.assertIn("unsupported-fragment", {f["code"] for f in cw.issues})
        self.assertEqual(next(p for p in cw.pages if p.status == "unchecked").label, "2")
        self.assertIn("unresolved-link", {f["code"] for f in cw.issues})
        for url in ("../escape", "https://example.org/book", "bad%ZZ", "/absolute", "a%2Fb", "a%FF"):
            with self.subTest(url=url), self.assertRaises(InputError):
                resolve("", url)
        self.assertEqual(resolve("A/B/nav", "../%E6%B5%B7%231#b%25"), ("A/海#1", "b%"))

    def test_legacy_edition_source_requires_explicit_pagination_refinement(self):
        meta = '<dc:source id="src">Printed handout B</dc:source><dc:source id="other">Translation</dc:source>'
        meta += '<meta property="source-of" refines="#src">pagination</meta>'
        cw = self.build(changes=[("Book/publication.opf", '<meta property="pageBreakSource">Field Notes, handout edition A</meta>', meta)])
        self.assertEqual(cw.page_sources, ["Printed handout B"])

    def test_cli_exports_reopen_and_distinguish_exit_states(self):
        self.build(True)
        status, output = self.command("index", "--format", "csv")
        self.assertEqual(status, 0)
        rows = list(csv.DictReader(io.StringIO(output)))
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0]["label"], "iv")
        self.assertEqual(json.loads(self.command("index", "--format", "json")[1])["pages"][0]["label"], "iv")
        self.assertEqual(self.command("audit")[0], 1)
        self.assertEqual(self.command("audit", "--fail-on", "never")[0], 0)
        for label, code in (("1", 4), ("3", 0), ("4", 5), ("10", 3)):
            self.assertEqual(self.command("page", label)[0], code)
        self.book.write_text("broken")
        code, out = self.command("audit", "--format", "json")
        self.assertEqual((code, json.loads(out)["state"]), (2, "input-error"))

    def test_xml_names_and_explicit_malformed_spine_evidence(self):
        cw = self.build(changes=[("Book/text/Bay #1.xhtml", 'id="p2"', 'xml:id="p2"'),
                                 ("Book/text/Opening.xhtml", "aria-label=\"iv\"", 'aria-labelledby="roman" title="old"'),
                                 ("Book/text/Opening.xhtml", "</body>", '<span id="roman">iv</span></body>')])
        self.assertEqual(cw.issues, [])
        cw = self.build(changes=[("Book/text/Opening.xhtml", "</body>", "")])
        self.assertIn("unreadable-spine", {f["code"] for f in cw.issues})
        self.assertEqual(cw.lookup("2")["state"], "found")
        self.assertEqual(cw.lookup("iv")["state"], "unresolved")

    def test_unknown_root_and_input_recover_cleanly(self):
        with self.assertRaises(InputError):
            self.build(changes=[("Book/publication.opf", 'version="3.0"', 'version="2.0"')])
        code, out = self.command("audit", "--format", "json")
        self.assertEqual(code, 2)
        self.assertIn("EPUB 3", json.loads(out)["error"])


if __name__ == "__main__":
    unittest.main()
