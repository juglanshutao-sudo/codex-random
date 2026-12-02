import importlib.util
import unittest
from pathlib import Path


class Core(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("needle"), "Needle model is missing")
        import needle
        self.n = needle

    def model(self):
        return self.n.fit([{"id": "shift", "links": [
            {"s": ["a" * i], "t": ["b" * (2*i)]} for i in range(10, 50)
        ] + [{"s": ["ab"], "t": ["xx", "xx"]}]}])

    def test_fitted_parameters_reflect_observations(self):
        m = self.model()
        self.assertAlmostEqual(m["ratio"], 2)
        self.assertGreater(m["priors"]["1:1"], m["priors"]["1:2"])
        self.assertGreater(m["priors"]["1:2"], m["priors"]["2:1"])

    def test_infers_split_and_supplies_second_path(self):
        m = self.model()
        r = self.n.align(["a"*30, "b"*10], ["c"*30, "d"*30, "e"*20], m)
        self.assertEqual([x["span"] for x in r["links"]], [[0,1,0,2], [1,2,2,3]])
        self.assertGreaterEqual(r["alternative"]["cost"], r["cost"])
        self.assertNotEqual(r["alternative"]["spans"], [x["span"] for x in r["links"]])
        self.assertTrue(all(0 < x["posterior"] <= 1 for x in r["links"]))

    def test_review_anchor_forces_decision(self):
        src, tgt = ["aa", "bb"], ["ww", "xx", "yy"]
        m = self.model()
        result = self.n.align(src, tgt, m, [[0, 1, 0, 1]])
        self.assertEqual(result["links"][0]["status"], "locked")
        self.assertEqual(result["links"][0]["span"], [0,1,0,1])
        with self.assertRaises(ValueError):
            self.n.align(src, tgt, m, [[1,2,1,2], [0,1,0,1]])

    def test_gap_only_has_single_path(self):
        r = self.n.align([], ["xx", "yyy"], self.model())
        self.assertIsNone(r["alternative"])
        self.assertEqual([l["span"] for l in r["links"]], [[0,0,0,1], [0,0,1,2]])


if __name__ == "__main__":
    unittest.main()
