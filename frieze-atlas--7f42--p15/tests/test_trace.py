import json
import unittest
from pathlib import Path

from frieze import Invalid, solve
from tracing import trace


class ChordProofCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1]/"examples"/"decagon.json"
        cls.doc = solve(json.loads(path.read_text()))

    def test_trace_largest_chord_and_seam(self):
        lines = trace(self.doc, "F", "A")
        self.assertIn("F[5,6] = 34", lines)
        self.assertIn("F[5,1] = 34", lines)
        self.assertIn("13 + 21 = 34", lines)
        self.assertIn("= 34", lines.splitlines()[-1])
        for start in self.doc["vertices"]:
            for end in self.doc["vertices"]:
                trace(self.doc, start, end)

    def test_boundary_and_vertex(self):
        self.assertIn("Edge A — J gives J = 1", trace(self.doc, "A", "J"))
        self.assertIn("Reverse  F[10,1] = 0", trace(self.doc, "A", "A"))
        with self.assertRaises(Invalid) as caught:
            trace(self.doc, "A", "not-a-vertex")
        self.assertEqual(caught.exception.details["error"], "trace_endpoint")
