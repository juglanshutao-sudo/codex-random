import json
import tempfile
import unittest
from pathlib import Path

from test_cli import ROOT, run


class ReviewCases(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "case.ged"
        self.mixed = (ROOT / "examples/mixed.ged").read_text()

    def result(self, text, cmd="path", ids=("C", "U")):
        self.path.write_bytes(text.encode("utf-8"))
        p = run(cmd, str(self.path), *ids, "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_gedcom_physical_lines_and_unicode_payload(self):
        text = self.mixed.replace("1 NAME Lan /Wu/", "1 NAME Lan /Wu/\n1 NOTE alpha\u2028beta")
        for eol in ("\r","\r\n","\n"):
            with self.subTest(eol=eol):
                report = self.result(text.replace("\n", eol))
                edge = report["paths"][0][0]
                self.assertEqual(edge["citations"][0]["line"], 13)
                for item in edge["evidence"]:
                    self.assertEqual(item["text"], text.split("\n")[item["line"]-1])

    def test_unresolved_and_wrong_target_citation_preserve_relationship(self):
        for target, code in (("@T@", "citation_wrong_type"),("@MISSING@", "citation_unresolved")):
            with self.subTest(target=target):
                report = self.result(self.mixed.replace("2 SOUR @S@", "2 SOUR " + target))
                edge = report["paths"][0][0]
                self.assertEqual((edge["pedigree"],edge["citations"]), ("ADOPTED", []))
                self.assertEqual([(d["line"],d["text"],d["code"]) for d in report["diagnostics"]],
                                 [(12,"2 SOUR "+target,code)])

    def test_anonymous_records_counted_and_isolated(self):
        text = self.mixed.replace("0 TRLR", "0 INDI\n1 NAME No /Links/\n0 FAM\n0 TRLR")
        report = self.result(text)
        self.assertEqual(report["distance"], 1)
        self.assertEqual(report["anonymous_records"], [
            {"line":43,"tag":"INDI","name":"No /Links/"},{"line":45,"tag":"FAM","name":""}])
        audit = self.result(text, "audit", ())
        self.assertEqual((audit["people"],audit["families"]), (8,3))
        people = self.result(text, "people", ())["people"]
        self.assertEqual(len(people), 7)
