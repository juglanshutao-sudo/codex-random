import json
import unittest
from test_cli import ROOT, run


class SourceEvidence(unittest.TestCase):
    def test_multiple_families_roles_and_archival_rows(self):
        file = "examples/adoption-sources.ged"
        rows = (ROOT / file).read_text().split("\n")
        expected = {
            "A": [],
            "B": [("@S1@","5",[8,9,10,11,12,41,42])],
            "D": [("@S2@","8",[13,14,15,16,17,43,44])],
            "E": [("@S3@","12",[20,21,22,23,24,45,46])],
        }
        for parent, matched in expected.items():
            with self.subTest(parent=parent):
                report = json.loads(run("path",file,"C",parent,"--json").stdout)
                edge = report["paths"][0][0]
                self.assertEqual([c["source"] for c in edge["citations"]],[m[0] for m in matched])
                self.assertEqual([(d["code"],d["line"]) for d in report["diagnostics"]],
                                 [("citation_unresolved",18)])
                for citation, (_, page, lines) in zip(edge["citations"],matched):
                    self.assertEqual(citation["page"], page)
                    self.assertEqual(citation.get("evidence"), [
                        {"line":n,"text":rows[n-1]} for n in lines])
