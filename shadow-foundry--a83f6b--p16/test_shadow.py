import json
from pathlib import Path
import unittest

from hull import carve

HERE = Path(__file__).parent

def tide_gate():
    return json.loads((HERE / "examples/tide-gate.json").read_text())

class CarvingTests(unittest.TestCase):
    def test_gate_layers(self):
        result = carve(tide_gate())
        self.assertEqual([sum(y == layer for _, y, _ in result.cells) for layer in range(4)], [8, 12, 16, 24])
        self.assertEqual(result.missing, [])
        self.assertEqual(result.projected, {view: tide_gate()[view] for view in ("front", "right", "top")})

    def test_disjoint_height_witness(self):
        drawing = json.loads((HERE / "examples/tide-gate-conflict.json").read_text())
        result = carve(drawing)
        self.assertEqual(len(result.cells), 60)
        self.assertEqual(result.missing, [
            {"view": "top", "row": 3, "column": 3, "axis": "z", "permitted": {"front": [3, 4], "right": [0, 1]}}
        ])

if __name__ == "__main__":
    unittest.main()
