import json
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from test_cli import run


class InputBoundaries(unittest.TestCase):
    def test_diagnose_ancestry_cycle_with_witness(self):
        got = json.loads(run("path","examples/ancestry-cycle.ged","A","C","--json").stdout)
        self.assertEqual(got["distance"], 1)
        issues = [d for d in got["diagnostics"] if d["code"] == "ancestry_cycle"]
        self.assertEqual(len(issues), 1)
        for ident in ("@A@", "@B@", "@C@"):
            self.assertIn(ident, issues[0]["detail"])
        self.assertEqual(issues[0]["line"], 21)

    def test_invalid_input_rejected(self):
        for data in (b"", b"\xff", b"0 @I@ INDI\n0 @I@ INDI\n",
                     b"0 @I@ INDI\n2 NAME Jump\n",b"text"):
            with self.subTest(data=data), TemporaryDirectory() as directory:
                file = Path(directory) / "input.ged"
                file.write_bytes(data)
                proc = run("audit",str(file))
                self.assertEqual(proc.returncode, 2)
                self.assertNotIn("Traceback",proc.stderr)

    def test_empty_person_index(self):
        proc = run("people","examples/upstream/xref-case.ged","--json")
        self.assertEqual(json.loads(proc.stdout)["people"],{})

    def test_conflicting_pedigrees_visible(self):
        with TemporaryDirectory() as directory:
            file = Path(directory) / "input.ged"
            file.write_text("0 @P@ INDI\n1 FAMS @F@\n0 @C@ INDI\n1 FAMC @F@\n"
                            "2 PEDI BIRTH\n2 PEDI FOSTER\n0 @F@ FAM\n1 HUSB @P@\n1 CHIL @C@\n")
            got = json.loads(run("path",str(file),"P","C","--json").stdout)
            self.assertEqual(got["paths"][0][0]["pedigree"], "BIRTH / FOSTER")
            self.assertIn("conflicting_pedigree",[d["code"] for d in got["diagnostics"]])
