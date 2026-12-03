import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from graphcanon import mapped_triple
from nameless import analyze, compare
from nt_subset import parse

BASE = Path(__file__).resolve().parent


class NamelessTests(unittest.TestCase):
    def canon(self, text):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "input.nt")
            path.write_text(text, encoding="utf-8")
            return analyze(path, 10000)

    def test_w3c_witness_and_lines(self):
        a = BASE / "examples/w3c-diamond.nt"
        b = BASE / "examples/w3c-diamond-relabeled.nt"
        left, right = analyze(a, 1), analyze(b, 1)
        report = compare(left, right)
        self.assertEqual(report["status"], "equivalent")
        with a.open() as f, b.open() as g:
            self.assertEqual({mapped_triple(t, report["left_to_right"]) for t in parse(f)}, set(parse(g)))
        self.assertEqual(right["source_lines"], [[1], [2], [4], [3]])

    def test_terms(self):
        data = r'''_:x <urn:p> "A\u0022\n#中"@EN-us .
_:x <urn:p> "A\"\n#中"@en-US . # same
_:x <urn:p> "_:x"^^<http://www.w3.org/2001/XMLSchema#string> .
_:x <urn:p> "_:x" .
'''
        result = self.canon(data)
        self.assertEqual(result["triples"], 2)
        self.assertEqual(result["source_lines"], [[1, 2], [3, 4]])
        self.assertIn('"_:x"', result["canonical"])
        self.assertEqual(self.canon(result["canonical"])["canonical"], result["canonical"])

    def test_lexical_identity(self):
        start = '<urn:s> <urn:p> '
        pairs = [('"01"^^<urn:int>', '"1"^^<urn:int>'), ('"x"@en', '"x"@fr'),
                 ('"é"', '"e\u0301"'), ('<urn:a%41>', '<urn:aA>'), ('"_:x"', '_:x')]
        for a, b in pairs:
            with self.subTest(a=a):
                result = compare(self.canon(start+a+' .'), self.canon(start+b+' .'))
                self.assertEqual(result["status"], "different")

    def test_role_and_predicate(self):
        a = self.canon('<urn:root> <urn:p> _:x .')
        for changed in ['_:x <urn:p> <urn:root> .', '<urn:root> <urn:q> _:x .']:
            self.assertEqual(compare(a, self.canon(changed))["status"], "different")

    def test_empty(self):
        self.assertEqual(self.canon('# only a comment\n')["canonical"], "")

    def test_errors(self):
        obj_errors = ['"hi"@', '"hi"@zh-Hant', r'"\uDEAD"', r'"\U00110000"', '<relative>',
                      '<urn:a%X0>', '<urn:a##b>', '<urn:a[b>', r'"\x00"',
                      '"x"^^<http://www.w3.org/1999/02/22-rdf-syntax-ns#langString>']
        bad = ['_:x <urn:p> '+term+' .' for term in obj_errors]
        bad += ['_:x _:p _:y .', '_:x <urn:p> _:y <urn:graph> .', '_:x <urn:p> "open .']
        for row in bad:
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, "line 2"):
                parse(io.StringIO("# header\n"+row))

    def test_cli_exports_and_exit_codes(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", str(BASE / "nameless.py"), *args],
                                  capture_output=True)
        with tempfile.TemporaryDirectory() as d:
            ring = Path(d, "ring.nt")
            dest = Path(d, "result.nt")
            ring.write_text("_:a <urn:p> _:b .\n_:b <urn:p> _:a .\n")
            dest.write_bytes(b"preserve")
            self.assertEqual(run("canon",ring,"--budget","2","--format","nt","-o",dest).returncode, 3)
            self.assertEqual(dest.read_bytes(), b"preserve")
            res = run("compare",ring,ring,"--budget","2")
            self.assertEqual(res.returncode, 3)
            self.assertNotIn("left_to_right", json.loads(res.stdout))
            self.assertNotIn("canonical",json.loads(res.stdout)["left"])
            self.assertEqual(run("canon",ring,"--format","nt","-o",dest).returncode, 0)
            self.assertEqual(run("compare",dest,ring).returncode, 0)
            self.assertEqual(run("compare",BASE/"examples/w3c-diamond.nt",ring).returncode, 1)
            self.assertEqual(run("canon",ring,"-o",ring).returncode, 2)
            ring.write_bytes(b"invalid \xff")
            self.assertEqual(run("canon",ring).returncode, 2)


if __name__ == "__main__":
    unittest.main()
