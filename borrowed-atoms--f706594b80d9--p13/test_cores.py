from copy import deepcopy
import json
import subprocess
import sys
import unittest

from core import make_core, verify_core
from syntax import problem
from validate_cores import CASES, ROOT, compare


class CoreEvidence(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / "examples/cores/borrowed-name.nom").read_text()
        self.goals = problem(self.text)
        self.data = make_core(self.goals, self.text)

    def test_exhaustive_subset_comparison(self):
        for label, source, expected in CASES:
            with self.subTest(label=label):
                compare(label, source, expected)

    def test_exact_source_lines_with_comments_and_whitespace(self):
        members = self.data["members"]
        self.assertEqual([r["line"] for r in members], [4, 5, 6])
        self.assertEqual(members[0]["text"], self.text.splitlines()[3])
        self.assertIn("//", members[0]["text"])

    def test_refutation_witness_members_source_and_types_are_checked(self):
        for field in ["text", "line", "witness", "domain", "injection", "trace", "member", "source"]:
            d = deepcopy(self.data)
            first = d["members"][0]
            if field == "text":
                first["text"] = first["text"].strip() + " "
            elif field == "line":
                first["line"] = True
            elif field == "witness":
                first["witness_if_deleted"]["X"] = "b"
            elif field == "domain":
                del first["witness_if_deleted"]["Y"]
            elif field == "injection":
                first["witness_if_deleted"]["Y"] = "x\nQ := a"
            elif field == "trace":
                d["refutation"]["trace"].pop()
            elif field == "member":
                d["members"].pop()
            else:
                d["source_sha256"] = "0" * 64
            with self.subTest(field=field):
                self.assertFalse(verify_core(self.goals, self.text, d)[0])

    def test_ground_singleton_and_variable_disappears(self):
        for src, name in [("a # a", None), ("X = branch(X)", "X")]:
            d = make_core(problem(src), src)
            witness = d["members"][0]["witness_if_deleted"]
            self.assertEqual(set(witness), {name} if name else set())
            self.assertTrue(verify_core(problem(src), src, d)[0])

    def test_alternative_ground_witness(self):
        d = deepcopy(self.data)
        # Removing the final equation accepts any Y with b fresh.
        d["members"][2]["witness_if_deleted"] = {"X": "c", "Y": "c"}
        self.assertTrue(verify_core(self.goals, self.text, d)[0])

    def test_satisfiable_witness_checked(self):
        source = "[a]X = [b]b"
        goals = problem(source)
        d = make_core(goals, source)
        self.assertEqual(d["status"], "satisfiable")
        d["witness"]["X"] = "b"
        self.assertFalse(verify_core(goals, source, d)[0])

    def test_cli_roundtrip_and_legacy_bytes(self):
        for filename, status in [("examples/cores/borrowed-name.nom", 1), ("examples/rebind.nom", 0)]:
            cmd = [sys.executable, "-B", "atoms.py"]
            output = subprocess.run(cmd + ["core", filename, "--json"], cwd=ROOT, capture_output=True)
            self.assertEqual(output.returncode, status, output.stderr)
            replay = subprocess.run(cmd + ["replay", filename, "-"], cwd=ROOT, input=output.stdout, capture_output=True)
            self.assertEqual(replay.returncode, 0, replay.stderr)
        for name in ["rebind", "late-conflict"]:
            command = [sys.executable, "-B", "atoms.py", "solve", f"examples/{name}.nom", "--json"]
            result = subprocess.run(command, cwd=ROOT, capture_output=True)
            self.assertEqual(result.stdout, (ROOT / f"examples/{name}.certificate.json").read_bytes())
