import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


def export(file, block, tag):
    return subprocess.run([sys.executable, ROOT / "star_ledger.py", ROOT / "samples" / file,
                           "--column", block, tag], capture_output=True, text=True)


class ColumnAudit(unittest.TestCase):
    def test_original_bytes_on_real_sample_and_multiline(self):
        for name, block, tag, n in [("NA.cif", "na", "_PDBX_CHEM_COMP_DESCRIPTOR.descriptor", 7),
                                    ("survey.cif", "SURVEYS", "_atom_site_note", 3)]:
            with self.subTest(file=name):
                proc = export(name, block, tag)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                view = json.loads(proc.stdout)
                original = (ROOT / "samples" / name).read_bytes()
                self.assertEqual(view["source_sha256"], hashlib.sha256(original).hexdigest())
                self.assertEqual(len(view["entries"]), n)
                for row, item in enumerate(view["entries"], 1):
                    self.assertEqual(item["row"], row)
                    self.assertFalse(item["partial_row"])
                    a, b = item["cell"]["bytes"]
                    self.assertEqual(original[a:b].decode("ascii"), item["source_text"])
                if name == "survey.cif":
                    self.assertEqual(view["entries"][2]["source_text"], "'.'")
                    self.assertIsNone(view["entries"][2]["cell"]["missing"])

    def test_partial_position_and_ambiguity(self):
        for tag, expected in [("_b", "5"), ("_c", None)]:
            proc = export("damaged.cif", "fault", tag)
            self.assertEqual(proc.returncode, 1)
            last = json.loads(proc.stdout)["entries"][-1]
            self.assertTrue(last["partial_row"])
            self.assertEqual(last.get("source_text"), expected)
        for block, tag in [("fault", "_a"), ("fault", "_after"), ("absent", "_b"), ("fault", "_unknown")]:
            proc = export("damaged.cif", block, tag)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("Selection error", proc.stderr)
            self.assertEqual(proc.stdout, "")
