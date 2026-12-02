import math
import tempfile
import unittest
from pathlib import Path

from queue_lens import CONDITIONS, measure, read_trace, trace_csv, trajectory


class ObservationTests(unittest.TestCase):
    def test_complete_cycles(self):
        result = measure([(t, 9) for t in (0, 10, 20, 30)], 0, 40)
        self.assertEqual((result["arrival_busy"], result["time_busy"]), (0, 0.9))
        self.assertEqual([row["duration"] for row in result["histogram"]], [4, 36])

    def test_warmup_and_event_free_tail(self):
        # The two jobs leave at t=4 and t=6, respectively.
        result = measure([(0, 4), (1, 2)], 2, 8)
        self.assertIsNone(result["paired_gap"])
        self.assertIsNone(result["arrival_busy"])
        self.assertAlmostEqual(result["time_busy"], 2 / 3)
        self.assertEqual({row["occupancy"]: row["duration"] for row in result["histogram"]},
                         {0: 2, 1: 2, 2: 2})

    def test_ties_and_exclusive_right_endpoint(self):
        result = measure([(0, 3), (3, 1), (3, 1), (4, 2)], 3, 4)
        self.assertEqual(result["arrival_count"], 2)
        self.assertEqual(result["arrival_busy"], 0.5)
        self.assertEqual(result["time_busy"], 1)
        self.assertEqual([row["duration"] for row in result["histogram"]], [0, 0, 1])

    def test_empty_trace(self):
        result = measure([], 1, 5)
        self.assertEqual(result["histogram"], [dict(occupancy=0, duration=4,
            arrivals=0, arrival_fraction=None, time_fraction=1.)])

    def test_window_and_job_validation(self):
        for start, end in ((0, 0), (-1, 1), (math.nan, 1), (0, math.inf)):
            with self.assertRaises(ValueError):
                measure([], start, end)
        for jobs in ([(0, 0)], [(5, math.inf)], [(5, 1), (4, 2)], [(math.nan, 1)],
                     [(1, 1e-20)], [(1e308, 1e308)]):
            with self.assertRaises(ValueError):
                measure(jobs, 0, 1.5e308)

    def test_import_export(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trace.csv"
            for condition in CONDITIONS:
                rows = list(trajectory(condition, 30, 12))
                path.write_text(trace_csv(rows))
                self.assertEqual(rows, list(read_trace(path)))
                self.assertEqual(rows, list(trajectory(condition, 30, 12)))
            path.write_text("arrival,other\n0,1\n")
            with self.assertRaises(ValueError):
                list(read_trace(path))


if __name__ == "__main__":
    unittest.main()
