import io
import unittest
from byte_turn import Packet, replay, read_trace, window


def run(rows, q=None):
    return replay([Packet(i, *r) for i, r in enumerate(rows, 1)], q)


class Scheduling(unittest.TestCase):
    def test_credit_across_rounds(self):
        r = run([(0,"A",200),(0,"A",700),(0,"B",500),(0,"B",500)], 500)
        self.assertEqual([e.packet.seq for e in r.events], [1,3,2,4])

    def test_reactivation_clears_credit(self):
        r = run([(0,"A",2),(0,"B",6),(1,"A",7)], 5)
        self.assertEqual([e.packet.seq for e in r.events], [1,2,3])
        self.assertEqual(r.empty_visits, 2)

    def test_arrivals_before_rotation(self):
        rows = [(0,"A",3),(0,"A",3),(1,"B",1)]
        self.assertEqual([e.packet.seq for e in run(rows).events], [1,3,2])
        self.assertEqual([e.packet.seq for e in run(rows, 6).events], [1,2,3])

    def test_exact_cutoff_and_peak_lag(self):
        r = run([(0,"A",5),(0,"B",4),(0,"A",5),(0,"B",5)])
        w = window(r, 6)
        self.assertEqual(w["bytes"], {"A":5,"B":1})
        self.assertEqual(w["peak_lag_bytes"], 2.5)

    def test_non_backlogged_window(self):
        r = run([(0,"A",5),(5,"B",5)])
        self.assertIsNone(window(r, 6)["max_share_error"])

    def test_dynamic_backlog_and_half_open_endpoint(self):
        r = run([(0,"A",2),(0,"B",2),(1,"A",12),(1,"B",12)])
        w = window(r, 5)
        self.assertEqual(w["bytes"], {"A": 3, "B": 2})
        self.assertFalse(w["initial_backlog_certified"])
        self.assertTrue(w["continuous_backlog_certified"])
        self.assertEqual((w["max_share_error"], w["peak_lag_bytes"]), (0.1, 1))
        gap = run([(0,"A",2),(0,"B",2),(3,"A",12),(3,"B",12)])
        self.assertFalse(window(gap, 5)["continuous_backlog_certified"])
        self.assertTrue(window(gap, 2)["continuous_backlog_certified"])

    def test_hard_link_output_preserves_the_input(self):
        import contextlib
        import os
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from byte_turn import main
        with TemporaryDirectory() as d:
            inp, out = Path(d)/"input", Path(d)/"output"
            sample = b"arrival,flow,bytes\n0,A,5\n"
            inp.write_bytes(sample)
            os.link(inp, out)
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as err:
                main(["replay", str(inp), "--policy", "rr", "--events", str(out)])
            self.assertEqual(err.exception.code, 2)
            self.assertEqual(inp.read_bytes(), sample)

    def test_bad_trace(self):
        for body in ["", "0,a,0", "1,a,1\n0,b,1", "4,,2", "0,A,2,surplus"]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                read_trace(io.StringIO("arrival,flow,bytes\n" + body))

    def test_idle_gap(self):
        r = run([(9,"A",13),(28,"B",4)], 2)
        self.assertEqual([(e.start,e.end) for e in r.events], [(9,22),(28,32)])
        self.assertEqual(r.empty_visits, 7)


if __name__ == "__main__":
    unittest.main()
