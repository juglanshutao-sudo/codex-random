"""Hand-calculated timing, information boundaries and capacity checks."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from lift import Rider, replay


def trace(*rows):
    return [Rider(i, *row) for i, row in enumerate(rows)]


class Calibration(unittest.TestCase):
    def test_empty(self):
        for policy in ["nearest", "sweep"]:
            self.assertEqual(replay([], policy).rides, {})

    def test_idle_approach_and_dwell(self):
        for policy in ["nearest", "sweep"]:
            run = replay(trace((1000, 2, 5)), policy)
            self.assertEqual(run.rides, {0: (7000, 20000)})
            self.assertEqual(run.distance, 5)
            self.assertEqual(run.seat_floors, 3)

    def test_capacity_fifo_and_full_drain(self):
        for policy in ["nearest", "sweep"]:
            run = replay(trace((0, 0, 1), (0, 0, 1), (0, 0, 1)), policy, capacity=2)
            self.assertEqual(run.rides, {0: (0, 7000), 1: (0, 7000), 2: (14000, 21000)})
            self.assertEqual(run.peak_load, 2)

    def test_opposite_hall_during_loaded_trip(self):
        calls = trace((0, 0, 4), (1000, 3, 1), (1000, 8, 9))
        near, sweep = [replay(calls, p) for p in ["nearest", "sweep"]]
        self.assertEqual(near.rides[0], (0, 16000))
        self.assertEqual(sweep.rides[0], (0, 16000))
        self.assertEqual(near.rides[1][0], 23000)
        self.assertEqual(sweep.rides[2][0], 32000)
        self.assertGreater(sweep.rides[1][0], sweep.rides[2][0])

    def test_dwell_half_open(self):
        # At exact close a floor-boundary dispatch opportunity opens a fresh stop.
        for policy in ["nearest", "sweep"]:
            run = replay(trace((0, 0, 1), (3999, 0, 1), (4000, 0, 1)), policy)
            self.assertEqual(run.rides, {0: (0, 11000), 1: (3999, 11000), 2: (4000, 11000)})
            self.assertEqual(run.stops, 3)

    def test_alternative_close_boundary(self):
        for policy in ["nearest", "sweep"]:
            run = replay(trace((0, 0, 1), (3999, 0, 1), (4000, 0, 1)), policy,
                         admit_at_close=True)
            self.assertEqual(run.rides[2], (4000, 7000))
            self.assertEqual(run.stops, 2)

    def test_csv_width_error_reports_line_number(self):
        program = Path(__file__).with_name("study.py")
        for row in ("0,0,0", "0,0,0,1,2"):
            with self.subTest(row=row), tempfile.TemporaryDirectory() as temp:
                sample = Path(temp) / "broken.csv"
                sample.write_text("id,arrival_ms,origin,destination\n" + row + "\n")
                job = subprocess.run([sys.executable, program, "replay", sample],
                                     text=True, capture_output=True)
                self.assertEqual(job.returncode, 2)
                self.assertIn("line 2", job.stderr)
                self.assertNotIn("Traceback", job.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
