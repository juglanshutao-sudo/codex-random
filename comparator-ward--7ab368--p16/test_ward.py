import itertools
import json
import os
import concurrent.futures
from unittest.mock import patch
import ward
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLI = HERE / "ward.py"
TUTORIAL = HERE / "examples" / "01-middle.json"


def invoke(*args):
    return subprocess.run([sys.executable, str(CLI), *map(str, args)],
                          capture_output=True, text=True)


class WardTest(unittest.TestCase):
    def test_missing_middle(self):
        result = invoke("inspect", TUTORIAL)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["failed"], 4)
        self.assertEqual(report["first_witness"], "0101")

    def test_submission_and_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            cert = Path(tmp) / "cert.json"
            result = invoke("submit", TUTORIAL, "0101", "M=2", "--save", cert)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(invoke("verify", TUTORIAL, cert).returncode, 0)
            doc = json.loads(cert.read_text())
            doc["repaired"]["layers"][0] = []
            cert.write_text(json.dumps(doc))
            self.assertNotEqual(invoke("verify", TUTORIAL, cert).returncode, 0)

    def test_save_keeps_source_files_and_occupied_destinations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "puzzle.json"
            source.write_bytes(TUTORIAL.read_bytes())
            existing = root / "ticket.json"
            existing.write_bytes(b"prior ticket")
            symlink = root / "alias.json"
            symlink.symlink_to(source)
            hardlink = root / "hardlink.json"
            os.link(source, hardlink)
            for target in (source, existing, symlink, hardlink, root / "absent" / "out"):
                out = invoke("submit", source, "0101", "M=2", "--save", target)
                self.assertEqual(out.returncode, 2, out.stdout)
            self.assertEqual(source.read_bytes(), TUTORIAL.read_bytes())
            self.assertEqual(existing.read_bytes(), b"prior ticket")
            self.assertEqual(list(root.glob(".ward-*")), [])

    def test_failed_flush_and_concurrent_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cert = root / "ticket.json"
            with patch.object(ward.os, "fsync", side_effect=OSError("full")):
                with self.assertRaises(OSError):
                    ward.save_ticket(cert, {"doc":1})
            self.assertEqual(list(root.iterdir()), [])
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(invoke, "submit", TUTORIAL, "0101", "M=2",
                                       "--save", cert) for _ in range(2)]
                self.assertEqual(sorted(f.result().returncode for f in futures), [0, 2])
            self.assertEqual(invoke("verify", TUTORIAL, cert).returncode, 0)

    def test_requires_original_failure(self):
        r = invoke("submit", TUTORIAL, "0001", "M=2")
        self.assertEqual(r.returncode, 2)
        self.assertIn("见证", r.stderr)

    def test_exact_negative_and_duplicate_replay(self):
        r = invoke("trace", TUTORIAL, "0.0000000000000000001,8,-9,8")
        self.assertEqual(r.returncode, 0, r.stderr)
        doc = json.loads(r.stdout)
        self.assertEqual(doc["output"], ["-9", "8", "1E-19", "8"])
        self.assertEqual(doc["binary_witness"]["input"], "0101")

    def test_budget_diagnosis_vs_scalar(self):
        from exam import wrong
        p = ward.puzzle(HERE / "examples" / "04-short.json")
        d = ward.solve(p, explain=True)["diagnosis"]
        self.assertEqual(d["extra_budget_required"], 1)
        self.assertEqual(d["minimum_budget_for_given_slots"], 2)
        candidate = d["closest_within_budget"]
        layers = ward.materialize(p, candidate["changes"])
        wrong_rows = [r for r in itertools.product((0,1),repeat=5) if wrong(r,layers)]
        self.assertEqual(wrong_rows, [(1,0,0,0,0)])
        self.assertEqual(candidate["counterexample_trace"][-1], [0,0,0,1,0])
        p["slots"].pop("B")
        d = ward.solve(p, explain=True)["diagnosis"]
        self.assertIsNone(d["minimum_budget_for_given_slots"])
        self.assertIsNone(d["extra_budget_required"])
        self.assertGreater(d["closest_within_budget"]["failed"], 0)

    def test_search_counts(self):
        r = invoke("solve", TUTORIAL)
        self.assertEqual(r.returncode, 0, r.stderr)
        doc = json.loads(r.stdout)
        self.assertEqual(doc["minimum_edits"], 1)
        self.assertEqual(doc["solutions"], 1)
        self.assertEqual(doc["enumerated"], 4)


if __name__ == "__main__":
    unittest.main()
