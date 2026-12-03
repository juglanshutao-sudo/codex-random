import json
from pathlib import Path
import unittest

from edge import edge_walk, eligible
from incircle import points_from

ROOT = Path(__file__).resolve().parent


class EdgeTests(unittest.TestCase):
    def test_adjacent_diagonal_decisions(self):
        pts = points_from(json.loads((ROOT/"samples/ring-edge.json").read_text()))
        result = edge_walk(pts,"x",1)
        self.assertEqual([r["filtered"] for r in result["rows"]], ["keep","tie","flip"])
        self.assertEqual([r["baseline"] for r in result["rows"]], ["tie","tie","flip"])
        for r in result["rows"]:
            self.assertFalse(r["certificates"]["incircle"]["strictly_certified"])

    def test_ineligible_concave_and_nonsimple(self):
        self.assertFalse(eligible([(0.,0.),(1.,0.),(0.2,0.2),(0.,1.)]))
        self.assertFalse(eligible([(0.,0.),(1.,1.),(0.,1.),(1.,0.)]))
