import unittest

from model import parse, read_json
from replay import verify
from storage import minimize


class StorageTests(unittest.TestCase):
    def test_dedicated_slots(self):
        graph = parse(read_json("examples/batching.json"))
        proof, stats = minimize(graph)
        self.assertEqual(stats["priority_slots"], 10)
        self.assertEqual(stats["status"], "exact")
        self.assertEqual((stats["lower"], stats["upper"]), (6, 6))
        self.assertEqual(proof["peaks"], {"samples": 4, "blocks": 2})
        verify(graph, proof)

    def test_limit_one_prefix(self):
        graph = parse(read_json("examples/batching.json"))
        proof, stats = minimize(graph, 1)
        self.assertEqual(stats["status"], "prefix_limit")
        self.assertEqual(stats["prefixes"], 1)
        self.assertLessEqual(stats["lower"], 6)
        self.assertGreaterEqual(stats["upper"], 6)
        self.assertEqual(stats["upper"], sum(proof["peaks"].values()))
        verify(graph, proof)

    def test_unavailable(self):
        for name in ("short", "conflict"):
            graph = parse(read_json("examples/" + name + ".json"))
            proof, stats = minimize(graph)
            self.assertEqual(stats["status"], "no_period")
            verify(graph, proof)

    def test_period_outside_exact_profile(self):
        graph = parse(dict(actors=["A", "B"], channels=[
            dict(name="x", src="A", dst="B", prod=33, cons=34)]))
        proof, stats = minimize(graph)
        self.assertEqual(stats["status"], "length_limit")
        self.assertEqual(stats["prefixes"], 0)
        verify(graph, proof)
