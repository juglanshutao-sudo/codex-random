import unittest
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
from tickcarry import Packet, trace, summary, read_plan, CLOCKS, POLICIES


def allocate(plan, policy="carry", clock="continuous", rate=48000):
    packets = [Packet(clip, n, F(fps)) for clip, n, fps in plan]
    return list(trace(packets, rate, policy, clock))


class Tickcarry(unittest.TestCase):
    def test_known_ntsc_sequence(self):
        rows = allocate([("A", 5, "30000/1001")])
        self.assertEqual([r["samples"] for r in rows], [1602, 1601, 1602, 1601, 1602])
        self.assertEqual(rows[-1]["end"], 8008)

    def test_repacketization(self):
        whole = [("A", 31, "30000/1001"), ("B", 5, "60000/1001")]
        split = [("A", 1, "30000/1001")]*31 + [("B", 1, "60000/1001")]*5
        for policy in ("carry", "clip_reset"):
            for clock in CLOCKS:
                def widths(plan):
                    return [r["samples"] for r in allocate(plan, policy, clock)]
                self.assertEqual(widths(whole), widths(split))

    def test_reset_counterexamples(self):
        plan = [("A", 1, "30000/1001"), ("B", 1, "30000/1001")]
        for clock, policy, expected in (("continuous", "packet_reset", 1),
                                        ("independent", "carry", -1),
                                        ("independent", "clip_reset", 0)):
            self.assertEqual(allocate(plan, policy, clock)[-1]["grid_error"], expected)

    def test_integer_and_half_ties(self):
        for policy in POLICIES:
            self.assertEqual(allocate([("A", 2, "25")], policy)[-1]["end"], 3840)
        hand = allocate([("A", 4, "2")], rate=1)
        self.assertEqual([r["samples"] for r in hand], [1, 0, 1, 0])

    def test_rate_change_and_large_integer(self):
        plan = [("A", 2, "11/3"), ("A", 9, "19/2"), ("B", 3, "55/8")]
        for rate in (1, 44100, 48000, 2**57+1):
            for clock, policy in (("independent", "clip_reset"), ("continuous", "carry")):
                metrics = summary(allocate(plan, policy, clock, rate))
                self.assertEqual(metrics["peak_grid"], 0)
                self.assertLessEqual(metrics["peak_phase"], F(1,2))

    def test_invalid_plan(self):
        for body in ("", "A,0,24", "A,1,25/0", "A,1,0", ",2,29", "A,2", "A,2,30,x"):
            with self.subTest(body=body), TemporaryDirectory() as tmp:
                p = Path(tmp) / "plan.csv"
                p.write_text("clip,frames,fps\n"+body)
                with self.assertRaises(ValueError):
                    read_plan(p)
