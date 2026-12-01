import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citation_hop import audit, InputError


def cite(*ids):
    return {"t": "Cite", "c": [[{"citationId": k, "citationPrefix": [], "citationSuffix": [],
                                 "citationMode": {"t": "NormalCitation"},
                                 "citationNoteNum": 0, "citationHash": 0} for k in ids], []]}


def document(*inlines, meta=None):
    return {"pandoc-api-version": [1, 23, 1], "meta": meta or {},
            "blocks": [{"t": "Para", "c": list(inlines)}]}


def refs(*keys):
    return [{"id": key, "type": "report"} for key in keys]


def follow(obj, path):
    for segment in path[1:].split("/"):
        key = segment.replace("~1", "/").replace("~0", "~")
        obj = obj[int(key) if isinstance(obj, list) else key]
    return obj


class ManuscriptTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.doc, self.lib = self.d / "draft.json", self.d / "refs.json"

    def check(self, doc, bibliography):
        self.doc.write_text(json.dumps(doc))
        self.lib.write_text(json.dumps(bibliography))
        return audit(self.doc, [self.lib])

    def cli(self, *flags):
        return subprocess.run([sys.executable, str(ROOT / "citation_hop.py"), self.doc, self.lib, *flags],
                              capture_output=True, text=True)

    def test_sample_occurrences_and_definitions_resolve(self):
        s = ROOT / "samples"
        report = audit(s / "manuscript.json", [s / "library.json", s / "merge.json"])
        self.assertEqual(["harbor-2024"], report["missing"])
        self.assertEqual(["archived-dune"], report["unused"])
        self.assertEqual(["transect-2018"], report["duplicates"])
        self.assertEqual(2, len(report["definitions"]["transect-2018"]))
        self.assertEqual(5, len(report["occurrences"]))
        note = [o["pointer"] for o in report["occurrences"] if o["id"] == "harbor-2024"]
        self.assertEqual(2, len(set(note)))
        for item in report["occurrences"]:
            self.assertEqual(item["id"], follow(json.loads(Path(item["file"]).read_text()), item["pointer"]))
        for key, positions in report["definitions"].items():
            for pos in positions:
                self.assertEqual(key, follow(json.loads(Path(pos["file"]).read_text()), pos["pointer"]))

    def test_wildcard_scoped_to_nocite_and_still_checks_explicit_keys(self):
        doc = document(cite("unknown"), meta={"nocite": {"t": "MetaInlines", "c": [cite("*", "absent")]}})
        report = self.check(doc, refs("uncited"))
        self.assertTrue(report["wildcard"])
        self.assertEqual([], report["unused"])
        self.assertEqual(["absent", "unknown"], report["missing"])
        report = self.check(document(cite("*")), refs("uncited"))
        self.assertEqual(["*"], report["missing"])
        self.assertEqual(["uncited"], report["unused"])

    def test_metadata_key_escaping_and_occurrences_inside_affixes(self):
        inner = cite("source")
        outer = cite("surrounding")
        outer["c"][0][0]["citationSuffix"] = [inner]
        doc = document(outer, meta={"role/phase~1": {"t": "MetaInlines", "c": [inner]}})
        report = self.check(doc, refs("source", "surrounding"))
        self.assertEqual(["metadata", "body", "body"], [o["role"] for o in report["occurrences"]])
        self.assertTrue(report["occurrences"][0]["pointer"].startswith("/meta/role~1phase~01"))
        self.assertEqual(["source", "surrounding", "source"],
                         [follow(doc, o["pointer"]) for o in report["occurrences"]])

    def test_metastr_and_code_do_not_activate_wildcard(self):
        doc = document({"t": "Code", "c": [["", [], []], "@key"]},
                       meta={"nocite": {"t": "MetaString", "c": "@*"}})
        report = self.check(doc, refs("key"))
        self.assertFalse(report["wildcard"])
        self.assertEqual([], report["occurrences"])
        self.assertEqual(["key"], report["unused"])

    def test_integer_ids_case_and_invalid_values(self):
        report = self.check(document(cite("42", "Ab")), refs(42.0, "42", "ab"))
        self.assertEqual(["42"], report["duplicates"])
        self.assertEqual(["Ab"], report["missing"])
        self.assertEqual(["ab"], report["unused"])
        for key in (None, False, 4.2, 2**63, [], {}):
            with self.subTest(key=key), self.assertRaisesRegex(InputError, "/0/id"):
                self.check(document(), refs(key))

    def test_cli_exit_and_no_clobber(self):
        self.check(document(), refs("unused"))
        self.assertEqual(0, self.cli().returncode)
        self.assertEqual(1, self.cli("--strict-unused").returncode)
        target = self.d / "report.json"
        self.assertEqual(0, self.cli("--format", "json", "-o", target).returncode)
        previous = target.read_bytes()
        self.assertEqual(["unused"], json.loads(previous)["unused"])
        self.assertEqual(2, self.cli("-o", target).returncode)
        self.assertEqual(previous, target.read_bytes())
        original = self.lib.read_bytes()
        self.assertEqual(2, self.cli("-o", self.lib).returncode)
        self.assertEqual(original, self.lib.read_bytes())

    def test_physical_library_counted_once(self):
        self.check(document(cite("used")), refs("used"))
        alias = self.d / "alias.json"
        alias.symlink_to(self.lib)
        hard_link = self.d / "hard-link.json"
        os.link(self.lib, hard_link)
        report = audit(self.doc, [self.lib, self.lib, alias, hard_link])
        self.assertEqual(report["duplicates"], [])
        self.assertEqual(report["libraries"], [str(self.lib)])
        another = self.d / "separate.json"
        another.write_bytes(self.lib.read_bytes())
        self.assertEqual(audit(self.doc, [self.lib, another])["duplicates"], ["used"])

    def test_invalid_input_outputs_nothing(self):
        self.check(document(), [])
        for text in ['["unterminated', '{"data":[]}', '[{"type":"book","id":"x","id":"y"}]', '[{"id":NaN}]']:
            with self.subTest(text=text):
                self.lib.write_text(text)
                target = self.d / "new.json"
                result = self.cli("--format", "json", "-o", target)
                self.assertEqual(2, result.returncode)
                self.assertIn(str(self.lib), result.stderr)
                self.assertEqual("", result.stdout)
                self.assertFalse(target.exists())

    def test_malformed_document_rejected(self):
        bad = document(cite("a"))
        bad["blocks"][0]["c"][0]["c"] = [{}]
        with self.assertRaisesRegex(InputError, "expected Cite"):
            self.check(bad, [])
        for doc in ({}, [], document(meta={"references": {"t":"MetaList","c":[{"t":"MetaMap","c":{}}]}}),
                    dict(document(), blocks=["Para"]), dict(document(), meta={"a":2})):
            with self.subTest(doc=doc), self.assertRaises(InputError):
                self.check(doc, [])

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc needed for live integration")
    def test_fresh_pandoc_ast(self):
        s = ROOT / "samples"
        subprocess.run(["pandoc", "-f", "markdown+citations", "-t", "json", s / "manuscript.md",
                        "-o", self.doc], check=True)
        current = audit(self.doc, [s / "library.json"])
        saved = audit(s / "manuscript.json", [s / "library.json"])
        self.assertEqual([(i["role"], i["id"]) for i in saved["occurrences"]],
                         [(i["role"], i["id"]) for i in current["occurrences"]])
        self.assertEqual(saved["unused"], current["unused"])
        self.assertEqual(saved["missing"], current["missing"])


if __name__ == "__main__":
    unittest.main()
