import unittest
from gauge import classify, local, constrain

class GaugeTests(unittest.TestCase):
    def test_decreasing_read_multiple_paths(self):
        self.assertEqual(local(96, 3, 100, 209), (7, 207))
        self.assertEqual(classify(local(96, 3, 100, 6)), "inconsistent")

    def test_boundary(self):
        self.assertEqual(local(19, 19, 100, 99), (0, 0))
        self.assertEqual(local(19, 19, 100, 100), (0, 100))

    def test_marginal_correlations(self):
        choices = [(6, 106), (4, 104)]
        self.assertEqual(constrain(choices, 100, 110), choices)
        self.assertEqual(constrain(choices, 100, 210), [(106, 106), (104, 104)])
        self.assertEqual(constrain(choices, 100, 11), [None, None])


class InputAndFailureTests(unittest.TestCase):
    def spec(self):
        return {"modulus": 100, "max_ticks_per_minute": 4,
                "readings": [{"minute": 0, "reading": 99}, {"minute": 1, "reading": 0}]}

    def test_invalid_value_and_time(self):
        from gauge import analyze
        for field, bad in (("reading", -1), ("reading", 100), ("minute", 0),
                           ("reading", False), ("minute", 1.5)):
            spec = self.spec()
            spec["readings"][1][field] = bad
            with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                analyze(spec)

    def test_known_reset(self):
        from gauge import analyze
        spec = self.spec()
        spec["readings"][1]["epoch"] = "after-service"
        with self.assertRaisesRegex(ValueError, "epoch changes"):
            analyze(spec)

    def test_silent_cap_failure_under_exact_total(self):
        # Truth (170,30), declared cap 150; another assignment has same residues and sum.
        options = [local(0, 70, 100, 150), local(70, 0, 100, 150)]
        self.assertEqual(constrain(options, 100, 200), [(70, 70), (130, 130)])

    def test_zero_rate(self):
        from gauge import analyze
        spec = self.spec()
        spec["max_ticks_per_minute"] = 0
        self.assertEqual(analyze(spec)["intervals"][0]["local"]["status"], "inconsistent")

    def test_corrupt_or_inconsistent_anchor(self):
        self.assertEqual(constrain([(0,100), (5,105)],100,305), [None,None])
        self.assertEqual(constrain([None, (5,105)],100,5), [None,None])
        
    def test_big_integer_and_end_to_end(self):
        from gauge import analyze
        m = 10**30
        spec = {"modulus":m, "max_ticks_per_minute":m, "total_ticks":m,
                "readings":[{"minute":0,"reading":7},{"minute":1,"reading":7}]}
        row = analyze(spec)["intervals"][0]
        self.assertEqual(row["anchored"]["first"], m)
        self.assertEqual(row["local"]["count"], 2)
