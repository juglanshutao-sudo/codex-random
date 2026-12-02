import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from hull import carve, VIEWS
from repair import choices, support
from test_oracle import CELLS, masks, rays

ROOT = Path(__file__).parent


class RepairTests(unittest.TestCase):
    def test_depth_specific_drawings(self):
        source = json.loads((ROOT/"examples/tide-gate-conflict.json").read_text())
        hull = carve(source)
        options = choices(source, hull, "top", 3, 3)
        self.assertEqual([o["depth"] for o in options], [0, 1, 3, 4, 2])
        revised, record = support(source, hull, "top", 3, 3, 0)
        self.assertEqual(record["cell_xyz"], [3, 0, 0])
        self.assertEqual(record["added_ink"], [dict(view="front", row=4, column=3)])
        result = carve(revised)
        self.assertFalse(result.missing)
        self.assertEqual(result.cells-hull.cells, {(3,0,0), (3,3,0)})
        self.assertEqual(source["front"][-1], "##...##")

    def test_all_orientations_and_depths(self):
        # Each isolated black pixel in an otherwise white drawing has two possible
        # support voxels. Independently project either voxel to get the exact edits.
        for bit in range(12):
            drawing = masks(1 << bit)
            hull = carve(drawing)
            view, row, col = VIEWS[bit//4], bit%4//2, bit%2
            for cell in (xyz for xyz in CELLS if bit in rays(xyz)):
                depth = cell[(1,0,2)[bit//4]]
                revised, record = support(drawing, hull, view, row, col, depth)
                self.assertEqual(record["cell_xyz"], list(cell))
                self.assertEqual(revised, masks(sum(1 << ray for ray in rays(cell))))
                self.assertEqual(carve(revised).cells, {cell})

    def test_independent_conflict_survives_one_edit(self):
        source = dict(front=["#.",".#"], right=["..",".."], top=["..",".."])
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            drawing = folder/"double.json"
            drawing.write_text(json.dumps(source))
            result = subprocess.run([sys.executable, str(ROOT/"foundry.py"), str(drawing), str(folder/"first"),
                                     "--support", "front", "0", "0", "0"], capture_output=True)
            self.assertEqual(result.returncode, 3)
            report = json.loads((folder/"first/report.json").read_text())
            self.assertEqual(report["revision"]["unsupported_before"], 2)
            self.assertEqual(report["revision"]["unsupported_after"], 1)
            self.assertEqual(report["unsupported"][0]["row"], 1)

    def test_cli_bundle_keeps_input_and_replays(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)/"result"
            cmd = [sys.executable, str(ROOT/"foundry.py"), str(ROOT/"examples/tide-gate-conflict.json")]
            choice = subprocess.run(cmd+["--choices", "top", "3", "3"], capture_output=True, text=True)
            self.assertEqual(choice.returncode, 0, choice.stderr)
            self.assertIn("z=2", choice.stdout)
            result = subprocess.run(cmd+[str(output), "--support", "top", "3", "3", "0"], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads((output/"report.json").read_text())
            self.assertEqual(report["revision"]["added_voxels"], 2)
            self.assertFalse(report["unsupported"])
            self.assertEqual(report["mesh"]["enclosed_voxels"], 62)
            self.assertEqual(json.loads((output/"original.json").read_text()), json.loads(Path(cmd[-1]).read_text()))
            replay = subprocess.run([*cmd[:2], str(output/"input.json"), str(Path(tmp)/"replay")], capture_output=True)
            self.assertEqual(replay.returncode, 0)
            self.assertEqual((output/"hull.obj").read_bytes(), (Path(tmp)/"replay/hull.obj").read_bytes())
            for tail in [["--choices","top","3","0"], [str(Path(tmp)/"bad"),"--support","top","3","3","5"]]:
                self.assertEqual(subprocess.run(cmd+tail,capture_output=True).returncode,2)
            self.assertFalse((Path(tmp)/"bad").exists())
