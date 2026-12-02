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


class CheckpointTests(unittest.TestCase):
    def spec(self):
        return {"modulus": 10, "max_ticks_per_minute": 1,
                "readings": [{"minute": i * 10, "reading": 0} for i in range(5)],
                "checkpoints": [{"minute": 10, "total_since_start": 10},
                                {"minute": 30, "total_since_start": 20}]}

    def test_partial_and_full_observability(self):
        from gauge import analyze
        spec = self.spec()
        partial = analyze(spec)
        self.assertEqual([r["anchored"]["count"] for r in partial["intervals"]], [1, 2, 2, 2])
        self.assertEqual(partial["intervals"][0]["anchored"]["first"], 10)
        self.assertEqual(partial["checkpoint_blocks"][-1]["block_ticks"], None)
        spec["total_ticks"] = 20
        full = analyze(spec)
        self.assertEqual([r["anchored"]["count"] for r in full["intervals"]], [1, 2, 2, 1])
        self.assertEqual(full["joint_status"], "ambiguous")

    def test_conflict_explained_with_empty_global_projection(self):
        from gauge import analyze
        spec = self.spec()
        spec["checkpoints"][1]["total_since_start"] = 19
        report = analyze(spec)
        self.assertEqual(report["joint_status"], "inconsistent")
        self.assertEqual([b["status"] for b in report["checkpoint_blocks"]],
                         ["unique", "inconsistent", "ambiguous"])
        self.assertTrue(all(r["anchored"]["count"] == 0 for r in report["intervals"]))

    def test_invalid_checkpoint_time_and_value(self):
        from gauge import analyze
        for checkpoints in ([{"minute": 13, "total_since_start": 0}],
                            [{"minute": 10, "total_since_start": True}],
                            [{"minute": 0, "total_since_start": 0}],
                            [{"minute": 40, "total_since_start": 0}],
                            [{"minute": 10, "total_since_start": 0}] * 2):
            spec = self.spec()
            spec["checkpoints"] = checkpoints
            with self.subTest(checkpoints=checkpoints), self.assertRaises(ValueError):
                analyze(spec)
