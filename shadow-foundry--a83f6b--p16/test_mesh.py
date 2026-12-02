from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from mesh import surface_obj
from inspect_obj import inspect

ROOT = Path(__file__).parent


class MeshTests(unittest.TestCase):
    def test_adjacent_unit_voxels(self):
        cells = {(0, 0, 0), (1, 0, 0)}
        report = inspect(surface_obj(cells), (2, 1, 1))
        self.assertEqual(report["faces"], 10)
        self.assertEqual(report["vertices"], 12)
        self.assertEqual(report["enclosed_voxels"], 2)
        self.assertTrue(report["closed_two_manifold"])
        self.assertEqual(report["projections"], dict(front=["##"], right=["#"], top=["##"]))

    def test_inverted_cube_rejected(self):
        data = surface_obj({(0, 0, 0)})
        altered = [" ".join(["f", *line.split()[:0:-1]]) if line.startswith("f ") else line for line in data.splitlines()]
        with self.assertRaises(ValueError):
            inspect("\n".join(altered), (1, 1, 1))

    def test_corner_contact_is_nonmanifold(self):
        report = inspect(surface_obj({(0, 0, 0), (1, 1, 1)}), (2, 2, 2))
        self.assertFalse(report["closed_two_manifold"])
        self.assertEqual(report["nonmanifold_vertices"], 1)

    def test_bundle(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "export"
            args = [sys.executable, str(ROOT / "foundry.py"), str(ROOT / "examples/tide-gate-conflict.json"), str(target)]
            outcome = subprocess.run(args, capture_output=True)
            self.assertEqual(outcome.returncode, 3, outcome.stderr)
            report = json.loads((target / "report.json").read_text())
            self.assertEqual(report["unsupported"][0]["axis"], "z")
            self.assertEqual(report["status"], "incompatible")
            self.assertTrue(report["mesh"]["closed_two_manifold"])
            self.assertIn("<svg", (target / "proof.svg").read_text())
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)
